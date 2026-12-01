#!/usr/bin/env python3
"""Recompute the summary counts of docs/TOOL_COMPATIBILITY.md from its inventory table.

The "Inventory of FASTA readers (all rounds)" table has one row per tool. This script
counts its Result and Upstream status columns and prints the "Summary counts" table.
With --check it compares the computed values with the table in the document and exits 1
if they differ.

Usage:
    python scripts/tool_survey/inventory_counts.py [--check] [path/to/TOOL_COMPATIBILITY.md]
"""
import re
import sys
from pathlib import Path

DOC = Path(__file__).resolve().parents[2] / "docs" / "TOOL_COMPATIBILITY.md"
INVENTORY = "## Inventory of FASTA readers (all rounds)"
SUMMARY = "## Summary counts"
RESULTS = ("works unchanged", "fails", "exit-0 failure", "silent wrong output")
STATUSES = ("accepted", "open", "declined", "via htslib faidx", "not contacted")
# Tools that read only GFA or GFF3 (no FASTA), from the GFA, GFF3, encoding and INSDC
# tables. None of them failed; they are not in the FASTA inventory.
GFA_GFF3_ONLY = 12


def table_rows(text, heading):
    """Return the cells of the first table after `heading`, without its header rows."""
    start = text.index(heading + "\n")
    rows = []
    for line in text[start:].splitlines()[1:]:
        if line.startswith("## "):
            break
        if line.startswith("|"):
            rows.append([c.strip() for c in line.strip().strip("|").split(" | ")])
        elif rows:
            break
    return rows[2:]


def status_of(cell):
    plain = re.sub(r"[*_]", "", cell).strip().lower()
    for status in STATUSES:
        if plain.startswith(status):
            return status
    raise ValueError(f"unknown upstream status: {cell!r}")


def compute(text):
    rows = table_rows(text, INVENTORY)
    results = {r: 0 for r in RESULTS}
    statuses = {s: 0 for s in STATUSES}
    for row in rows:
        tool, result, status = row[0], row[3], row[4]
        if result not in results:
            raise ValueError(f"{tool}: unknown result {result!r}")
        results[result] += 1
        if result == "works unchanged":
            if not status.startswith("—"):
                raise ValueError(f"{tool}: works unchanged but has status {status!r}")
            continue
        statuses[status_of(status)] += 1
    failed = len(rows) - results["works unchanged"]
    return [
        ("Tools and libraries tested that read FASTA", len(rows)),
        ("Read the headed file unchanged", results["works unchanged"]),
        ("Failed (all kinds)", failed),
        ("Failed: fails", results["fails"]),
        ("Failed: exit-0 failure", results["exit-0 failure"]),
        ("Failed: silent wrong output", results["silent wrong output"]),
        ("Failing tools with an accepted upstream change", statuses["accepted"]),
        ("Failing tools with an open issue or PR", statuses["open"]),
        ("Failing tools whose upstream declined", statuses["declined"]),
        ("Failing only via htslib faidx", statuses["via htslib faidx"]),
        ("Failing tools not contacted", statuses["not contacted"]),
        ("GFA- and GFF3-only tools tested (all work)", GFA_GFF3_ONLY),
        ("All tools and libraries tested", len(rows) + GFA_GFF3_ONLY),
    ]


def main(argv):
    check = "--check" in argv
    paths = [a for a in argv if a != "--check"]
    text = Path(paths[0] if paths else DOC).read_text(encoding="utf-8")
    computed = compute(text)
    if not check:
        print("| Count | Tools |\n| --- | --- |")
        for label, value in computed:
            print(f"| {label} | {value} |")
        return 0
    documented = [(r[0], int(r[1])) for r in table_rows(text, SUMMARY)]
    if documented != computed:
        for want, have in zip(computed, documented):
            if want != have:
                print(f"summary row {have} should be {want}")
        if len(documented) != len(computed):
            print(f"summary has {len(documented)} rows, expected {len(computed)}")
        return 1
    print("summary counts match the inventory table")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
