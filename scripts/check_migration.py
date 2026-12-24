# SPDX-License-Identifier: MPL-2.0
"""Check the C-V100 migration corpus, optionally replaying an installed engine."""
import argparse
import base64
import hashlib
import json
from pathlib import Path

CORPUS = Path(__file__).resolve().parents[1] / "conformance" / "migration"
# Lock the required cases independently of the runner's observed output.
REQUIRED = {
    "migrated": {"parent", "supply-uri", "raw-v8", "graph", "no-map",
                 "parent-first", "current-relink", "annotation"},
    "unchanged": {"current", "transcript"},
    "needs-input": {"ask-producer"},
    "refused": {"budget", "tamper", "legacy", "carrier", "injected-carrier"},
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def inspect_file(name, data):
    """Independent R3 calculation for these simple, uncompressed fixtures."""
    marker = b";~" if name.endswith(".fasta") else b"#~"
    lines = data.splitlines(keepends=True)
    root = marker + b"checksum: "
    stamps = [line for line in lines if line.startswith(root)]
    require(len(stamps) == 1, f"{name}: expected one root checksum")
    digest = hashlib.new("sha512_256", b"".join(line for line in lines if line != stamps[0]))
    stated = stamps[0][len(root):].strip()
    matches = stated == base64.b64encode(digest.digest())
    require(matches == (name != "tamper.fasta"), f"{name}: unexpected checksum result")
    return stated.decode("ascii"), b"".join(line for line in lines if not line.startswith(marker))


def load(directory=CORPUS):
    manifest = json.loads((directory / "cases.json").read_bytes())
    require(manifest["profile"] == "family-1", "unexpected profile")
    cases = manifest["cases"]
    expected = {key: status for status, keys in REQUIRED.items() for key in keys}
    require(len(cases) == len(expected) and
            {c["id"]: c["status"] for c in cases} == expected,
            "missing, duplicate or unexpected case or status")
    files = {p.name: p.read_bytes() for p in (directory / "files").iterdir() if p.is_file()}
    referenced = {c[field] for c in cases for field in ("input", "output") if c[field]}
    require(files.keys() == manifest["files"].keys() == referenced, "fixture inventory mismatch")
    stamps = {}
    payloads = {}
    for name, data in files.items():
        require(hashlib.sha256(data).hexdigest() == manifest["files"][name],
                f"{name}: SHA-256 mismatch")
        stamps[name], payloads[name] = inspect_file(name, data)
    for c in cases:
        name = c["id"]
        src, dst = c["input"], c["output"]
        require(c["container"] == src.rsplit(".", 1)[1], f"{name}: wrong container")
        require((dst is not None) == (c["status"] == "migrated"), f"{name}: output policy")
        if dst:
            require(payloads[src] == payloads[dst], f"{name}: changed payload")
            require(stamps[src] != stamps[dst], f"{name}: unchanged stamp")
        if c["status"] in ("refused", "needs-input"):
            require(c.get("code"), f"{name}: missing diagnostic")
    for name, parent in (("protein.fasta", "genome.fasta"),
                         ("protein-v2.fasta", "genome.fasta"),
                         ("linked-v2.fasta", "genome-v3.fasta")):
        link = b";~  checksum: " + stamps[parent].encode("ascii")
        require(link in files[name].splitlines(), f"{name}: wrong parent")
    return cases, files, stamps


def replay(engine_class, cases, files, stamps):
    """Run M3/M4/M7/M8 checks. Expected bytes come only from committed files."""
    engine = engine_class(profile="family-1")
    print(json.dumps(engine.provenance, sort_keys=True))
    ledgers = {}
    completed = set()
    for case in cases:
        key, src, dst = case["id"], case["input"], case["output"]
        container, status = case["container"], case["status"]
        active = (engine_class(profile="family-1", limits=case["limits"])
                  if "limits" in case else engine)
        options = {"label": src}
        if "operations" in case:
            options["operations"] = case["operations"]
        if "ledger_from" in case:
            options["ledger"] = [{"source": "parent", "document": ledgers[case["ledger_from"]]}]
        if "selection" in case:
            selected = active.verify(files[src], container=container).selection
            require(selected and selected.rule == case["selection"], f"{key}: selection")
        entry = None
        if status in ("migrated", "unchanged"):
            family = {"protein.fasta": "FHP", "protein-v2.fasta": "FHP",
                      "transcript.fasta": "FHT", "annotation.gff3": "FHGFF3"}.get(src, "FHR")
            entry = dict(file=src, header_type=family, old=stamps[src], new=stamps[dst or src])
        for dry in (True, False):
            result = active.migrate(files[src], container, check=dry, **options)
            context = f"{key} (check={dry})"
            require(result["status"] == status, f"{context}: got {result['status']}, wanted {status}")
            require(result["output"] == (None if dry else files.get(dst)), f"{context}: output")
            require(result["output_bytes"] == len(files[dst] if dst else b""),
                    f"{context}: output size")
            require(result["error"] is None, f"{context}: unexpected runtime error")
            require(result["ledger_entry"] == entry, f"{context}: ledger")
            if dry:
                preview = result.report_json
            else:
                require(json.loads(result.report_json) == json.loads(preview),
                        f"{context}: dry run and write reports disagree")
            if "selection" in case:
                warning = {"V6": "V6.fhr1-citation", "V8": "V8.earlier-major"}[case["selection"]]
                require(warning in [d["code"] for d in result["source_warnings"]],
                        f"{context}: missing source warning")
            if status in ("migrated", "unchanged"):
                require(not result["diagnostics"], f"{context}: unexpected diagnostics")
                require([d["code"] for d in result["warnings"]] ==
                        ([case["warning"]] if "warning" in case else []),
                        f"{context}: unexpected warning set")
            if "code" in case:
                codes = [d["code"] for d in result["diagnostics"]]
                require(case["code"] in codes, f"{context}: got {codes}")
            needs = [[n["pointer"], n["reason"]] for n in result["needs"]]
            require(needs == ([case["need"]] if "need" in case else []), f"{context}: {needs}")
        if dst:
            output = result["output"]
            require(active.verify(output, container=container).valid, f"{key}: output invalid")
            again = active.migrate(output, container, label=dst)
            identity = dict(entry, file=dst, old=stamps[dst])
            require(again["status"] == "unchanged" and again["output"] is None
                    and again["ledger_entry"] == identity, f"{key}: not idempotent")
        if key == "parent":
            ledgers[key] = active.ledger_merge(None, result["ledger_entry"])
        completed.add(key)
        print(key, status)
    require(completed == set.union(*REQUIRED.values()), "incomplete execution")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", action="store_true", help="also require installed PyO3 replay")
    args = parser.parse_args()
    suite = load()
    print(f"Fixture checks passed for {len(suite[0])} cases")
    if args.engine:
        from fair_bioheaders_tools import Engine
        replay(Engine, *suite)
        print(f"Engine replay passed for {len(suite[0])} cases")
    else:
        print("Engine replay NOT_RUN (use --engine)")
