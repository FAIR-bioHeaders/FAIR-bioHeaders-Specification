"""Write the FHR FASTA/GFA/microdata/JSON-LD, FHP and FHGFF3 conformance vectors and their manifest (stdlib only).

Every vector is built from a small metadata template. Expected checksums are
computed here with ``hashlib.sha512_256`` and base64 over the bytes the
docs/FORMAT.md rules cover, never by the FHR File Converter. Expected microdata
metadata is written out by hand from docs/FORMAT.md and docs/MICRODATA.md.
JSON-LD vectors are literal documents built with the reference writer of
scripts/make_jsonld.py (standard library only, no JSON-LD processor) and the
committed jsonld/fhr.context.jsonld; their expected metadata follows docs/JSONLD.md.
The expanded and other-context forms (rules J3 to J5) are rewritten from the
writer's output by the small functions below, not by a JSON-LD processor;
tests/test_jsonld_roundtrip.py checks with PyLD that each valid one expands to
the same RDF as the canonical document.
Output is deterministic: compressed vectors use stored deflate blocks, mtime 0
and no file name, so rerunning the script reproduces identical bytes.
"""

import argparse
import base64
import copy
import hashlib
from html import escape
import json
from pathlib import Path
import re
import shutil
import struct
import sys
import zlib

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "conformance"
MANIFEST_VERSION = 1

# Vector ids are never reused. A vector whose expected outcome changes is retired and
# replaced by a vector with a new id, so a published id always means one outcome.
RETIRED = {
    "fasta-schema-raw-main-version-1": {
        "expected": "invalid",
        "rule": "V1",
        "replacedBy": "fasta-schema-raw-main-version-1-0",
        "reason": "Rule V6 made the FHR 1 record it carries (raw-main with schemaVersion "
                  "1.0) valid, so its expected outcome changed; the same bytes are now the "
                  "valid vector fasta-schema-raw-main-version-1-0.",
    },
    "jsonld-schemaorg-vocab-compaction": {
        "expected": "valid",
        "replacedBy": "jsonld-context-schemaorg-vocab",
        "reason": "Rule J3 (v0.4.2) allows only the FHR context, so a document compacted "
                  "with a schema.org @vocab and an fhr prefix became invalid; the invalid "
                  "vector jsonld-context-schemaorg-vocab now covers that form.",
    },
}

# Stable, non-normative labels for the docs/FORMAT.md rules.
RULES = {
    "R1": "Checksum rule 1: hash the exact file bytes without normalization; "
          "for gzip/BGZF input, the decompressed bytes. A line ends at LF, CRLF or "
          "a CR not followed by LF.",
    "R2": "Checksum rule 2: exactly one root-level checksum line with an unquoted "
          "key; spaces only to match root indentation and before the colon; nested "
          "checksum properties stay covered.",
    "R3": "Checksum rule 3: exclude that entire line and its terminator; hash every "
          "other byte, so changing covered bytes invalidates the checksum.",
    "R4": "Checksum rule 4: SHA-512/256 digest in standard padded base64, no prefix; "
          "the encoding is canonical (the unused bits are zero) and checksums compare "
          "as exact strings.",
    "R5": "Header parsing: the checksum line holds only the 44-character value, plain "
          "or quoted, with optional spaces or tabs; comments, tags, other text, block "
          "scalars and continuation lines are invalid.",
    "R6": "Header parsing: FHR header lines are UTF-8 without U+0085, U+2028 or "
          "U+2029; bytes outside header lines are not decoded.",
    "R7": "Header parsing: a FASTA/GFA file must not begin with a UTF-8 byte "
          "order mark.",
    "R8": "Header parsing: no duplicate mapping keys, YAML anchors, aliases or "
          "merge keys.",
    "R9": "Header parsing: in microdata the first of repeated attributes applies; "
          "itemtype and itemprop are space-separated token lists.",
    "R10": "Header parsing: FHR lines form the leading header block; a later "
           "FHR line, including one from a concatenated file, is invalid.",
    "R11": "Header writing (FASTA): header lines should not contain a raw '>' or '@'; "
           "writers escape them as \\x3E and \\x40 in double-quoted YAML scalars, "
           "which read back as the same characters. In a record that states FHR 3.0 or later or "
           "FHP 2.0 or later a raw '>' or '@' on a FASTA header line is an error; in earlier "
           "versions validators warn. GFA and GFF3 headers are not affected.",
    "R12": "Header parsing: YAML metadata is read with YAML 1.2 core-schema types and "
           "must read the same under YAML 1.1; explicit tags and plain scalars that the "
           "two versions read differently (010, 1_000, 1:30, yes, on, 1e3) are invalid.",
    "R13": "Numbers: a numeric metadata value must be a finite number. YAML .nan, .inf and "
           "-.inf, and NaN or Infinity written as a JSON extension, make the record invalid, "
           "as does a floating-point value that overflows binary64; integer literals are "
           "exact and never overflow (decision 10).",
    "R14": "Links: a value whose schema format is uri should use http or https (ftp, urn, doi "
           "and info are also accepted); any other scheme, such as javascript:, data: or "
           "file:, stays schema-valid in FHR 2.x and FHP and FHGFF3 1.x, but validators warn and "
           "JSON-LD writers do not write it as a link. From FHR 3.0 and FHP and FHGFF3 2.0 a "
           "schema pattern rejects any other scheme and any whitespace or control character.",
    "R15": "Extension fields: from FHR 2.1 and FHP and FHGFF3 1.1 (and from the first minor "
           "of the next majors, FHR 3.0 and FHP and FHGFF3 2.0), a top-level key matching "
           "^x-[A-Za-z0-9][A-Za-z0-9_.-]*$ may hold any value; every other unknown key, an x- "
           "key in a nested object and an x- key in a record that states the older minor or "
           "cites an older release stay invalid; R8, R11, R12 and R13 apply to them.",
    "R16": "Assembly statistics: FHR vitalStats are computed over contigs split at every run "
           "of one or more N; contig N/L statistics use the summed contig length, scaffold "
           "N/L statistics totalBasePairs; gcContent excludes ambiguity letters; a statistic "
           "with a zero denominator is omitted.",
    "R17": "Containers: FHR headers go in FASTA and GFA files, FHP headers in FASTA files and "
           "FHGFF3 headers in GFF3 files; a header whose type, chosen by its schema URL, does "
           "not match its file makes the file invalid, even when its checksum matches.",
    "M1": "Microdata: exactly one FHR item scope; a nested item scope without "
          "itemprop is a separate item whose properties do not leak.",
    "M2": "Microdata: HTML parsing with implied end tags; values come from the "
          "defining element's value attribute, else its text.",
    "M3": "Microdata: data-fhr-type values must match the declared JSON type; "
          "typed strings are exact; untyped schema numbers and lists are converted.",
    "M4": "Microdata: the extracted metadata must validate against fhr.json; a "
          "repeated property cannot fill a single-valued field.",
    "M5": "Microdata: no extension fields; writers leave x- keys out, and an FHR item with an "
          "x- itemprop is invalid.",
    "J1": "JSON-LD: a canonical document has a published FHR context (embedded or a known "
          "URL) and no keyword but @type and a root @id; @context and @type are set aside, "
          "subjectOf is documentation, and export terms are set aside.",
    "J2": "JSON-LD: duplicate object keys are invalid.",
    "J3": "JSON-LD: any other form is read by JSON-LD 1.1 expansion with bundled contexts "
          "only. The only context allowed is the FHR context (a known URL or an embedded copy "
          "equal as parsed JSON, alone or as the only item of an array) on a top-level object; "
          "any other context, remote, unknown, embedded, extended or nested, is invalid.",
    "J4": "JSON-LD: exactly one top-level node (directly or the only item of @graph); every "
          "property must map to an FHR field in its scope, and unknown terms or a root @id "
          "make the document invalid.",
    "J5": "JSON-LD: IRI fields take @id or a string; dateCreated takes xsd:date or no type, "
          "and no other datatype is allowed; single-valued fields take one value; "
          "commandLineOption comes from @list; a node given only by @id is invalid.",
    "J6": "JSON-LD: the resulting metadata must validate against fhr.json.",
    "J7": "JSON-LD: writers emit the record with an embedded context and typed nodes, "
          "byte for byte as docs/JSONLD.md describes.",
    "J8": "JSON-LD in HTML: inside <script type=\"application/ld+json\">, '<', '>' and '&' "
          "in the JSON text are written as \\u003c, \\u003e and \\u0026; the document "
          "reads back to the same metadata.",
    "J9": "JSON-LD: no extension fields; writers leave x- keys out, and a document with a root "
          "x- key is invalid in the canonical form as in any other.",
    "P1": "FHP: the metadata of a protein FASTA header must validate against fhp.json.",
    "P2": "FHP: a record is read as FHP only when its schema is an FHP schema URL; any "
          "other header is validated as FHR.",
    "G1": "FHGFF3: line 1 matches ##gff-version 3 or ##gff-version 3.x.y (three numeric "
          "components), optionally followed by spaces or tabs; the leading header block runs "
          "from line 2 to the first nonblank line that is not a # line, or to ##FASTA; #~ lines "
          "may be mixed with other # lines inside it, and a #~ line on line 1 or after it is "
          "invalid.",
    "G2": "FHGFF3: the metadata must validate against fhgff3.json, including the genome link "
          "(an annotates link to an FHR genome, a genomeReference, or both).",
    "G3": "FHGFF3: a record is read as FHGFF3 only when its schema is an FHGFF3 schema URL; "
          "any other header is validated as that type.",
    "V1": "Selection: the raw-main URL of a type's schema file selects the current schema of "
          "that type; there is no fallback to an older release. Raw URLs under either "
          "repository name, FAIR-bioHeaders-Specification or FHR-Specification, are the same.",
    "V2": "Selection: a release's raw tag URL (.../FAIR-bioHeaders-Specification/vX.Y.Z/<file>, "
          "or the same under FHR-Specification) selects that release's schema of the file's "
          "type.",
    "V3": "Selection: a w3id URL https://w3id.org/fair-bioheaders/<type>/vX.Y.Z (trailing slash "
          "allowed) selects that release's schema of the type, including older releases.",
    "V4": "Selection: a release that the reader does not have, a release without a schema of "
          "that type, or a raw URL with any other ref gives an unsupported-version result, "
          "never another schema.",
    "V5": "Selection: any other schema value is FHR, validated against the current FHR schema.",
    "V6": "Selection, FHR 1 compatibility: a record whose schema is the raw-main fhr.json URL "
          "(either repository name) and whose schemaVersion is the number 1 (1 or 1.0, not "
          "the string \"1\" or a boolean) is an FHR 1 record, validated against the v0.3.1 "
          "FHR schema; the citation is deprecated, not invalid.",
    "V7": "Selection, unreleased draft contracts (opt-in): a reader may recognise a draft "
          "contract at the raw-main URL of the development repository that owns its type "
          "(https://raw.githubusercontent.com/FAIR-bioHeaders/<repo>/main/<file>, a <file> outside "
          "the V1 list). A type may already have a released schema file in V1; that file remains "
          "governed by V1, while a later draft of that type is eligible only under a distinct "
          "<file> not in V1. V7 applies only behind an explicit user decision, reads against bytes "
          "pinned by commit and SHA-256 digest, and warns on every record so read. Without that "
          "decision such a value is V5, and a draft never takes a release form: a w3id or raw-tag "
          "URL stays any other value under V5.",
    "V8": "Selection, earlier-major compatibility: a record whose schema is a type's raw-main URL, "
          "or for FHR any value V5 reads as FHR, and whose schemaVersion is a string M.N with M "
          "below the current major, is checked against that type's schema in the last release "
          "whose version is M.K with K >= N (v0.8.0 for FHR 2.0 and 2.1 and FHP and FHGFF3 1.0 "
          "to 1.2); the citation is deprecated, not invalid. A version no release carries is "
          "not covered.",
}
NOT_APPLICABLE = {
    "J7": "J7 constrains writers; a reader has no invalid input for it. The valid vectors "
          "that cite J7 are writer output.",
    "J8": "J8 constrains writers that embed JSON-LD in HTML; the escaped text is ordinary "
          "JSON, so a reader has no invalid input for it. Its valid vector shows that the "
          "escapes read back to the real characters.",
    "R16": "R16 defines how producers compute vitalStats; the schema does not check stated "
           "statistics against the sequence and validators do not recompute them, so no "
           "file is invalid under it.",
    "V7": "V7 is an opt-in reader lane for draft files not listed by V1; a published type's listed "
          "file remains governed by V1. This suite publishes no draft contract, so no vector is "
          "valid or invalid under V7. Without the explicit user decision, a draft raw-main URL is "
          "read as FHR (V5), which fasta-schema-other-value and "
          "fasta-schema-other-value-version-1 cover.",
}

PREFIX = {"fasta": b";~", "gfa": b"#~", "fhp-fasta": b";~", "fhgff3": b"#~"}
# The container whose header-block rules apply to each kind (R10, G1).
CONTAINER = {"fasta": "fasta", "gfa": "gfa", "fhp-fasta": "fasta", "fhgff3": "gff3"}
ITEM_TYPE = "https://raw.githubusercontent.com/FAIR-bioHeaders/FHR-Specification/main/fhr.json"
# Schema URLs (docs/SCHEMA-VERSIONS.md): vectors cite the release they target.
RAW = "https://raw.githubusercontent.com/FAIR-bioHeaders/FHR-Specification/"
# The repository's name since #108; RAW (the old name) stays a supported alias.
RAW_CANONICAL = "https://raw.githubusercontent.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/"
W3ID = "https://w3id.org/fair-bioheaders/"
RELEASE = "v0.4.0"
# The release staged on main for the vectors that use its feature. It named the
# release being prepared under the pre-release exception
# (schemas/versions.json current/preRelease) until that tag existed, as the
# R15 vectors cited the prepared v0.5.0 in #198; v0.6.0 is now tagged, so these
# citations name a released, immutable schema, and scripts/check_conformance.py
# loads the current release's schema from the working tree.
PREPARING_RELEASE = "v0.6.0"
FHR_SCHEMA = f"{W3ID}fhr/{RELEASE}"
UNSUPPORTED = "unsupported-version"
COMMENT = {"fasta": b";", "gfa": b"#", "fhp-fasta": b";", "fhgff3": b"#"}
SUFFIX = {"fasta": ".fhr.fasta", "gfa": ".fhr.gfa", "fhp-fasta": ".fhp.fasta",
          "fhgff3": ".fhgff3.gff3",
          "microdata": ".fhr.html",
          "jsonld": ".fhr.jsonld"}
MARK = b"@CHECKSUM@"
GENOME = "Synthetic FHR conformance genome"
VERSION = "1.0.0"
MASKING = "not-masked"

# Root-level YAML metadata; ``None`` marks the checksum line.
METADATA = [
    f"schema: {FHR_SCHEMA}",
    "schemaVersion: '2.0'",
    f"genome: {GENOME}",
    "taxon:",
    "  name: Homo sapiens",
    "  uri: https://identifiers.org/taxonomy:9606",
    f"version: {VERSION}",
    "metadataAuthor:",
    "- name: Synthetic metadata author (placeholder)",
    "assemblyAuthor:",
    "- name: Synthetic assembly author (placeholder)",
    "dateCreated: '2026-10-08'",
    f"masking: {MASKING}",
    "documentation: Synthetic FHR conformance vector; not a real assembly.",
    None,
]
BODY = {
    "fasta": [b">Contig1 synthetic sequence", b"ACGTACGTAC", b"GGTTAACCAT"],
    "gfa": [b"H\tVN:Z:1.0", b"S\tContig1\tACGTACGTACGGTTAACCAT"],
    # Amino acids with a terminal and an internal stop, the rare residues U and O,
    # the ambiguity codes B, Z, J and X, lower case and a gap (spec 006 FR-017).
    "fhp-fasta": [b">prot1 synthetic protein with a terminal stop",
                  b"MKTAYIAKQRQISFVKSHFSRQ*",
                  b">prot2 synthetic protein with rare and ambiguous residues",
                  b"MUOBZJXmkta-yi*AKQR"],
}
EXPECTED_METADATA = {"genome": GENOME, "version": VERSION, "masking": MASKING}
# A value with both FASTA record markers (R11).
RECORD_MARKER_TEXT = "contact someone@example.org; contigs > 1000 bp"
# A URI with a scheme that is not a link scheme (R14); it does nothing when followed.
OTHER_SCHEME_LINK = "javascript:void(0)"


def digest(data):
    return base64.b64encode(hashlib.new("sha512_256", data).digest()).decode("ascii")


class Line:
    """One line without its terminator; ``excluded`` lines are not hashed."""

    def __init__(self, text, excluded=False):
        self.text = text
        self.excluded = excluded


def header(kind, metadata=METADATA, indent="", key="checksum: "):
    """FHR lines for ``metadata``, with the checksum line written as ``key``."""
    prefix = PREFIX[kind]
    lines = []
    for item in metadata:
        if item is None:
            text = prefix + indent.encode() + key.encode() + MARK
            lines.append(Line(text, excluded=True))
        else:
            lines.append(Line(prefix + indent.encode() + item.encode("utf-8")))
    return lines


def body(kind):
    return [Line(text) for text in BODY[kind]]


def assemble(lines, endings=b"\n", final_newline=True, hash_data=None):
    """Join ``lines`` and fill the checksum marker.

    ``endings`` is one terminator or a list cycled over the lines. The checksum
    is computed over the bytes of every line not marked excluded, unless
    ``hash_data`` maps those bytes to the bytes that should be hashed instead.
    """
    if isinstance(endings, bytes):
        endings = [endings]
    pieces = []
    for index, line in enumerate(lines):
        last = index == len(lines) - 1
        ending = b"" if last and not final_newline else endings[index % len(endings)]
        pieces.append((line, line.text + ending))
    covered = b"".join(data for line, data in pieces if not line.excluded)
    value = digest(hash_data(covered) if hash_data else covered).encode("ascii")
    return b"".join(data.replace(MARK, value) for _, data in pieces), value.decode()


def standard(kind, **options):
    return assemble(header(kind) + body(kind), **options)


# Compression: stored deflate blocks keep the bytes independent of zlib builds.

def _stored_deflate(data):
    if not data:
        return b"\x01\x00\x00\xff\xff"
    out = b""
    for start in range(0, len(data), 0xFFFF):
        chunk = data[start:start + 0xFFFF]
        final = start + 0xFFFF >= len(data)
        out += bytes([final]) + struct.pack("<HH", len(chunk), len(chunk) ^ 0xFFFF) + chunk
    return out


def _trailer(data):
    return struct.pack("<II", zlib.crc32(data), len(data) & 0xFFFFFFFF)


def gzip_member(data):
    # ID1 ID2 CM=deflate FLG=0 MTIME=0 XFL=0 OS=unknown: no name, fixed time.
    return b"\x1f\x8b\x08\x00\x00\x00\x00\x00\x00\xff" + _stored_deflate(data) + _trailer(data)


BGZF_EOF = bytes.fromhex("1f8b08040000000000ff0600424302001b0003000000000000000000")


def bgzf(data, block_size=96):
    """BGZF: gzip members carrying a BC extra field, then the standard EOF block."""
    out = b""
    for start in range(0, len(data), block_size):
        chunk = data[start:start + block_size]
        deflated = _stored_deflate(chunk)
        block_size_minus_one = 18 + len(deflated) + 8 - 1
        out += (
            b"\x1f\x8b\x08\x04\x00\x00\x00\x00\x00\xff"
            + struct.pack("<H", 6) + b"BC" + struct.pack("<HH", 2, block_size_minus_one)
            + deflated + _trailer(chunk)
        )
    return out + BGZF_EOF


def multimember_gzip(data, split):
    return gzip_member(data[:split]) + gzip_member(data[split:])


def decompress(data):
    """Decompress concatenated gzip members (for self-checks)."""
    out = b""
    while data:
        engine = zlib.decompressobj(31)
        out += engine.decompress(data) + engine.flush()
        data = engine.unused_data
    return out


# Reference reading of the rules, used to self-check valid vectors.

# R5: after the colon, the value (canonical base64, R4) plain or quoted, and spaces.
_B64 = rb"[A-Za-z0-9+/]{42}[AEIMQUYcgkosw048]="
CHECKSUM_VALUE = re.compile(
    rb" +(?:(" + _B64 + rb")|'(" + _B64 + rb")'|\"(" + _B64 + rb")\") *")

def reference_checksum(data, kind):
    """Return (stated value, computed value) or raise ValueError."""
    prefix = PREFIX[kind]
    lines = data.splitlines(keepends=True)
    header_lines, in_block = [], True
    container = CONTAINER[kind]
    for line in lines:
        if in_block:
            if container == "fasta" and line.startswith(b">"):
                in_block = False
            elif container in {"gfa", "gff3"} and not line.startswith(b"#") and line.strip():
                in_block = False
            elif container == "gff3" and line.startswith(b"##FASTA"):
                in_block = False
        if line.startswith(prefix):
            if not in_block:
                raise ValueError("FHR line after the header block")
            header_lines.append(line)
    contents = [line[len(prefix):].rstrip(b"\r\n") for line in header_lines]
    indents = [
        len(text) - len(text.lstrip(b" \t")) for text in contents
        if text.strip() and not text.lstrip().startswith(b"#")
    ]
    pattern = re.compile(rb"^" + re.escape(prefix) + rb"([ \t]*)checksum( *):(.*)$", re.S)
    matches = [
        line for line in header_lines
        if (found := pattern.match(line.rstrip(b"\r\n"))) and len(found.group(1)) == min(indents)
    ]
    if len(matches) != 1:
        raise ValueError("expected exactly one root checksum line")
    excluded = matches[0]
    position = data.index(excluded) if lines.count(excluded) == 1 else None
    if position is None:
        raise ValueError("ambiguous checksum line")
    value = pattern.match(excluded.rstrip(b"\r\n")).group(3)
    found = CHECKSUM_VALUE.fullmatch(value)
    if not found:
        raise ValueError("the checksum line holds more than the checksum value (R4, R5)")
    stated = (found.group(1) or found.group(2) or found.group(3)).decode()
    return stated, digest(data[:position] + data[position + len(excluded):])


# The vectors.

VALID = []
INVALID = []
PRESERVED = []  # Retired payloads remain byte-identical at their historical paths.
_CANONICAL_PARENT_PASS = False


def valid(name, kind, data, value, rules, description, compression=None, warnings=None):
    VALID.append(dict(name=name, kind=kind, data=data, checksum=value, rules=rules,
                      description=description, compression=compression, status="valid",
                      warnings=warnings))


def invalid(name, kind, data, rule, reason, compression=None, metadata=None, result=None):
    INVALID.append(dict(name=name, kind=kind, data=data, rule=rule, reason=reason,
                        compression=compression, status="invalid", metadata=metadata,
                        result=result))


def comments_and_blanks(kind):
    comment = COMMENT[kind]
    lines = header(kind)
    lines.insert(0, Line(comment + b" ordinary comment before the FHR lines"))
    lines.insert(1, Line(b""))
    lines.insert(5, Line(comment + b" ordinary comment between FHR lines"))
    lines.insert(6, Line(b""))
    lines.insert(9, Line(PREFIX[kind] + b"# a YAML comment inside the FHR header"))
    lines.insert(len(lines) - 1, Line(comment))
    extra = [Line(b";  legacy FASTA comment after a record")] if kind == "fasta" else []
    return lines + [Line(b"")] + body(kind) + extra


def with_metadata(kind, replacements=(), insert=(), **options):
    metadata = list(METADATA)
    for old, new in replacements:
        metadata[metadata.index(old)] = new
    for anchor, items in insert:
        position = metadata.index(anchor) + 1
        metadata[position:position] = items
    return header(kind, metadata, **options)


def build():
    VALID.clear()
    INVALID.clear()
    PRESERVED.clear()
    plain = {}
    for kind in ("fasta", "gfa"):
        k = kind
        data, value = standard(k)
        plain[k] = (data, value)
        valid(f"{k}-lf", k, data, value, ["R1", "R2", "R3", "R4", "R7", "R10", "R17"],
              "LF line endings; the checksum line is the last FHR line.")
        data, value = standard(k, endings=b"\r\n")
        valid(f"{k}-crlf", k, data, value, ["R1", "R3"], "CRLF line endings; CR bytes are hashed.")
        crlf = data
        data, value = standard(k, endings=b"\r")
        valid(f"{k}-cr", k, data, value, ["R1", "R3"], "Lone CR line endings.")
        data, value = standard(k, endings=[b"\n", b"\r\n", b"\r"])
        valid(f"{k}-mixed-endings", k, data, value, ["R1", "R3"],
              "LF, CRLF and CR line endings mixed in one file.")
        data, value = standard(k, final_newline=False)
        valid(f"{k}-no-final-newline", k, data, value, ["R1", "R3"],
              "The last sequence line has no terminator.")
        data, value = assemble(comments_and_blanks(k))
        valid(f"{k}-comments-and-blank-lines", k, data, value, ["R3", "R10"],
              "Ordinary comments, blank lines and a YAML comment before and between "
              "FHR lines; all of them are hashed.")
        data, value = assemble(header(k, indent=" ") + body(k))
        valid(f"{k}-root-indented", k, data, value, ["R2"],
              "Every FHR line, including the checksum line, has root indentation 1.")
        data, value = assemble(header(k, key="checksum  : ") + body(k))
        valid(f"{k}-space-before-colon", k, data, value, ["R2"], "Spaces before the colon.")
        # Nested FHR objects are closed (v0.4), so the nested checksum line sits
        # in a block scalar rather than under taxon, keeping the metadata valid.
        lines = with_metadata(k, replacements=[(
            "documentation: Synthetic FHR conformance vector; not a real assembly.",
            "documentation: |-",
        )], insert=[("documentation: |-", [
            "  Synthetic FHR conformance vector; not a real assembly.",
            "  checksum: nested line, hashed like other metadata",
        ])])
        data, value = assemble(lines + body(k))
        valid(f"{k}-nested-checksum", k, data, value, ["R2", "R3"],
              "An indented checksum line nested in a block scalar (documentation) is "
              "ordinary covered metadata, not the root checksum line.")
        quote = "'" if k == "fasta" else '"'
        lines = header(k)
        lines[-1].text = lines[-1].text.replace(MARK, quote.encode() + MARK + quote.encode())
        data, value = assemble(lines + body(k))
        valid(f"{k}-quoted-value", k, data, value, ["R2", "R5"],
              "The checksum value is a quoted single-line scalar; the key is unquoted.")
        lines = header(k)
        lines[-1].text += b"   "
        data, value = assemble(lines + body(k))
        valid(f"{k}-checksum-trailing-spaces", k, data, value, ["R3", "R5"],
              "Trailing spaces on the checksum line are excluded with it.")
        lines = header(k)
        lines.insert(0, lines.pop())
        data, value = assemble(lines + body(k))
        valid(f"{k}-checksum-first", k, data, value, ["R2", "R3"],
              "The checksum line is the first line of the file.")
        comment = COMMENT[k]
        lines = header(k)
        lines.insert(3, Line(comment + b" ordinary comment, Latin-1 bytes: caf\xe9 \xff\xfe"))
        tail = [Line(b">Contig1 description in Latin-1: caf\xe9 na\xefve"), Line(BODY[k][1]), Line(BODY[k][2])] \
            if k == "fasta" else [Line(BODY[k][0]), Line(BODY[k][1] + b"\tDS:Z:caf\xe9")]
        data, value = assemble(lines + tail)
        valid(f"{k}-non-utf8-outside-header", k, data, value, ["R1", "R6"],
              "Non-UTF-8 bytes in an ordinary comment and a sequence line are hashed, "
              "not decoded.")
        lines = with_metadata(k, replacements=[(
            "documentation: Synthetic FHR conformance vector; not a real assembly.",
            "documentation: 'Synthetic vector, UTF-8 text: café µm — 測試'",
        )])
        data, value = assemble(lines + body(k))
        valid(f"{k}-utf8-metadata", k, data, value, ["R6"],
              "Non-ASCII UTF-8 text in a header value.")
        lines = with_metadata(k, replacements=[(
            "documentation: Synthetic FHR conformance vector; not a real assembly.",
            "documentation: 'Quoted YAML indicators are text: &anchor *alias <<: merge'",
        )])
        data, value = assemble(lines + body(k))
        valid(f"{k}-yaml-indicators-in-strings", k, data, value, ["R8"],
              "Anchor, alias and merge-key characters inside a quoted string are text.")
        lines = with_metadata(k, replacements=[
            ("dateCreated: '2026-10-08'", "dateCreated: 2026-10-08"),
            (f"version: {VERSION}", "version: '010'"),
        ], insert=[("documentation: Synthetic FHR conformance vector; not a real assembly.",
                    ["vitalStats:", "  L50: 10", "  gcContent: 41.5"])])
        data, value = assemble(lines + body(k))
        valid(f"{k}-yaml-portable-types", k, data, value, ["R12"],
              "Values every YAML version reads alike: a plain date (a string, as written), "
              "a quoted '010' (the string 010), and plain 10 and 41.5.")
        VALID[-1]["expected_metadata"] = dict(EXPECTED_METADATA, version="010")
        lines = header(k)
        lines[-1].text = lines[-1].text.replace(b"checksum: ", b"checksum:\t")
        data, _ = assemble(lines + body(k))
        invalid(f"{k}-tab-on-checksum-line", k, data, "R5",
                "A tab, not a space, separates the colon from the checksum value.")
        if k == "fasta":
            # R11: '>' and '@' escaped in a double-quoted scalar read back unchanged.
            lines = with_metadata(k, replacements=[(
                "documentation: Synthetic FHR conformance vector; not a real assembly.",
                'documentation: "contact someone\\x40example.org; contigs \\x3E 1000 bp"',
            )])
            data, value = assemble(lines + body(k))
            valid("fasta-escaped-record-markers", k, data, value, ["R11"],
                  "A value holding '@' and '>' written as \\x40 and \\x3E in a "
                  "double-quoted scalar; it reads back with the real characters.")
            VALID[-1]["expected_metadata"] = dict(
                EXPECTED_METADATA, documentation=RECORD_MARKER_TEXT)
            lines = with_metadata(k, replacements=[(
                "documentation: Synthetic FHR conformance vector; not a real assembly.",
                f"documentation: {RECORD_MARKER_TEXT}",
            )])
            data, value = assemble(lines + body(k))
            valid("fasta-raw-record-markers", k, data, value, ["R11"],
                  "The same value with a raw '@' and '>': still valid (R11 is a "
                  "recommendation), but a validator should warn, and kseq-based readers "
                  "read a bogus record at the '@'.")
            VALID[-1]["expected_metadata"] = dict(
                EXPECTED_METADATA, documentation=RECORD_MARKER_TEXT)
            # R14: a link scheme other than http(s) is schema-valid but reported.
            lines = with_metadata(k, insert=[(
                "documentation: Synthetic FHR conformance vector; not a real assembly.",
                ["relatedLink:", "- https://example.org/synthetic", f"- '{OTHER_SCHEME_LINK}'"],
            )])
            data, value = assemble(lines + body(k))
            valid("fasta-link-scheme-warning", k, data, value, ["R14"],
                  "relatedLink holds an https URL and a javascript: URI. Both are URIs, so the "
                  "file is valid, but a validator should warn about the javascript: scheme.",
                  warnings=["R14"])
            VALID[-1]["expected_metadata"] = dict(
                EXPECTED_METADATA, relatedLink=["https://example.org/synthetic",
                                                OTHER_SCHEME_LINK])

        # Invalid vectors with otherwise correct checksums unless stated.
        data, _ = standard(k, endings=b"\r\n", hash_data=lambda b: b.replace(b"\r\n", b"\n"))
        assert data != crlf
        invalid(f"{k}-crlf-normalized-checksum", k, data, "R1",
                "CRLF file whose checksum was computed after converting line endings to LF.")
        lines = header(k)[:-1]
        data, _ = assemble(lines + body(k))
        invalid(f"{k}-missing-checksum", k, data, "R2", "No checksum line.")
        lines = header(k)
        lines.insert(2, Line(lines[-1].text, excluded=True))
        data, _ = assemble(lines + body(k))
        invalid(f"{k}-two-checksum-lines", k, data, "R2",
                "Two root-level checksum lines with the same value.")
        quote = "'" if k == "fasta" else '"'
        data, _ = assemble(header(k, key=f"{quote}checksum{quote}: ") + body(k))
        invalid(f"{k}-quoted-key", k, data, "R2", "The checksum key is quoted.")
        lines = with_metadata(k, insert=[("  uri: https://identifiers.org/taxonomy:9606", [None])])
        lines[6].text = lines[6].text.replace(b"checksum: ", b"  checksum: ")
        lines.pop()
        data, _ = assemble(lines + body(k))
        invalid(f"{k}-only-nested-checksum", k, data, "R2",
                "Only a nested taxon.checksum holds the digest; there is no root checksum line.")
        data, value = standard(k)
        data = data.replace(GENOME.encode(), b"Tampered genome name")
        invalid(f"{k}-metadata-tampered", k, data, "R3",
                "Metadata changed after the checksum was computed (checksum mismatch).")
        data, _ = standard(k)
        data = data.replace(b"GGTTAACC", b"GGTTAACG")
        invalid(f"{k}-sequence-tampered", k, data, "R3",
                "Sequence changed after the checksum was computed (checksum mismatch).")
        lines = header(k)
        lines[-1].excluded = False
        data, _ = assemble(lines + body(k), hash_data=lambda b, k=k: b.replace(
            PREFIX[k] + b"checksum: " + MARK + b"\n", b"\n"))
        invalid(f"{k}-checksum-terminator-hashed", k, data, "R3",
                "Checksum computed with the checksum line's terminator still included.")
        data, _ = assemble(comments_and_blanks(k))
        data = data.replace(b"ordinary comment between", b"ordinary comment edited between")
        invalid(f"{k}-comment-tampered", k, data, "R3",
                "An ordinary comment changed after the checksum was computed; comments are covered.")
        data, _ = assemble(header(k) + body(k))
        covered = data.replace(re.search(rb"[;#]~checksum: \S+\n", data).group(), b"")
        wrong = base64.b64encode(hashlib.sha512(covered).digest()[:32])
        data = re.sub(rb"(~checksum: )\S+", lambda m: m.group(1) + wrong, data)
        invalid(f"{k}-truncated-sha512", k, data, "R4",
                "SHA-512 truncated to 32 bytes instead of SHA-512/256.")
        wrong = base64.b64encode(hashlib.sha256(covered).digest())
        data = re.sub(rb"(~checksum: )\S+", lambda m: m.group(1) + wrong, data)
        invalid(f"{k}-sha256", k, data, "R4", "SHA-256 instead of SHA-512/256.")
        lines = header(k, key="checksum: |")
        lines[-1].text = lines[-1].text.replace(MARK, b"")
        lines.append(Line(PREFIX[k] + b"  " + MARK, excluded=True))
        data, _ = assemble(lines + body(k))
        invalid(f"{k}-block-literal-checksum", k, data, "R5",
                "The checksum value is a literal block scalar on the next line.")
        lines = header(k, key="checksum: >-")
        lines[-1].text = lines[-1].text.replace(MARK, b"")
        lines.append(Line(PREFIX[k] + b"  " + MARK, excluded=True))
        data, _ = assemble(lines + body(k))
        invalid(f"{k}-folded-checksum", k, data, "R5",
                "The checksum value is a folded block scalar on the next line.")
        data, value = standard(k)
        head, rest = value[:22], value[22:]
        data = data.replace(value.encode(), f"{head}\n".encode() + PREFIX[k] + f"  {rest}".encode())
        invalid(f"{k}-continued-checksum", k, data, "R5",
                "The plain checksum value continues on a second FHR line.")
        data, value = standard(k)
        data = data.replace(value.encode(), f'"{head}\n'.encode() + PREFIX[k] + f'  {rest}"'.encode())
        invalid(f"{k}-quoted-continued-checksum", k, data, "R5",
                "A double-quoted checksum value continues on a second FHR line.")
        data, value = standard(k)
        data = data.replace(value.encode(), value.encode() + b" # reviewed")
        invalid(f"{k}-comment-on-checksum-line", k, data, "R5",
                "A YAML comment follows the checksum value on the checksum line.")
        if k == "fasta":
            data, value = standard(k)
            data = data.replace(value.encode(), value.encode() + b" # see >notes")
            invalid("fasta-record-marker-on-checksum-line", k, data, "R5",
                    "A comment holding a raw '>' follows the checksum value; the "
                    "checksum line is excluded from the checksum and holds only the value.")
        data, value = standard(k)
        data = data.replace(b"checksum: " + value.encode(), b"checksum: !!str " + value.encode())
        invalid(f"{k}-tagged-checksum", k, data, "R5",
                "The checksum value carries an explicit !!str tag.")
        data, value = standard(k)
        last = value[-2]
        group = "AEIMQUYcgkosw048"
        sibling = chr(ord(last) + 1)
        assert last in group and sibling not in group
        data = data.replace(value.encode(), (value[:-2] + sibling + "=").encode())
        invalid(f"{k}-noncanonical-checksum", k, data, "R4",
                "The checksum decodes to the right digest but sets an unused bit, so it "
                "is not the canonical base64 string.")
        # R12: YAML read the same by YAML 1.1 and YAML 1.2 readers.
        documentation = "documentation: Synthetic FHR conformance vector; not a real assembly."
        for name, item, reason in (
            ("leading-zero", "  L50: 010",
             "vitalStats.L50 is the plain scalar 010: YAML 1.1 reads octal 8, YAML 1.2 reads 10."),
            ("underscore", "  L50: 1_000",
             "vitalStats.L50 is the plain scalar 1_000: YAML 1.1 reads 1000, YAML 1.2 a string."),
            ("sexagesimal", "  L50: 1:30",
             "vitalStats.L50 is the plain scalar 1:30: YAML 1.1 reads 90, YAML 1.2 a string."),
        ):
            lines = with_metadata(k, insert=[(documentation, ["vitalStats:", item])])
            data, _ = assemble(lines + body(k))
            invalid(f"{k}-yaml-{name}", k, data, "R12", reason)
        lines = with_metadata(k, replacements=[(documentation, "documentation: yes")])
        data, _ = assemble(lines + body(k))
        invalid(f"{k}-yaml-boolean-word", k, data, "R12",
                "documentation is the plain scalar yes: YAML 1.1 reads true, YAML 1.2 a string.")
        lines = with_metadata(k, replacements=[(f"genome: {GENOME}", f"genome: !!str {GENOME}")])
        data, _ = assemble(lines + body(k))
        invalid(f"{k}-yaml-tag", k, data, "R12", "The genome value carries an explicit !!str tag.")
        for code, label in (("\u0085", "u0085"), (" ", "u2028"), (" ", "u2029")):
            lines = with_metadata(k, replacements=[(
                "documentation: Synthetic FHR conformance vector; not a real assembly.",
                f"documentation: Synthetic{code}  vector text",
            )])
            data, _ = assemble(lines + body(k))
            invalid(f"{k}-{label}-in-header", k, data, "R6",
                    f"An FHR header line contains U+{label[1:].upper()}, a YAML line break.")
        lines = header(k)
        lines[13].text = lines[13].text.replace(b"Synthetic", b"Synth\xe9tic")
        data, _ = assemble(lines + body(k))
        invalid(f"{k}-non-utf8-header", k, data, "R6", "An FHR header line is not valid UTF-8.")
        data, _ = assemble([Line(b"\xef\xbb\xbf" + line.text, line.excluded) if i == 0 else line
                            for i, line in enumerate(header(k) + body(k))])
        invalid(f"{k}-utf8-bom", k, data, "R7", "The file begins with a UTF-8 byte order mark.")
        lines = with_metadata(k, insert=[(f"genome: {GENOME}", ["genome: Second genome value"])])
        data, _ = assemble(lines + body(k))
        invalid(f"{k}-duplicate-key", k, data, "R8", "The root key genome appears twice.")
        lines = with_metadata(k, replacements=[(f"genome: {GENOME}", f"genome: &name {GENOME}")])
        data, _ = assemble(lines + body(k))
        invalid(f"{k}-yaml-anchor", k, data, "R8", "A YAML anchor on the genome value.")
        lines = with_metadata(k, replacements=[(f"genome: {GENOME}", f"genome: &name {GENOME}")],
                              insert=[(f"genome: &name {GENOME}", ["genomeSynonym:", "- *name"])])
        data, _ = assemble(lines + body(k))
        invalid(f"{k}-yaml-alias", k, data, "R8", "A YAML alias repeats the anchored genome value.")
        lines = with_metadata(k, replacements=[("  name: Homo sapiens", "  <<: {name: Homo sapiens}")])
        data, _ = assemble(lines + body(k))
        invalid(f"{k}-yaml-merge-key", k, data, "R8", "taxon uses a YAML merge key.")
        late = [Line(PREFIX[k] + b"funding: added after the sequence data")]
        data, _ = assemble(header(k) + body(k) + late)
        invalid(f"{k}-fhr-line-after-sequence", k, data, "R10",
                "An FHR line follows the first record; it is hashed, not ignored or merged.")
        second_metadata = [item.replace(GENOME, "Second concatenated genome") if item else item
                           for item in METADATA]
        second, _ = assemble(header(k, second_metadata) + body(k))
        data = plain[k][0] + second
        invalid(f"{k}-concatenated", k, data, "R10",
                "Two complete FHR files concatenated; each part has a correct checksum.")
        if k == "fasta":
            lines = with_metadata(k, insert=[(
                "documentation: Synthetic FHR conformance vector; not a real assembly.",
                ["vitalStats:", "  gcContent: .nan"],
            )])
            data, _ = assemble(lines + body(k))
            invalid(f"{k}-nan-vital-stats", k, data, "R13",
                    "vitalStats.gcContent is the YAML .nan, which is not a finite JSON number.")
            lines = with_metadata(k, insert=[(
                "documentation: Synthetic FHR conformance vector; not a real assembly.",
                ["vitalStats:", "  gcContent: .inf"],
            )])
            data, _ = assemble(lines + body(k))
            invalid(f"{k}-infinity-vital-stats", k, data, "R13",
                    "vitalStats.gcContent is the YAML .inf: not a finite JSON number, and also "
                    "above gcContent's maximum of 100.")

    for k in ("fasta", "gfa"):
        data, value = plain[k]
        valid(f"{k}-gzip", k, gzip_member(data), value, ["R1"],
              f"{k}-lf compressed as one gzip member; same checksum.", "gzip")
        valid(f"{k}-bgzf", k, bgzf(data), value, ["R1"],
              f"{k}-lf compressed as multi-block BGZF; same checksum.", "bgzf")
        split = data.index(b"checksum: ") + 20
        valid(f"{k}-gzip-multimember", k, multimember_gzip(data, split), value, ["R1"],
              f"{k}-lf as two gzip members split inside the checksum line; same checksum.",
              "gzip")
    data, _ = plain["fasta"]
    invalid("fasta-gzip-sequence-tampered", "fasta",
            gzip_member(data.replace(b"GGTTAACC", b"GGTTAACG")), "R3",
            "Compressed copy of a sequence-tampered file (checksum mismatch).", "gzip")
    MICRODATA_CHECKSUM[0] = plain["fasta"][1]
    build_microdata()
    build_jsonld()
    build_fhp()
    build_fhgff3()
    build_selection()
    build_extensions()
    build_cross_library()
    build_next_major()
    if not _CANONICAL_PARENT_PASS:
        canonical_parent_replacements()
        build_type_line_endings()


# FHP vectors (specs/006-protein-header contracts/conformance.md): the shared
# rules on amino-acid FASTA, and the FHP schema rules P1 and P2.

FHP_SCHEMA = f"{W3ID}fhp/{RELEASE}"
PROTEOME = "Synthetic FHP conformance protein set"
PARENT_CHECKSUM = "B" * 43 + "="  # Placeholder for a parent genome's checksum.


def parent_placeholder(value):
    """Preserve historical text; canonicalize case-specific replacement parents."""
    if _CANONICAL_PARENT_PASS:
        return base64.b64encode(base64.b64decode(value, validate=True)).decode('ascii')
    return value
# The FHP record as data, so the expected metadata of every vector is exact; the
# header lines are written from it by ``yaml_lines`` (standard library only).
FHP_RECORD = {
    "schema": FHP_SCHEMA,
    "schemaVersion": "1.0",
    "proteome": PROTEOME,
    "sourceType": "predicted",
    "taxon": {"name": "Homo sapiens", "uri": "https://identifiers.org/taxonomy:9606"},
    "version": VERSION,
    "metadataAuthor": [{"name": "Synthetic metadata author (placeholder)"}],
    "dateCreated": "2026-10-11",
    "derivedFrom": [{"headerType": "FHR", "checksum": PARENT_CHECKSUM,
                     "relationship": "translatedFrom"}],
    "documentation": "Synthetic FHP conformance vector; the parent checksum is a placeholder.",
}
FHP_EXPECTED = {"proteome": PROTEOME, "version": VERSION, "sourceType": "predicted"}
PLAIN_TEXT = re.compile(r"[A-Za-z][A-Za-z0-9 ()./_,;-]*(://[A-Za-z0-9./_:-]+)?")
YAML_WORDS = {"y", "yes", "n", "no", "true", "false", "on", "off", "null"}


def yaml_scalar(value):
    """A YAML scalar that reads back as ``value`` (str, int or bool only)."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if "\n" in value:  # A double-quoted scalar, which is also a JSON string.
        return json.dumps(value)
    if PLAIN_TEXT.fullmatch(value) and value.lower() not in YAML_WORDS \
            and not value.endswith((" ", ".")):
        return value
    return "'" + value.replace("'", "''") + "'"


def yaml_lines(value, indent=""):
    """Block YAML lines for a mapping whose values are scalars, mappings or lists."""
    lines = []
    for key, item in value.items():
        if isinstance(item, dict):
            lines.append(f"{indent}{key}:")
            lines += yaml_lines(item, indent + "  ")
        elif isinstance(item, list):
            lines.append(f"{indent}{key}:")
            for element in item:
                if isinstance(element, dict):
                    inner = yaml_lines(element, indent + "  ")
                    lines.append(indent + "- " + inner[0][len(indent) + 2:])
                    lines += inner[1:]
                else:
                    lines.append(f"{indent}- {yaml_scalar(element)}")
        else:
            lines.append(f"{indent}{key}: {yaml_scalar(item)}")
    return lines


def fhp_record(drop=(), **changes):
    """FHP_RECORD with ``changes`` applied and the keys in ``drop`` removed."""
    record = json.loads(json.dumps(FHP_RECORD))
    record.update(json.loads(json.dumps(changes)))
    for key in drop:
        record.pop(key)
    return record


def fhp_lines(record=FHP_RECORD):
    """FHP header lines for ``record`` (checksum line last), then the protein body."""
    return header("fhp-fasta", yaml_lines(record) + [None]) + body("fhp-fasta")


def fhp_valid(name, lines, rules, description, expected=FHP_EXPECTED, **options):
    data, value = assemble(lines, **options)
    valid(name, "fhp-fasta", data, value, rules, description)
    VALID[-1]["expected_metadata"] = expected
    return data, value


def fhp_invalid(name, record, rule, reason):
    data, value = assemble(fhp_lines(record))
    invalid(name, "fhp-fasta", data, rule, reason, metadata=dict(record, checksum=value))


def build_fhp():
    k = "fhp-fasta"
    data, value = fhp_valid("fhp-fasta-lf", fhp_lines(),
                            ["P1", "P2", "R1", "R2", "R3", "R4", "R7", "R10", "R17"],
                            "Protein FASTA with stops, rare and ambiguous residues, lower case "
                            "and a gap; LF line endings.")
    plain = data
    fhp_valid("fhp-fasta-crlf", fhp_lines(), ["P1", "R1", "R3"],
              "CRLF line endings; CR bytes are hashed.", endings=b"\r\n")
    fhp_valid("fhp-fasta-no-final-newline", fhp_lines(), ["P1", "R1"],
              "The last residue line has no terminator.", final_newline=False)
    lines = fhp_lines()
    lines.insert(0, Line(b"; ordinary comment before the FHP lines"))
    lines.insert(1, Line(b""))
    fhp_valid("fhp-fasta-comments-and-blank-lines", lines, ["P1", "R3", "R10"],
              "An ordinary comment and a blank line before the FHP lines; both are hashed.")
    lines = fhp_lines()
    doc = [i for i, line in enumerate(lines)
           if line.text.startswith(b";~documentation:")]
    assert len(doc) == 1
    lines[doc[0]] = Line(
        b';~documentation: "proteins \\x3E 50 aa; contact someone\\x40example.org"')
    fhp_valid("fhp-fasta-escaped-record-markers", lines, ["P1", "R11"],
              "An FHP value holding '>' and '@' written as \\x3E and \\x40 in a "
              "double-quoted scalar; it reads back with the real characters.",
              expected=dict(FHP_EXPECTED,
                            documentation="proteins > 50 aa; contact someone@example.org"))
    valid("fhp-fasta-gzip", k, gzip_member(plain), value, ["P1", "R1"],
          "fhp-fasta-lf compressed as one gzip member; same checksum.", "gzip")
    VALID[-1]["expected_metadata"] = FHP_EXPECTED
    valid("fhp-fasta-bgzf", k, bgzf(plain), value, ["P1", "R1"],
          "fhp-fasta-lf compressed as multi-block BGZF; same checksum.", "bgzf")
    VALID[-1]["expected_metadata"] = FHP_EXPECTED
    database = fhp_record(drop=["derivedFrom"], sourceType="database", source=[
        {"name": "Synthetic protein database (placeholder)", "release": "2026_03",
         "setIdentifier": "SYNTHETIC-SET-1"}])
    fhp_valid("fhp-fasta-database-source", fhp_lines(database), ["P1", "P2"],
              "sourceType database with a source entry and no derivedFrom.",
              expected=dict(FHP_EXPECTED, sourceType="database"))
    mixed = fhp_record(sourceType="mixed", source=[
        {"name": "Synthetic protein database (placeholder)", "sequenceCount": 1},
        {"name": "Synthetic manual curation (placeholder)",
         "description": "One sequence corrected by hand"}])
    fhp_valid("fhp-fasta-mixed-sources", fhp_lines(mixed), ["P1"],
              "sourceType mixed with a parent file, a database source and a contribution.",
              expected=dict(FHP_EXPECTED, sourceType="mixed"))
    rich = fhp_record(
        geneticCode=1,
        isoformPolicy="longestPerGene",
        predictionSoftware=[{"name": "Synthetic predictor (placeholder)", "version": "1.0.0",
                             "commandLineOption": ["--species", "human"]}],
        predictionProtocol="https://example.org/synthetic-protocol",
        sequenceStats={"sequenceCount": 2, "totalResidues": 42},
        completeness={"lineageDataset": "primates_odb10", "mode": "proteins",
                      "completeSingle": 1, "completeDuplicated": 0, "fragmented": 0,
                      "missing": 1, "total": 2},
    )
    fhp_valid("fhp-fasta-rich", fhp_lines(rich), ["P1"], "Every optional FHP field.")
    # #170 widens the lineageDataset pattern for dotted BUSCO dataset versions
    # (the user guide names diptera_odb12.2 in its result example). The vector
    # states FHP "1.2" and cites the v0.6.0 release, tagged 2026-11-13: a record
    # using a feature states the minor that added it (docs/SCHEMA-VERSIONS.md), and the
    # malformed-dot near misses below fail the old and the new pattern alike,
    # so they keep a v0.4.0 citation like the vector above.
    dotted = fhp_record(
        schema=f"{W3ID}fhp/{PREPARING_RELEASE}",
        schemaVersion="1.2",
        completeness={"lineageDataset": "diptera_odb12.2", "mode": "proteins",
                      "completeSingle": 1, "completeDuplicated": 0, "fragmented": 0,
                      "missing": 1, "total": 2},
    )
    fhp_valid("fhp-fasta-busco-lineage-dotted", fhp_lines(dotted), ["P1"],
              "BUSCO completeness with the dotted dataset version odb12.2 that FHP 1.2 allows (#170).")

    # #244: citing the newer release does not opt an older stated minor into
    # 1.2 fields. Keep all other values from the accepted dotted record.
    for minor in ("1.0", "1.1"):
        fhp_invalid(f"fhp-fasta-busco-lineage-dotted-version-{minor.replace('.', '-')}",
                    dict(dotted, schemaVersion=minor), "P1",
                    f"Dotted BUSCO dataset version with schemaVersion {minor}, citing "
                    "v0.6.0: the older stated minor retains its undotted pattern.")

    # Shared rules on protein bytes: normalising residues or stops breaks the checksum.
    data, _ = assemble(fhp_lines())
    invalid("fhp-fasta-sequence-tampered", k, data.replace(b"MKTAYIAKQ", b"MKTAYIAKE"), "R3",
            "A residue changed after the checksum was computed (checksum mismatch).")
    data, _ = assemble(fhp_lines(), hash_data=lambda b: b.replace(b"*\n", b"\n"))
    invalid("fhp-fasta-stop-normalized-checksum", k, data, "R1",
            "Checksum computed after removing terminal stop symbols.")
    data, _ = assemble(fhp_lines(), hash_data=lambda b: b.replace(b"mkta-yi", b"MKTA-YI"))
    invalid("fhp-fasta-case-normalized-checksum", k, data, "R1",
            "Checksum computed after upper-casing residues.")
    lines = fhp_lines()
    position = next(i for i, line in enumerate(lines) if line.excluded)
    lines.insert(2, Line(lines[position].text, excluded=True))
    data, _ = assemble(lines)
    invalid("fhp-fasta-two-checksum-lines", k, data, "R2",
            "Two root-level checksum lines with the same value.")
    data, _ = assemble(fhp_lines() + [Line(b";~funding: added after the protein records")])
    invalid("fhp-fasta-header-after-record", k, data, "R10",
            "An FHP line after the first protein record.")

    # P1: the metadata must validate against fhp.json.
    parent = FHP_RECORD["derivedFrom"][0]
    fhp_invalid("fhp-fasta-missing-source-type", fhp_record(drop=["sourceType"]),
                "P1", "No sourceType.")
    fhp_invalid("fhp-fasta-curated-source-type", fhp_record(sourceType="curated"),
                "P1", "sourceType curated is not an FHP value (use database or mixed).")
    fhp_invalid("fhp-fasta-genome-key", fhp_record(genome="Synthetic genome"),
                "P1", "The FHR-only key genome.")
    fhp_invalid("fhp-fasta-derived-from-no-checksum",
                fhp_record(derivedFrom=[{key: item for key, item in parent.items()
                                         if key != "checksum"}]),
                "P1", "A derivedFrom entry without a checksum.")
    fhp_invalid("fhp-fasta-derived-from-bad-relationship",
                fhp_record(derivedFrom=[dict(parent, relationship="encodes")]),
                "P1", "A derivedFrom relationship outside the shared vocabulary.")
    fhp_invalid("fhp-fasta-source-without-name", fhp_record(source=[{"release": "2026_03"}]),
                "P1", "A source entry without a name.")
    fhp_invalid("fhp-fasta-unused-genetic-code", fhp_record(geneticCode=7),
                "P1", "geneticCode 7 is not an NCBI translation table.")
    fhp_invalid("fhp-fasta-busco-no-lineage-version",
                fhp_record(completeness={"lineageDataset": "primates", "completeSingle": 1,
                                         "completeDuplicated": 0, "fragmented": 0,
                                         "missing": 1, "total": 2}),
                "P1", "A BUSCO lineage dataset without its version suffix (_odbNN).")
    # Near misses for the dotted dataset versions widened in #170: each fails
    # the old and the new pattern alike, so, like the vector above, it can
    # cite v0.4.0 and its outcome is release-independent.
    for suffix, dataset, defect in (
            ("trailing-dot", "primates_odb12.", "the last dot has no digits after it"),
            ("leading-dot", "primates_odb.12", "_odb is followed by a dot, not a digit"),
            ("letter-component", "primates_odb12.2b", "a version component is not all digits"),
            ("uppercase", "Primates_odb12.2", "dataset names are lower case"),
    ):
        fhp_invalid(f"fhp-fasta-busco-lineage-{suffix}",
                    fhp_record(completeness={"lineageDataset": dataset, "completeSingle": 1,
                                             "completeDuplicated": 0, "fragmented": 0,
                                             "missing": 1, "total": 2}),
                    "P1", f"A malformed dotted BUSCO dataset version: {defect}.")
    # JSON Schema patterns are ECMA-262 regular expressions, where $ without the
    # multiline flag matches only at the end of the string, so a value with a
    # trailing line feed fails ^...$. Python's re (and so Python validators that
    # use re.search) also lets $ match just before a final line feed.
    fhp_invalid("fhp-fasta-pattern-trailing-newline",
                fhp_record(completeness={"lineageDataset": "primates_odb10\n",
                                         "completeSingle": 1, "completeDuplicated": 0,
                                         "fragmented": 0, "missing": 1, "total": 2}),
                "P1", "The BUSCO lineageDataset ends with a line feed, which its pattern "
                "^...$ does not allow under ECMA-262 regular expressions; validators whose "
                "$ also matches before a final line feed (Python re) wrongly accept it.")
    # P2: the schema URL selects the header type.
    fhp_invalid("fhp-fasta-cites-fhr-schema", fhp_record(schema=ITEM_TYPE),
                "P2", "Protein metadata citing fhr.json is validated as FHR, and fails it.")


# FHGFF3 vectors (specs/007-gff3-header contracts/conformance.md): the shared
# rules on GFF3, with the header after ##gff-version 3 (G1), and the FHGFF3
# schema rules G2 and G3.

FHGFF3_SCHEMA = f"{W3ID}fhgff3/{RELEASE}"
ANNOTATION = "Synthetic FHGFF3 conformance annotation"
GENOME_LINK = {"headerType": "FHR", "checksum": PARENT_CHECKSUM, "relationship": "annotates"}
# Placeholders: no real assembly has this accession or this SeqCol digest.
GENOME_REFERENCE = {"accession": "SYNTHETIC_ASSEMBLY.1", "seqcol_id": "S" * 32,
                    "assemblyName": "SyntheticAssembly1"}
FHGFF3_RECORD = {
    "schema": FHGFF3_SCHEMA,
    "schemaVersion": "1.0",
    "annotation": ANNOTATION,
    "taxon": {"name": "Homo sapiens", "uri": "https://identifiers.org/taxonomy:9606"},
    "version": VERSION,
    "metadataAuthor": [{"name": "Synthetic metadata author (placeholder)"}],
    "dateCreated": "2026-10-13",
    "derivedFrom": [GENOME_LINK],
    "documentation": "Synthetic FHGFF3 conformance vector; genome identifiers are placeholders.",
}
FHGFF3_EXPECTED = {"annotation": ANNOTATION, "version": VERSION}
GFF3_VERSION = b"##gff-version 3"
GFF3_FEATURES = [
    b"ctg1\tsynthetic\tgene\t1\t20\t.\t+\t.\tID=gene1",
    b"ctg1\tsynthetic\tmRNA\t1\t20\t.\t+\t.\tID=mrna1;Parent=gene1",
    b"ctg1\tsynthetic\tCDS\t1\t18\t.\t+\t0\tID=cds1;Parent=mrna1",
]
GFF3_FASTA = [b"##FASTA", b">ctg1", b"ACGTACGTACGGTTAACCAT"]


def fhgff3_record(drop=(), **changes):
    """FHGFF3_RECORD with ``changes`` applied and the keys in ``drop`` removed."""
    record = json.loads(json.dumps(FHGFF3_RECORD))
    record.update(json.loads(json.dumps(changes)))
    for key in drop:
        record.pop(key)
    return record


def fhgff3_lines(record=FHGFF3_RECORD, before=(), after=(), features=True, fasta=False,
                 version=GFF3_VERSION):
    """##gff-version, ``before`` lines, the header, ``after`` lines, then the body."""
    lines = [Line(version)] + [Line(text) for text in before]
    lines += header("fhgff3", yaml_lines(record) + [None])
    lines += [Line(text) for text in after]
    if features:
        lines += [Line(text) for text in GFF3_FEATURES]
    if fasta:
        lines += [Line(text) for text in GFF3_FASTA]
    return lines


def fhgff3_valid(name, lines, rules, description, expected=FHGFF3_EXPECTED, **options):
    data, value = assemble(lines, **options)
    valid(name, "fhgff3", data, value, rules, description)
    VALID[-1]["expected_metadata"] = expected
    return data, value


def fhgff3_invalid(name, record, rule, reason):
    data, value = assemble(fhgff3_lines(record))
    invalid(name, "fhgff3", data, rule, reason, metadata=dict(record, checksum=value))


def build_fhgff3():
    k = "fhgff3"
    region = b"##sequence-region ctg1 1 20"
    species = b"##species https://identifiers.org/taxonomy:9606"
    data, value = fhgff3_valid(
        "fhgff3-minimal-checksum-link", fhgff3_lines(), ["G1", "G2", "G3", "R1", "R2", "R3",
                                                         "R4", "R7", "R10", "R17"],
        "The genome linked by its FHR checksum (derivedFrom annotates); header after "
        "##gff-version 3; LF line endings.")
    plain = data
    fhgff3_valid("fhgff3-minimal-reference-link",
                 fhgff3_lines(fhgff3_record(drop=["derivedFrom"],
                                            genomeReference=GENOME_REFERENCE)),
                 ["G2"], "The genome given by accession and SeqCol digest (genomeReference).")
    fhgff3_valid("fhgff3-both-links",
                 fhgff3_lines(fhgff3_record(genomeReference=GENOME_REFERENCE)),
                 ["G2"], "Both genome-link forms for the same genome; the checksum is "
                 "authoritative.")
    lines = fhgff3_lines(before=[region, b"#!genome-build Synthetic SyntheticAssembly1"])
    position = next(i for i, line in enumerate(lines) if line.text.startswith(b"#~taxon"))
    lines.insert(position, Line(species))
    lines.insert(position + 1, Line(b"# an ordinary comment among the header lines"))
    fhgff3_valid("fhgff3-directives-interleaved", lines, ["G1", "R3", "R10"],
                 "##sequence-region, #!genome-build, ##species and a comment before and between "
                 "#~ lines; all are hashed.")
    fhgff3_valid("fhgff3-directives-after-header", fhgff3_lines(after=[region, species]),
                 ["G1"], "Native directives after the #~ lines, before the first feature.")
    fhgff3_valid("fhgff3-triple-hash-before-features", fhgff3_lines(after=[b"###"]),
                 ["G1"], "A ### directive before any feature stays inside the leading block.")
    data, _ = fhgff3_valid("fhgff3-embedded-fasta", fhgff3_lines(fasta=True), ["G1", "R1", "R3"],
                           "A ##FASTA section after the features; its residues are hashed.")
    fhgff3_valid("fhgff3-header-only", fhgff3_lines(features=False), ["G1", "G2"],
                 "A header and no features: an empty annotation.")
    fhgff3_valid("fhgff3-version-3-1-26", fhgff3_lines(version=b"##gff-version 3.1.26"),
                 ["G1"], "##gff-version 3.1.26 on line 1.")
    fhgff3_valid("fhgff3-version-3-trailing-whitespace",
                 fhgff3_lines(version=b"##gff-version 3 \t"),
                 ["G1"], "##gff-version 3 followed by a space and a tab; G1 allows trailing "
                 "spaces or tabs.")
    fhgff3_valid("fhgff3-crlf", fhgff3_lines(), ["G1", "R1", "R3"],
                 "CRLF line endings; CR bytes are hashed.", endings=b"\r\n")
    valid("fhgff3-gzip", k, gzip_member(plain), value, ["G1", "R1"],
          "fhgff3-minimal-checksum-link compressed as one gzip member; same checksum.", "gzip")
    VALID[-1]["expected_metadata"] = FHGFF3_EXPECTED
    valid("fhgff3-bgzf", k, bgzf(plain), value, ["G1", "R1"],
          "fhgff3-minimal-checksum-link compressed as multi-block BGZF; same checksum.", "bgzf")
    VALID[-1]["expected_metadata"] = FHGFF3_EXPECTED
    fhgff3_valid("fhgff3-nested-parent-checksum",
                 fhgff3_lines(fhgff3_record(derivedFrom=[GENOME_LINK, {
                     "headerType": "FHGFF3", "checksum": parent_placeholder("C" * 43 + "="),
                     "relationship": "filteredFrom"}])),
                 ["G2", "R2", "R3"], "A second parent (a filtered FHGFF3 annotation); both nested "
                 "checksums are covered by the root checksum.")
    # #170: the dotted BUSCO dataset version, as for FHP: states FHGFF3 "1.2"
    # and cites the v0.6.0 release; the malformed-dot rejection under G2
    # below keeps a v0.4.0 citation.
    fhgff3_valid("fhgff3-busco-lineage-dotted",
                 fhgff3_lines(fhgff3_record(
                     schema=f"{W3ID}fhgff3/{PREPARING_RELEASE}",
                     schemaVersion="1.2",
                     completeness={"lineageDataset": "enterobacterales_odb12.2",
                                   "completeSingle": 1, "completeDuplicated": 0,
                                   "fragmented": 0, "missing": 1, "total": 2})),
                 ["G2"], "BUSCO completeness with the dotted dataset version odb12.2 that "
                 "FHGFF3 1.2 allows (#170).")

    for minor in ("1.0", "1.1"):
        fhgff3_invalid(
            f"fhgff3-busco-lineage-dotted-version-{minor.replace('.', '-')}",
            fhgff3_record(
                schema=f"{W3ID}fhgff3/{PREPARING_RELEASE}", schemaVersion=minor,
                completeness={"lineageDataset": "enterobacterales_odb12.2",
                              "completeSingle": 1, "completeDuplicated": 0,
                              "fragmented": 0, "missing": 1, "total": 2}),
            "G2", f"Dotted BUSCO dataset version with schemaVersion {minor}, citing "
            "v0.6.0: the older stated minor retains its undotted pattern.")

    # Shared rules and G1 placement.
    data, _ = assemble(fhgff3_lines(fasta=True))
    invalid("fhgff3-fasta-tampered", k, data.replace(b"GGTTAACCAT", b"GGTTAACCAA"), "R3",
            "A residue of the ##FASTA section changed after the checksum was computed.")
    lines = fhgff3_lines()
    position = next(i for i, line in enumerate(lines) if line.excluded)
    lines.insert(2, Line(lines[position].text, excluded=True))
    data, _ = assemble(lines)
    invalid("fhgff3-two-checksum-lines", k, data, "R2",
            "Two root-level checksum lines with the same value.")
    data, _ = assemble(fhgff3_lines() + [Line(b"#~funding: added after the features")])
    invalid("fhgff3-header-after-feature", k, data, "R10", "A #~ line after the first feature.")
    lines = fhgff3_lines(features=False) + [Line(b"##FASTA"),
                                            Line(b"#~funding: added after ##FASTA"),
                                            Line(b">ctg1"), Line(b"ACGTACGTAC")]
    data, _ = assemble(lines)
    invalid("fhgff3-header-after-fasta", k, data, "G1",
            "A #~ line after ##FASTA, before the first sequence line.")
    first, _ = assemble(fhgff3_lines())
    second, _ = assemble(fhgff3_lines())
    invalid("fhgff3-concatenated", k, first + second, "R10",
            "Two FHGFF3 files concatenated: the second #~ block follows features.")
    lines = fhgff3_lines()
    lines = lines[1:2] + lines[:1] + lines[2:]
    data, _ = assemble(lines)
    invalid("fhgff3-header-before-version", k, data, "G1",
            "A #~ line on line 1, before ##gff-version 3.")
    # Invalid near misses for the G1 version grammar; fair-bioheaders 0.8.2
    # enforces the full grammar (FAIR-bioHeaders-Tools#91), earlier releases
    # checked only the "##gff-version 3" prefix.
    for suffix, version in (("30", b"##gff-version 30"), ("3x", b"##gff-version 3x"),
                            ("3-1", b"##gff-version 3.1")):
        data, _ = assemble(fhgff3_lines(version=version))
        invalid(f"fhgff3-version-{suffix}", k, data, "G1",
                f"{version.decode()} on line 1: G1 allows only 3 or 3.x.y.")
    # G2: the metadata must validate against fhgff3.json.
    fhgff3_invalid("fhgff3-no-genome-link", fhgff3_record(drop=["derivedFrom"]), "G2",
                   "Neither an annotates link nor a genomeReference.")
    fhgff3_invalid("fhgff3-half-reference",
                   fhgff3_record(drop=["derivedFrom"],
                                 genomeReference={"accession": "SYNTHETIC_ASSEMBLY.1"}),
                   "G2", "A genomeReference without its SeqCol digest.")
    fhgff3_invalid("fhgff3-two-annotates",
                   fhgff3_record(derivedFrom=[GENOME_LINK,
                                              dict(GENOME_LINK, checksum=parent_placeholder("C" * 43 + "="))]),
                   "G2", "Two derivedFrom items with the relationship annotates.")
    fhgff3_invalid("fhgff3-annotates-fhp",
                   fhgff3_record(derivedFrom=[dict(GENOME_LINK, headerType="FHP")]),
                   "G2", "An annotates link whose parent is not an FHR genome.")
    fhgff3_invalid("fhgff3-fhr-only-key", fhgff3_record(genome="Synthetic genome"), "G2",
                   "The FHR-only key genome.")
    fhgff3_invalid("fhgff3-busco-lineage-trailing-dot",
                   fhgff3_record(completeness={"lineageDataset": "primates_odb12.",
                                               "completeSingle": 1, "completeDuplicated": 0,
                                               "fragmented": 0, "missing": 1, "total": 2}),
                   "G2", "A malformed dotted BUSCO dataset version: the last dot has no "
                   "digits after it (#170).")
    # G3: the schema URL selects the header type.
    fhgff3_invalid("fhgff3-cites-fhr-schema", fhgff3_record(schema=ITEM_TYPE), "G3",
                   "Annotation metadata citing fhr.json is validated as FHR, and fails it.")



# Schema-selection vectors (docs/SCHEMA-VERSIONS.md, specs/012-schema-versioning): the same
# header citing different schema URLs. Every one has a correct checksum, so the outcome
# depends only on the schema the reader selects.

def selection_metadata(schema, version="'2.0'"):
    return [f"schema: {schema}" if item == f"schema: {FHR_SCHEMA}" else
            f"schemaVersion: {version}" if item == "schemaVersion: '2.0'" else item
            for item in METADATA]


def selection_valid(name, schema, version, rules, description, expected_version):
    data, value = assemble(header("fasta", selection_metadata(schema, version)) + body("fasta"))
    valid(name, "fasta", data, value, rules, description)
    VALID[-1]["expected_metadata"] = dict(EXPECTED_METADATA, schema=schema,
                                          schemaVersion=expected_version)


def selection_invalid(name, schema, version, rule, reason, result=None):
    data, _ = assemble(header("fasta", selection_metadata(schema, version)) + body("fasta"))
    invalid(name, "fasta", data, rule, reason, result=result)


def build_selection():
    raw_main, raw_tag = f"{RAW}main/fhr.json", f"{RAW}{RELEASE}/fhr.json"
    selection_valid("fasta-schema-raw-main", raw_main, "'2.0'", ["V1"],
                    "The raw-main URL selects the current FHR schema (2.0).", "2.0")
    # V6: FHR 1 writers cited raw-main with the number 1, usually written 1.0.
    # It replaces the retired fasta-schema-raw-main-version-1 (invalid before V6).
    selection_valid("fasta-schema-raw-main-version-1-0", raw_main, "1.0", ["V6"],
                    "An FHR 1 record: raw-main with schemaVersion 1.0, as FHR 1 writers wrote "
                    "it, is checked against the v0.3.1 schema (deprecated, not invalid). It "
                    "replaces the retired invalid vector fasta-schema-raw-main-version-1.", 1)
    selection_valid("fasta-schema-raw-main-version-1-integer", raw_main, "1", ["V6"],
                    "An FHR 1 record: raw-main with schemaVersion 1 is checked against the "
                    "v0.3.1 schema; 1 and 1.0 are the same number.", 1)
    selection_valid("fasta-schema-canonical-raw-main-version-1", f"{RAW_CANONICAL}main/fhr.json",
                    "1", ["V6"], "The raw-main URL under the repository's current name with "
                    "schemaVersion 1 is an FHR 1 record too.", 1)
    data, _ = assemble(header("fasta", selection_metadata(raw_main, "1")[:-1] + [
        "vitalStats:", "  N50: not recorded", None]) + body("fasta"))
    invalid("fasta-schema-raw-main-version-1-invalid", "fasta", data, "V6",
            "An FHR 1 record whose vitalStats.N50 is not an integer: the v0.3.1 schema it is "
            "checked against rejects it.")
    selection_invalid("fasta-schema-raw-main-version-string-1", raw_main, "'1'", "V1",
                      "schemaVersion is the string '1', not the number 1, so V6 does not apply: "
                      "raw-main selects the current schema (2.0), which rejects it.")
    selection_invalid("fasta-schema-raw-main-version-true", raw_main, "true", "V1",
                      "schemaVersion is a boolean, not the number 1, so V6 does not apply: "
                      "raw-main selects the current schema (2.0), which rejects it.")
    selection_valid("fasta-schema-raw-tag", raw_tag, "'2.0'", ["V2"],
                    f"The {RELEASE} raw tag URL selects the {RELEASE} FHR schema.", "2.0")
    selection_invalid("fasta-schema-raw-tag-version-1", raw_tag, "1", "V2",
                      f"The {RELEASE} schema requires schemaVersion '2.0', not 1.")
    selection_valid("fasta-schema-w3id-trailing-slash", f"{FHR_SCHEMA}/", "'2.0'", ["V3"],
                    "A w3id release URL with a trailing slash is the same URL.", "2.0")
    selection_valid("fasta-schema-v0.3.1", f"{W3ID}fhr/v0.3.1", "1", ["V3"],
                    "A file citing v0.3.1 is checked against the v0.3.1 schema, which "
                    "requires the number 1, even though the current schema is 2.0.", 1)
    selection_invalid("fasta-schema-v0.3.1-version-2.0", f"{W3ID}fhr/v0.3.1", "'2.0'", "V3",
                      "The v0.3.1 schema is selected, and it requires schemaVersion 1.")
    selection_invalid("fasta-schema-unknown-release", f"{W3ID}fhr/v0.0.0", "'2.0'", "V4",
                      "v0.0.0 is not a release; the result is unsupported-version, not a check "
                      "against another schema.", result=UNSUPPORTED)
    selection_invalid("fasta-schema-branch-ref", f"{RAW}release-v0.4/fhr.json", "'2.0'", "V4",
                      "A raw URL whose ref is a branch, not main or a release tag, is "
                      "unsupported-version.", result=UNSUPPORTED)
    selection_valid("fasta-schema-other-value", "https://example.org/schemas/my-fhr-profile.json",
                    "'2.0'", ["V5"],
                    "A schema value that is not a FAIR-bioHeaders schema URL is FHR, checked "
                    "against the current FHR schema.", "2.0")
    selection_invalid("fasta-schema-other-value-version-1",
                      "https://example.org/schemas/my-fhr-profile.json", "1", "V5",
                      "Any other schema value is checked against the current FHR schema (2.0), "
                      "so schemaVersion 1 fails.")
    selection_valid("fasta-schema-canonical-raw-main", f"{RAW_CANONICAL}main/fhr.json", "'2.0'",
                    ["V1"], "The raw-main URL under the repository's current name selects the "
                    "current FHR schema, as the old name does.", "2.0")
    selection_valid("fasta-schema-canonical-raw-tag", f"{RAW_CANONICAL}{RELEASE}/fhr.json",
                    "'2.0'", ["V2"], f"The {RELEASE} raw tag URL under the repository's current "
                    f"name selects the {RELEASE} FHR schema.", "2.0")
    fhp_valid("fhp-fasta-schema-canonical-raw-main",
              fhp_lines(fhp_record(schema=f"{RAW_CANONICAL}main/fhp.json")), ["V1"],
              "The raw-main FHP URL under the repository's current name selects the current "
              "FHP schema.")
    fhgff3_valid("fhgff3-schema-canonical-raw-main",
                 fhgff3_lines(fhgff3_record(schema=f"{RAW_CANONICAL}main/fhgff3.json")), ["V1"],
                 "The raw-main FHGFF3 URL under the repository's current name selects the "
                 "current FHGFF3 schema.")
    fhp_valid("fhp-fasta-schema-raw-tag", fhp_lines(fhp_record(schema=f"{RAW}{RELEASE}/fhp.json")),
              ["V2", "V4"], f"The {RELEASE} release publishes FHP, so its raw tag URL selects "
              "the FHP 1.0 schema.")
    data, value = assemble(fhp_lines(fhp_record(schema=f"{W3ID}fhp/v0.3.1")))
    invalid("fhp-fasta-schema-release-without-type", "fhp-fasta", data, "V4",
            "v0.3.1 published no FHP schema; the result is unsupported-version.",
            result=UNSUPPORTED)
    fhgff3_valid("fhgff3-schema-raw-main", fhgff3_lines(fhgff3_record(schema=f"{RAW}main/fhgff3.json")),
                 ["V1"], "The raw-main FHGFF3 URL selects the current FHGFF3 schema.")
    data, value = assemble(fhgff3_lines(fhgff3_record(schema=f"{W3ID}fhgff3/v0.0.0")))
    invalid("fhgff3-schema-unknown-release", "fhgff3", data, "V4",
            "v0.0.0 is not a release; the result is unsupported-version.", result=UNSUPPORTED)
    # V6 in microdata and JSON-LD: the same FHR 1 record.
    import make_jsonld

    fhr1 = md_expect(schema=raw_main, schemaVersion=1)
    md_valid("microdata-schema-raw-main-version-1", md_page(md_content(fhr1, replace={
        "schemaVersion": '<span itemprop="schemaVersion">1</span>'})), fhr1, ["M3", "V6"],
             "An FHR 1 record with an untyped schemaVersion: 1 is read as the number the "
             "selected v0.3.1 schema defines, and the record is checked against v0.3.1.")
    jsonld_valid("jsonld-schema-raw-main-version-1", make_jsonld.to_jsonld(fhr1), fhr1,
                 ["J1", "V6"], "An FHR 1 record in canonical JSON-LD: raw-main with "
                 "schemaVersion the number 1 is checked against the v0.3.1 schema.")

# Microdata vectors. The checksum is an ordinary value here (the fasta-lf
# checksum), so these vectors pin the extracted metadata instead.

MICRODATA_CHECKSUM = [None]
MD_ROOT = f'itemscope itemtype="{ITEM_TYPE}"'
PERSON = "https://schema.org/Person"


def md_base():
    return {
        "schema": FHR_SCHEMA,
        "schemaVersion": "2.0",
        "genome": GENOME,
        "taxon": {"name": "Homo sapiens", "uri": "https://identifiers.org/taxonomy:9606"},
        "version": VERSION,
        "metadataAuthor": [{"name": "Synthetic metadata author (placeholder)"}],
        "assemblyAuthor": [{"name": "Synthetic assembly author (placeholder)"}],
        "dateCreated": "2026-10-08",
        "masking": MASKING,
        "documentation": "Synthetic FHR conformance vector; not a real assembly.",
        "checksum": MICRODATA_CHECKSUM[0],
    }


def md_property(key, value):
    """One property in the converter's typed serialization (docs/MICRODATA.md)."""
    prop = escape(key, quote=True)
    if isinstance(value, dict):
        content = "".join(md_property(k, v) for k, v in value.items())
        return f'<span itemprop="{prop}" itemscope data-fhr-type="object">{content}</span>'
    if isinstance(value, list):
        content = "".join(md_property("item", v) for v in value)
        return f'<span itemprop="{prop}" data-fhr-type="array">{content}</span>'
    if isinstance(value, bool):
        kind, text = "boolean", json.dumps(value)
    elif isinstance(value, int):
        kind, text = "integer", json.dumps(value)
    elif isinstance(value, float):
        kind, text = "number", json.dumps(value)
    else:
        kind, text = "string", value
    return f'<span itemprop="{prop}" data-fhr-type="{kind}">{escape(text)}</span>'


def md_content(metadata=None, replace=None, after=None):
    """Typed properties for ``metadata``; ``replace`` maps a key to its own markup
    ("" drops it) and ``after`` maps a key to markup inserted after it."""
    metadata = md_base() if metadata is None else metadata
    replace, after = replace or {}, after or {}
    parts = []
    for key, value in metadata.items():
        parts.append(replace[key] if key in replace else md_property(key, value))
        parts.append(after.get(key, ""))
    return "".join(parts)


def md_page(content, root=MD_ROOT, before="", after="", bom=False):
    text = (
        '<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
        "<title>FHR conformance vector</title></head><body>\n"
        f"{before}<div {root}>{content}</div>{after}\n</body></html>\n"
    )
    return (b"\xef\xbb\xbf" if bom else b"") + text.encode("utf-8")


def md_expect(**changes):
    metadata = md_base()
    for key, value in changes.items():
        if value is None:
            metadata.pop(key)
        else:
            metadata[key] = value
    return metadata


def md_valid(name, data, metadata, rules, description):
    VALID.append(dict(name=name, kind="microdata", data=data, metadata=metadata, rules=rules,
                      description=description, compression=None, status="valid"))


def md_invalid(name, data, rule, reason, metadata=None):
    INVALID.append(dict(name=name, kind="microdata", data=data, rule=rule, reason=reason,
                        metadata=metadata, compression=None, status="invalid"))


def build_microdata():
    s = 'data-fhr-type="string"'
    canonical = md_base()
    canonical.update({
        "genomeSynonym": ["synthetic conformance genome"],
        "instrument": [],
        "identifier": ["example:conformance-1"],
        "relatedLink": ["https://example.org/synthetic"],
        "assemblySoftware": [{"name": "synthetic-assembler", "version": "1.2.3",
                              "commandLineOption": ["-t", "2"]}],
        "assemblyProtocol": "https://example.org/protocols/synthetic-assembly",
        "vitalStats": {"N50": 20, "L50": 1, "totalBasePairs": 20, "gcContent": 45.5,
                       "readTechnology": "synthetic"},
    })
    md_valid("microdata-canonical", md_page(md_content(canonical)), canonical,
             ["M1", "M3", "M4", "R13"],
             "The converter's typed serialization: nested objects, arrays, an empty "
             "array, integers and numbers.")

    md_valid("microdata-first-attribute-wins", md_page(
        md_content(replace={
            "genome": f'<span itemprop="genome" itemprop="version" {s} '
                      f'data-fhr-type="number">{GENOME}</span>',
            "version": f'<span itemprop="version" {s} data-fhr-type="integer">{VERSION}</span>',
            "dateCreated": '<time itemprop="dateCreated" datetime="2026-10-08" '
                           'datetime="1999-01-01">yesterday</time>',
        }),
        root=f'itemscope itemtype="{ITEM_TYPE}" itemtype="https://schema.org/Dataset"',
    ), md_expect(), ["R9", "M2"],
        "Repeated itemtype, itemprop, data-fhr-type and datetime attributes; the "
        "first of each applies.")

    md_valid("microdata-itemtype-token-list", md_page(
        md_content(),
        root=f'itemscope itemtype="https://schema.org/Dataset\n  {ITEM_TYPE}\t'
             f'https://example.org/types/Genome "',
    ), md_expect(), ["R9", "M1"],
        "The root itemtype lists the FHR type among other types, separated by spaces, "
        "a tab and a newline.")

    author = [{"name": "Synthetic author of metadata and assembly"}]
    md_valid("microdata-itemprop-token-list", md_page(md_content(replace={
        "genome": f'<span itemprop="\tgenome  " {s}>{GENOME}</span>',
        "metadataAuthor": md_property("metadataAuthor", author).replace(
            'itemprop="metadataAuthor"', 'itemprop=" metadataAuthor\tassemblyAuthor\n"'),
        "assemblyAuthor": "",
    })), md_expect(metadataAuthor=author, assemblyAuthor=author), ["R9"],
        "One element supplies both metadataAuthor and assemblyAuthor through an itemprop "
        "token list; another itemprop has surrounding whitespace.")

    md_valid("microdata-implied-end-tags", md_page(md_content(replace={
        "documentation": f'<p itemprop="documentation" {s}>Paragraph closed by the next '
                         "p start tag.<p>Unrelated paragraph closed by the list.",
        "genomeSynonym": "",
        "version": "",
        "masking": "",
        "dateCreated": "",
    }, after={
        "documentation": f'<ul itemprop="genomeSynonym" data-fhr-type="array">'
                         f'<li itemprop="item" {s}>first synonym'
                         f'<li itemprop="item" {s}>second synonym</ul>'
                         f'<table><tr><td itemprop="version" {s}>{VERSION}'
                         f'<td itemprop="masking" {s}>{MASKING}'
                         "<tr><td>unrelated cell<td>another cell</table>"
                         f'<dl><dt>Created<dd itemprop="dateCreated" {s}>2026-10-08'
                         "<dt>Note<dd>unrelated definition</dl>",
    })), md_expect(dateCreated=None, masking=None, version=None, documentation=None) | {
        "documentation": "Paragraph closed by the next p start tag.",
        "genomeSynonym": ["first synonym", "second synonym"],
        "version": VERSION, "masking": MASKING, "dateCreated": "2026-10-08",
    }, ["M2"],
        "Unclosed p, li, td, tr, dt and dd elements inside the FHR scope end where HTML "
        "implies their end tags.")

    md_valid("microdata-nested-unrelated-scope", md_page(
        md_content(after={
            "genome": f'<div itemscope itemtype="{PERSON}"><span itemprop="name">Leaked '
                      'Person</span><span itemprop="genome">Leaked genome</span>'
                      '<span itemprop="version">9.9.9</span></div>',
            "taxon": '<div itemscope><span itemprop="dateCreated">1999-01-01</span>'
                     '<span itemprop="masking">hard-masked</span></div>',
        }),
        before=f'<div itemscope itemtype="{PERSON}"><span itemprop="genome">Genome '
               "outside the FHR scope</span></div>",
    ), md_expect(), ["M1"],
        "Item scopes without itemprop, inside and before the FHR scope, hold genome, "
        "version, dateCreated and masking properties that are not FHR values.")

    links = ["https://example.org/images/synthetic.png", "https://example.org/synthetic"]
    vital = {"N50": 20, "gcContent": 45.5}
    md_valid("microdata-value-attributes", md_page(md_content(replace={
        "dateCreated": '<time itemprop="dateCreated" datetime="2026-10-08">8 October '
                       "2026</time>",
        "version": f'<data itemprop="version" value="{VERSION}">version one</data>',
        "masking": f'<meta itemprop="masking" content="{MASKING}">',
        "taxon": '<span itemprop="taxon" itemscope data-fhr-type="object">'
                 f'<span itemprop="name" {s}>Homo sapiens</span>'
                 '<a itemprop="uri" href="https://identifiers.org/taxonomy:9606">NCBI '
                 "Taxonomy 9606</a></span>",
    }, after={
        "checksum": '<link itemprop="assemblyProtocol" '
                    'href="https://example.org/protocols/synthetic-assembly">'
                    f'<span itemprop="relatedLink" data-fhr-type="array">'
                    f'<img itemprop="item" src="{links[0]}" alt="figure">'
                    f'<a itemprop="item" href="{links[1]}">project page</a></span>'
                    '<span itemprop="vitalStats" itemscope data-fhr-type="object">'
                    '<data itemprop="N50" value="20" data-fhr-type="integer">twenty</data>'
                    '<meter itemprop="gcContent" value="45.5" min="0" max="100" '
                    'data-fhr-type="number">about half</meter></span>',
    })), md_expect(assemblyProtocol="https://example.org/protocols/synthetic-assembly",
                   relatedLink=links, vitalStats=vital), ["M2", "M3"],
        "time[datetime], data[value], meter[value], meta[content], a[href], "
        "link[href] and img[src] supply the value instead of the element text.")

    md_valid("microdata-value-attributes-elsewhere-ignored", md_page(md_content(replace={
        "genome": f'<span itemprop="genome" content="Wrong content" value="Wrong value" '
                  f'{s}>{GENOME}</span>',
        "version": f'<div itemprop="version" value="9.9.9" datetime="2000-01-01">{VERSION}</div>',
        "documentation": '<p itemprop="documentation" href="https://example.org/wrong" '
                         f'src="https://example.org/wrong.png" {s}>'
                         "Synthetic FHR conformance vector; not a real assembly.</p>",
        "masking": f'<b itemprop="masking" content="soft-masked">{MASKING}</b>',
        "dateCreated": '<time itemprop="dateCreated">2026-10-08</time>',
        "taxon": '<span itemprop="taxon" itemscope data-fhr-type="object">'
                 f'<span itemprop="name" datetime="2001-01-01" {s}>Homo sapiens</span>'
                 '<span itemprop="uri" href="https://example.org/wrong" '
                 f'{s}>https://identifiers.org/taxonomy:9606</span></span>',
    })), md_expect(), ["M2"],
        "content, value, datetime, href and src on elements that do not define them "
        "are ignored; a time without datetime uses its text.")

    md_valid("microdata-html-escaping", md_page(md_content(replace={
        "genome": f'<span itemprop="genome" {s}>Synthetic &lt;script&gt;alert(1)'
                  "&lt;/script&gt; &amp; &quot;double&quot; &#39;single&#39; "
                  "&amp;lt;literal&amp;gt;</span>",
        "documentation": '<meta itemprop="documentation" content="Attribute text: a '
                         '&amp; b &lt;c&gt; &quot;d&quot; &#x27;e&#x27;">',
    })), md_expect(
        genome="Synthetic <script>alert(1)</script> & \"double\" 'single' &lt;literal&gt;",
        documentation="Attribute text: a & b <c> \"d\" 'e'",
    ), ["M2", "M3"],
        "Escaped markup, ampersands and quotes in text and in an attribute decode once, "
        "exactly; nothing is executed.")

    unicode_genome = "Synthetic genome café µm — 測試 🧬"
    spaced = "  Leading and trailing spaces,\ta tab and\na newline are kept.  "
    authors = [{"name": "Zoë Ångström 測試"}]
    md_valid("microdata-non-ascii", md_page(md_content(
        replace={
            "genome": md_property("genome", unicode_genome),
            "documentation": md_property("documentation", spaced),
            "metadataAuthor": f'<span itemprop="metadataAuthor" data-fhr-type="array">'
                              f'<span itemprop="item" itemscope data-fhr-type="object">'
                              f'<span itemprop="name" {s}>Zo&euml; &Aring;ngstr&ouml;m '
                              "&#x6E2C;&#35430;</span></span></span>",
        })), md_expect(genome=unicode_genome, documentation=spaced, metadataAuthor=authors),
        ["M2", "M3"],
        "Non-ASCII UTF-8 text and character references; a typed string keeps its "
        "leading, trailing and inner whitespace.")

    md_valid("microdata-utf8-bom", md_page(md_content(), bom=True), md_expect(), ["R7"],
             "HTML metadata beginning with a UTF-8 byte order mark, which is ignored.")

    typed = md_expect(version="2")
    typed.update({
        "genomeSynonym": ["2", "true", "null", "1.0"],
        "instrument": [],
        "assemblySoftware": [{"name": "synthetic-assembler", "commandLineOption": ["-k", "31"]}],
        "vitalStats": {"N50": 16, "N90": 0, "totalBasePairs": 16, "gcContent": 37.5,
                       "readTechnology": "100"},
    })
    md_valid("microdata-typed-values", md_page(md_content(typed)), typed, ["M3"],
             "data-fhr-type keeps number-like strings as strings, integers as integers, "
             "numbers as numbers and an empty array as an empty array.")

    untyped = md_expect()
    untyped.update({
        "genomeSynonym": ["only synonym"],
        "identifier": ["example:one", "example:two"],
        "vitalStats": {"N50": 16, "gcContent": 37.5},
    })
    md_valid("microdata-untyped-schema-values", md_page(md_content(untyped, replace={
        "schemaVersion": '<span itemprop="schemaVersion">2.0</span>',
        "genomeSynonym": '<span itemprop="genomeSynonym">only synonym</span>',
        "identifier": '<span itemprop="identifier">example:one</span>'
                      '<span itemprop="identifier">example:two</span>',
        "vitalStats": '<div itemprop="vitalStats" itemscope><span itemprop="N50">16</span>'
                      '<span itemprop="gcContent">37.5</span></div>',
        "metadataAuthor": '<div itemprop="metadataAuthor" itemscope><span itemprop="name">'
                          "Synthetic metadata author (placeholder)</span></div>",
    })), untyped, ["M3", "M4"],
        "Plain microdata without data-fhr-type: schema numbers are converted, a single "
        "value of a list field becomes a one-item list, repeated values become a list.")

    # Invalid vectors.
    md_invalid("microdata-no-fhr-scope", md_page(
        md_content(), root='itemscope itemtype="https://schema.org/Dataset"'), "M1",
        "The only item scope has a Schema.org type, not the FHR type.")
    md_invalid("microdata-two-fhr-scopes", md_page(md_content(), after=f"<div {MD_ROOT}>"
                                                    f"{md_content()}</div>"), "M1",
               "Two complete FHR item scopes.")
    md_invalid("microdata-genome-only-in-nested-scope", md_page(md_content(replace={
        "genome": f'<div itemscope itemtype="{PERSON}"><span itemprop="genome" {s}>'
                  f"{GENOME}</span></div>"})), "M1",
        "genome appears only inside a nested item scope without itemprop, so the FHR "
        "item has no genome.")
    md_invalid("microdata-itemref", md_page(
        md_content(), root=f'itemscope itemref="fhr-extra" itemtype="{ITEM_TYPE}"',
        after=f'<p id="fhr-extra" itemprop="reuseConditions" {s}>CC0-1.0</p>'), "M1",
        "The FHR item has an itemref attribute, which FHR microdata does not support: a "
        "reader that followed it would add reuseConditions from outside the scope.")
    md_invalid("microdata-itemtype-repeated-attribute", md_page(
        md_content(),
        root=f'itemscope itemtype="https://schema.org/Dataset" itemtype="{ITEM_TYPE}"'), "R9",
        "The FHR type is only in a second itemtype attribute; the first applies, so there "
        "is no FHR item scope.")
    md_invalid("microdata-itemprop-repeated-attribute", md_page(md_content(replace={
        "genome": f'<span itemprop="genomeName" itemprop="genome" {s}>{GENOME}</span>'})),
        "R9", "genome is only in a second itemprop attribute; the first (genomeName, not an "
        "FHR property) applies, so genome is missing.")
    md_invalid("microdata-type-mismatch", md_page(md_content(after={
        "checksum": '<span itemprop="vitalStats" itemscope data-fhr-type="object">'
                    '<span itemprop="gcContent" data-fhr-type="number">abc</span></span>'})),
        "M3", "gcContent is declared a number but its text is abc.")
    md_invalid("microdata-type-mismatch-value-attribute", md_page(md_content(after={
        "checksum": '<span itemprop="vitalStats" itemscope data-fhr-type="object">'
                    '<data itemprop="N50" value="sixteen" data-fhr-type="integer">16</data>'
                    "</span>"})),
        "M3", "N50 is declared an integer; its value comes from data[value], sixteen, not "
        "from the text 16.")
    md_invalid("microdata-value-attribute-applies", md_page(md_content(replace={
        "masking": f'<data itemprop="masking" value="partly">{MASKING}</data>'})), "M2",
        "masking comes from data[value], partly, which fhr.json does not allow; the text "
        f"{MASKING} is not the value.")
    md_invalid("microdata-repeated-single-valued", md_page(md_content(after={
        "genome": f'<span itemprop="genome" {s}>Second genome value</span>'})), "M4",
        "genome has two values; fhr.json allows one string.")
    bad = md_expect()
    bad["vitalStats"] = {"gcContent": 150}
    md_invalid("microdata-schema-invalid", md_page(md_content(bad)), "M4",
               "Well-formed microdata whose gcContent of 150 exceeds the fhr.json maximum "
               "of 100.", metadata=bad)



# JSON-LD vectors (docs/JSONLD.md). The checksum is an ordinary value, as in microdata.

ORCID_EXAMPLE = "https://orcid.org/0000-0002-1825-0097"  # ORCID's documented example iD.
# Values that end or re-open an HTML script element unless '<', '>' and '&' are
# escaped (J8), with CDATA's end and the line and paragraph separators.
SCRIPT_HOSTILE = ("</script>", "<!--<script>", "]]>", "a & b < c > d",
                  "line\u2028separator\u2029end")
EXPORT_CONTEXT = {
    "id": "https://example.org/datasets/synthetic-conformance",
    "url": "https://example.org/genomes/synthetic-conformance",
    "keywords": ["synthetic", "conformance vector"],
}


def jsonld_record(**changes):
    record = md_base()
    record.update({
        "genomeSynonym": ["synthetic conformance genome"],
        "assemblyAuthor": [{"name": "Josiah Carberry (ORCID example iD)", "uri": ORCID_EXAMPLE}],
        "identifier": ["example:conformance-1"],
        "relatedLink": ["https://example.org/synthetic"],
        "reuseConditions": "CC0-1.0",
        "assemblySoftware": [{"name": "synthetic-assembler", "version": "1.2.3",
                              "commandLineOption": ["-t", "2"]}],
        "vitalStats": {"N50": 20, "L50": 1, "totalBasePairs": 20, "gcContent": 45.5},
    })
    record.update(changes)
    return record


def jsonld_bytes(document):
    return (json.dumps(document, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def reordered(value):
    """The same JSON value with every object's keys in reverse order."""
    if isinstance(value, dict):
        return {key: reordered(value[key]) for key in reversed(list(value))}
    if isinstance(value, list):
        return [reordered(item) for item in value]
    return value


def jsonld_valid(name, document, metadata, rules, description, data=None, warnings=None):
    VALID.append(dict(name=name, kind="jsonld",
                      data=jsonld_bytes(document) if data is None else data,
                      metadata=metadata, rules=rules, description=description,
                      compression=None, status="valid", warnings=warnings))


def jsonld_invalid(name, data, rule, reason, metadata=None):
    INVALID.append(dict(name=name, kind="jsonld", data=data, rule=rule, reason=reason,
                        metadata=metadata, compression=None, status="invalid"))


SDO_IRI = "http://schema.org/"
FHR_IRI = "https://w3id.org/fair-bioheaders/terms#"
XSD_IRI = "http://www.w3.org/2001/XMLSchema#"
VOCAB_CONTEXT = {"@vocab": SDO_IRI, "fhr": FHR_IRI}


def _iri(curie, scope):
    prefix, _, rest = curie.partition(":")
    namespace = scope.get(prefix, {"xsd": XSD_IRI}.get(prefix))
    return namespace + rest if isinstance(namespace, str) else curie


def _scope_of(term):
    return term["@context"][1] if isinstance(term, dict) and "@context" in term else None


def expand_canonical(document):
    """The JSON-LD 1.1 expanded form of a canonical document whose context is the
    embedded FHR context. Covers only what that context uses."""
    root = document["@context"]

    def node(value, scope):
        out = {}
        for key, item in value.items():
            if key == "@context":
                continue
            if key == "@type":
                kinds = item if isinstance(item, list) else [item]
                out["@type"] = [_iri(scope[kind], scope) for kind in kinds]
                continue
            term = scope[key]
            if term == "@id":
                out["@id"] = item
                continue
            items = item if isinstance(item, list) else [item]
            child = _scope_of(term)
            values = []
            for entry in items:
                if child is not None and isinstance(entry, dict):
                    values.append(node(entry, child))
                elif term.get("@type") == "@id":
                    values.append({"@id": entry})
                elif term.get("@type") == "xsd:date":
                    values.append({"@type": XSD_IRI + "date", "@value": entry})
                else:
                    values.append({"@value": entry})
            if term.get("@container") == "@list":
                values = [{"@list": values}]
            out[_iri(term["@id"], scope)] = values
        return out

    return [node(document, root)]


def vocab_compact(expanded):
    """Compact an expanded node against {"@vocab": schema.org, "fhr": ...} only:
    single values unwrapped, untyped values as plain JSON, and typed values,
    IRIs and lists kept as objects."""
    def key(iri):
        if iri.startswith(SDO_IRI):
            return iri[len(SDO_IRI):]
        return "fhr:" + iri[len(FHR_IRI):]

    def value(item):
        if isinstance(item, dict) and set(item) == {"@value"}:
            return item["@value"]
        if isinstance(item, dict) and "@list" in item:
            return {"@list": [value(entry) for entry in item["@list"]]}
        if isinstance(item, dict) and "@value" not in item and set(item) != {"@id"}:
            return node(item)
        return item

    def node(item):
        out = {}
        for name, items in item.items():
            if name == "@id":
                out["@id"] = items
            elif name == "@type":
                kinds = [key(kind) for kind in items]
                out["@type"] = kinds[0] if len(kinds) == 1 else kinds
            else:
                values = [value(entry) for entry in items]
                out[key(name)] = values[0] if len(values) == 1 else values
        return out

    return {"@context": VOCAB_CONTEXT, **node(expanded[0])}


def build_jsonld():
    import make_jsonld

    write = make_jsonld.to_jsonld
    record = jsonld_record()
    jsonld_valid("jsonld-canonical-embedded", write(record), record, ["J1", "J2", "J6", "J7"],
                 "Writer output: the embedded context, @type on the record and on every "
                 "nested node, a name-only author typed Agent and an ORCID author typed Person.")
    by_url = dict(write(record), **{"@context": make_jsonld.RAW_MAIN_CONTEXT_URL})
    jsonld_valid("jsonld-canonical-url", by_url, record, ["J1", "J6"],
                 "The context is referenced by its raw-main URL; nothing is fetched.")
    jsonld_valid("jsonld-keys-reordered", reordered(write(record)), record, ["J1"],
                 "Every object's keys, the root @context and nested @type included, are in "
                 "reverse order.")
    legacy = jsonld_record(assemblySoftware="synthetic-assembler")
    jsonld_valid("jsonld-legacy-software-string", write(legacy), legacy, ["J1", "J7"],
                 "A legacy assemblySoftware string stays a string, with no @type.")
    extra = jsonld_record(taxon={"name": "Homo sapiens",
                                 "uri": "https://identifiers.org/taxonomy:9606",
                                 "checksum": "nested property, not the file checksum"})
    jsonld_invalid("jsonld-nested-extra-key", jsonld_bytes(write(extra)), "J6",
                   "taxon.checksum has no JSON-LD term and stays in the document, but nested "
                   "objects are closed from v0.4, so the metadata fails fhr.json.",
                   metadata=extra)
    versioned = jsonld_record(schema="https://w3id.org/fair-bioheaders/fhr/v0.4.0")
    jsonld_valid("jsonld-schema-versioned-url", write(versioned), versioned, ["J1", "J6"],
                 "The record cites a versioned schema URL, which is kept unchanged.")
    documented = jsonld_record(documentation="https://example.org/synthetic/README")
    jsonld_valid("jsonld-documentation-url", write(documented), documented, ["J1", "J7"],
                 "documentation is an absolute URL, so it is written as subjectOf and read "
                 "back as documentation.")
    typed = jsonld_record(assemblyAuthor=[{"name": "Example Sequencing Centre",
                                           "nameType": "Organizational"}])
    jsonld_valid("jsonld-author-name-type", write(typed), typed, ["J1", "J7"],
                 "An explicit nameType (v0.4) types the author node Organization and is kept "
                 "as a literal for the round trip.")
    jsonld_valid("jsonld-export-terms", write(record, export=EXPORT_CONTEXT), record,
                 ["J1", "J7"],
                 "Export-context terms @id, keywords, url and conformsTo (Bioschemas Dataset "
                 "1.0-RELEASE) are not FHR fields and are set aside.")
    local = jsonld_record(documentation="file:///data/synthetic/README")
    jsonld_valid("jsonld-documentation-other-scheme", write(local), local, ["J1", "J7"],
                 "documentation is a file: URL, not an http, https or ftp URL, so the writer "
                 "keeps it as documentation text instead of a subjectOf link.")
    hostile = jsonld_record(genomeSynonym=list(SCRIPT_HOSTILE))
    text = jsonld_bytes(write(hostile)).decode("utf-8")
    escaped = make_jsonld.script_text(text)
    assert "<" not in escaped and ">" not in escaped and "&" not in escaped
    jsonld_valid("jsonld-script-escaped", None, hostile, ["J1", "J8"],
                 "Writer output escaped for a script element: every '<', '>', '&', U+2028 and "
                 "U+2029 in the values is written as a \\u escape, so values such as "
                 "'</script>' and '<!--<script>' cannot end or re-open the element. It reads "
                 "back with the real characters.", data=escaped.encode("utf-8"))
    linked = write(record)
    linked["relatedLink"] = record["relatedLink"] + [OTHER_SCHEME_LINK]
    links = jsonld_record(relatedLink=record["relatedLink"] + [OTHER_SCHEME_LINK])
    jsonld_valid("jsonld-link-scheme-warning", linked, links, ["J1", "R14"],
                 "A canonical document whose relatedLink holds a javascript: URI. It is valid, "
                 "but a reader should warn, and a writer refuses to write it as a link (R14).",
                 warnings=["R14"])

    text = jsonld_bytes(write(record)).decode("utf-8")
    duplicate = text.replace(f'  "genome": "{GENOME}",',
                             f'  "genome": "{GENOME}",\n  "genome": "Second genome value",', 1)
    assert duplicate != text
    jsonld_invalid("jsonld-duplicate-key", duplicate.encode("utf-8"), "J2",
                   "The root key genome appears twice.")
    missing = {key: value for key, value in record.items() if key != "checksum"}
    jsonld_invalid("jsonld-missing-checksum", jsonld_bytes(write(missing)), "J6",
                   "A canonical document whose metadata has no checksum, which fhr.json "
                   "requires.", metadata=missing)
    document = write(record)
    document["taxon"]["@type"] = {"@id": "http://schema.org/Taxon"}
    jsonld_invalid("jsonld-type-object", jsonld_bytes(document), "J1",
                   "A @type value is an object, not a string or an array of strings.")
    document = write(record)
    document["subjectOf"] = "https://example.org/synthetic/README"
    jsonld_invalid("jsonld-documentation-and-subjectof", jsonld_bytes(document), "J1",
                   "Both documentation and subjectOf give the documentation value.")
    build_jsonld_general(write, record)


def remapped_context(context, swaps):
    """A copy of the FHR context whose listed terms exchange their definitions."""
    body = copy.deepcopy(context)
    for left, right in swaps:
        body[left], body[right] = body[right], body[left]
    return body


def build_jsonld_general(write, record):
    """Rules J3 to J5: JSON-LD in other forms than the canonical one."""
    import make_jsonld

    expanded = expand_canonical(write(record))
    jsonld_valid("jsonld-expanded", expanded, record, ["J3", "J4", "J5", "J6"],
                 "The canonical document in JSON-LD expanded form: full IRIs, value objects, "
                 "@id for IRI fields, @list for commandLineOption and no context.")
    canonical = write(record)
    context = canonical.pop("@context")
    jsonld_valid("jsonld-graph-single-node", {"@context": context, "@graph": [canonical]},
                 record, ["J4"],
                 "The FHR context with the record as the only node of @graph.")
    jsonld_valid("jsonld-context-url-array",
                 {"@context": [make_jsonld.RAW_MAIN_CONTEXT_URL], **canonical}, record,
                 ["J3", "J4"],
                 "The FHR context URL as the only item of a context array: the FHR context "
                 "alone, read by expansion; nothing is fetched.")
    values = {"@context": context, **copy.deepcopy(canonical)}
    values["schema"] = {"@value": record["schema"]}
    values["relatedLink"] = [{"@value": link} for link in record["relatedLink"]]
    values["dateCreated"] = {"@value": record["dateCreated"], "@type": "xsd:date"}
    jsonld_valid("jsonld-iri-as-string", values, record, ["J3", "J5"],
                 "The FHR context with value objects: the IRI fields schema and relatedLink are "
                 "plain strings, and dateCreated is a value typed xsd:date.")

    # J3: any context but the FHR context alone is invalid, however it is given.
    swapped = {"@context": remapped_context(context, [("genome", "documentation")]),
               **copy.deepcopy(canonical)}
    swapped["documentation"] = "Synthetic FHR conformance vector; not a real assembly."
    jsonld_invalid("jsonld-context-remapped", jsonld_bytes(swapped), "J3",
                   "An embedded copy of the FHR context whose genome and documentation terms "
                   "exchange their IRIs, so JSON-LD expansion would read each key as the other "
                   "field.")
    vocab = vocab_compact(expanded)
    assert isinstance(vocab["dateCreated"], dict)
    jsonld_invalid("jsonld-context-schemaorg-vocab", jsonld_bytes(vocab), "J3",
                   "Compacted with a schema.org @vocab and an fhr prefix instead of the FHR "
                   "context: the keys (name, description, ...) are not the FHR keys their "
                   "values are read as.")
    extended = {"@context": [make_jsonld.RAW_MAIN_CONTEXT_URL,
                             {"title": "http://schema.org/name"}],
                **{("title" if k == "genome" else k): v for k, v in canonical.items()}}
    jsonld_invalid("jsonld-context-extended", jsonld_bytes(extended), "J3",
                   "The FHR context URL followed by a local context that adds the term title "
                   "for schema.org name, used in place of genome.")
    imported = {"@context": {"@version": 1.1, "@import": make_jsonld.RAW_MAIN_CONTEXT_URL,
                             "genome": {"@id": "sdo:description"},
                             "documentation": {"@id": "sdo:name"}},
                **{k: v for k, v in swapped.items() if k != "@context"}}
    jsonld_invalid("jsonld-context-import", jsonld_bytes(imported), "J3",
                   "A context that @imports the FHR context URL and overrides the genome and "
                   "documentation terms, which @import allows despite @protected.")
    nested = {"@context": context,
              "@graph": [dict({"@context": {"@vocab": SDO_IRI}},
                              **{("description" if k == "documentation" else k): v
                                 for k, v in swapped.items() if k != "@context"})]}
    jsonld_invalid("jsonld-context-nested", jsonld_bytes(nested), "J3",
                   "The FHR context at the top, and a second context with a schema.org @vocab "
                   "on the record inside @graph, where description stands for documentation.")
    nest = {"@context": context, **copy.deepcopy(canonical)}
    nest["@nest"] = {"documentation": nest.pop("documentation")}
    jsonld_invalid("jsonld-nest", jsonld_bytes(nest), "J3",
                   "The FHR context, with documentation moved into @nest, where a JSON reader "
                   "does not see it but JSON-LD expansion reads it as the record's "
                   "documentation.")
    remote = {"@context": "https://schema.org/", "@type": "Dataset", "name": GENOME}
    jsonld_invalid("jsonld-remote-context", jsonld_bytes(remote), "J3",
                   "The context is a remote URL that is not a bundled FHR context; nothing "
                   "may be fetched.")

    unknown = copy.deepcopy(expanded)
    unknown[0][SDO_IRI + "keywords"] = [{"@value": "synthetic"}]
    jsonld_invalid("jsonld-unknown-term", jsonld_bytes(unknown), "J4",
                   "http://schema.org/keywords has no FHR field (it is export metadata only).")
    second = dict(copy.deepcopy(canonical), genome="Second synthetic genome")
    jsonld_invalid("jsonld-two-nodes",
                   jsonld_bytes({"@context": context, "@graph": [canonical, second]}), "J4",
                   "@graph holds two records.")
    two = copy.deepcopy(expanded)
    two[0][SDO_IRI + "name"].append({"@value": "Second synthetic genome"})
    jsonld_invalid("jsonld-two-genome-values", jsonld_bytes(two), "J5",
                   "Expanded form with two values for genome (schema.org name), a "
                   "single-valued field.")
    flattened = copy.deepcopy(expanded)
    flattened[0][SDO_IRI + "about"] = [{"@id": record["taxon"]["uri"]}]
    jsonld_invalid("jsonld-flattened", jsonld_bytes(flattened), "J5",
                   "The taxon is given only by its @id, as in flattened form; its name is "
                   "not in the document.")
    dated = copy.deepcopy(expanded)
    dated[0][SDO_IRI + "dateCreated"] = [{"@value": record["dateCreated"] + "T00:00:00Z",
                                          "@type": XSD_IRI + "dateTime"}]
    jsonld_invalid("jsonld-datetime-datecreated", jsonld_bytes(dated), "J5",
                   "dateCreated is typed xsd:dateTime; only xsd:date or no type is allowed.")
    directed = copy.deepcopy(expanded)
    directed[0][SDO_IRI + "name"] = [{"@value": record["genome"], "@direction": "ltr"}]
    jsonld_invalid("jsonld-direction-value", jsonld_bytes(directed), "J5",
                   "genome (schema.org name) has a base direction (@direction), which an FHR "
                   "string cannot keep, like a language tag.")
    identified = copy.deepcopy(expanded)
    identified[0] = {"@id": EXPORT_CONTEXT["id"], **identified[0]}
    jsonld_invalid("jsonld-root-id", jsonld_bytes(identified), "J4",
                   "Expanded form with a root @id, which no FHR field holds.")


def path_for(entry):
    suffix = SUFFIX[entry["kind"]] + (".gz" if entry["compression"] else "")
    return f"{entry['status']}/{entry['name']}{suffix}"


def canonical_parent_replacements():
    """Regenerate isolated positive AND negative cases with canonical parents.

    The old payloads/expectations remain historical evidence. Rerunning the same
    builders with a canonical placeholder preserves each negative's intended
    mutation, rather than hiding it behind an unrelated parent-encoding failure.
    """
    global PARENT_CHECKSUM, _CANONICAL_PARENT_PASS
    original = {e['name']: copy.deepcopy(e) for e in VALID + INVALID}
    saved_constant = PARENT_CHECKSUM
    parents, seen = [], set()
    for record in (FHP_RECORD, FHGFF3_RECORD):
        for parent in record.get('derivedFrom', []):
            if id(parent) not in seen:
                parents.append((parent, parent['checksum']))
                seen.add(id(parent))
    try:
        PARENT_CHECKSUM = 'A' * 43 + '='
        for parent, _ in parents:
            parent['checksum'] = PARENT_CHECKSUM
        _CANONICAL_PARENT_PASS = True
        build()
    finally:
        _CANONICAL_PARENT_PASS = False
        PARENT_CHECKSUM = saved_constant
        for parent, value in parents:
            parent['checksum'] = value
    for entry in VALID + INVALID:
        old = original[entry['name']]
        if old['data'] == entry['data']:
            continue
        PRESERVED.append(old)
        entry['name'] += '-canonical-parent'
        RETIRED[old['name']] = {
            'expected': old['status'], 'rule': 'R4', 'file': path_for(old),
            'replacedBy': entry['name'],
            'reason': 'The historical payload contains a noncanonical synthetic parent '
                      'checksum (B in the final base64 payload position). R4 applies to '
                      'nested checksums too. Preserve its bytes and historical expectation; '
                      'the replacement is generated by the same builder with a canonical '
                      'parent so this unrelated failure cannot mask the case-specific rule.',
        }
        if entry['status'] == 'valid':
            entry['description'] += ' Canonical-parent replacement; historical payload preserved.'
        else:
            entry['reason'] += ' Canonical-parent replacement isolates this rejection from R4.'


def build_type_line_endings():
    """R1 controls for both newer carriers, independent of implementation output."""
    for kind, record, builder, expected in (
            ('fhp-fasta', FHP_RECORD, fhp_lines, FHP_EXPECTED),
            ('fhgff3', FHGFF3_RECORD, fhgff3_lines, FHGFF3_EXPECTED)):
        record = copy.deepcopy(record)
        for parent in record.get('derivedFrom', []):
            parent['checksum'] = 'A' * 43 + '='
        lines = builder(record)
        for suffix, endings in [('cr', b'\r'), ('mixed-endings', [b'\n', b'\r\n', b'\r'])]:
            data, value = assemble(lines, endings=endings)
            valid(kind + '-' + suffix, kind, data, value, ['R1', 'R3'],
                  'Exact CR or mixed LF/CRLF/CR bytes are hashed; canonical synthetic parent.')
            VALID[-1]['expected_metadata'] = expected
            bad, _ = assemble(lines, endings=endings,
                              hash_data=lambda b: b.replace(b'\r\n', b'\n').replace(b'\r', b'\n'))
            invalid(kind + '-' + suffix + '-normalized-checksum', kind, bad, 'R1',
                    'The stored checksum incorrectly hashes LF-normalized bytes, rather than '
                    'the exact CR/mixed bytes. The original bytes are unchanged by validation.')


PARENT_R4 = {"fhp-fasta-fhp2-noncanonical-parent",
             "fhgff3-fhgff3v2-noncanonical-genome-checksum"}


def self_check():
    names = set()
    for entry in VALID + INVALID:
        assert entry["name"] not in names, entry["name"]
        assert entry["name"] not in RETIRED, entry["name"]
        names.add(entry["name"])
    for name, retired in RETIRED.items():
        assert retired["replacedBy"] in names, name
    required = json.loads((ROOT / "fhr.json").read_text())["required"]
    for entry in VALID + INVALID:
        if entry["kind"] == "microdata":
            text = entry["data"].decode("utf-8")
            assert ITEM_TYPE in text or FHR_SCHEMA in text, entry["name"]
        if entry["kind"] in {"microdata", "jsonld"} and entry["status"] == "valid":
            assert set(required) <= entry["metadata"].keys(), entry["name"]
            assert entry["metadata"]["checksum"] == MICRODATA_CHECKSUM[0], entry["name"]
    jsonld_self_check()
    for entry in VALID:
        if entry["kind"] in {"microdata", "jsonld"}:
            continue
        data = decompress(entry["data"]) if entry["compression"] else entry["data"]
        stated, computed = reference_checksum(data, entry["kind"])
        assert stated == computed == entry["checksum"], entry["name"]
    for entry in INVALID:
        if entry["kind"] in {"microdata", "jsonld"}:
            continue
        data = decompress(entry["data"]) if entry["compression"] else entry["data"]
        try:
            stated, computed = reference_checksum(data, entry["kind"])
        except (ValueError, UnicodeDecodeError):
            continue
        if entry["name"] in PARENT_R4:
            # R4 on a derivedFrom checksum: the root checksum is canonical and correct.
            assert stated == computed, entry["name"]
        elif entry["rule"] in {"R1", "R3", "R4"}:
            assert stated != computed, entry["name"]


# Extension fields (docs/FORMAT.md R15, JSONLD.md J9, MICRODATA.md M5; specs/015).
# Every existing vector cites v0.4.0; these cite v0.5.0, the release that adds them.
EXTENSION_RELEASE = "v0.5.0"
FHR_EXTENSION_SCHEMA = f"{W3ID}fhr/{EXTENSION_RELEASE}"
FHP_EXTENSION_SCHEMA = f"{W3ID}fhp/{EXTENSION_RELEASE}"
FHGFF3_EXTENSION_SCHEMA = f"{W3ID}fhgff3/{EXTENSION_RELEASE}"
# Extension values of every JSON type; '@' and '>' are escaped (R11), and the
# '\x40id' key shows that a JSON-LD keyword inside a value is ordinary data.
EXTENSION_LINES = [
    "x-refget-assemblySource: Synthetic conformance source (placeholder)",
    'x-example-contact: "someone\\x40example.org; contigs \\x3E 1000 bp"',
    "x-example-count: 3",
    "x-example-ratio: 0.5",
    "x-example-flags:",
    "- true",
    "- null",
    "x-example-object:",
    '  "\\x40id": https://example.org/extension-only',
    "  list:",
    "  - a",
    "  - 2",
    "x-example-empty: ''",
]
EXTENSION_VALUES = {
    "x-refget-commonName": "human",
    "x-refget-assemblySource": "Synthetic conformance source (placeholder)",
    "x-example-contact": "someone@example.org; contigs > 1000 bp",
    "x-example-count": 3,
    "x-example-ratio": 0.5,
    "x-example-flags": [True, None],
    "x-example-object": {"@id": "https://example.org/extension-only", "list": ["a", 2]},
    "x-example-empty": "",
}


def extension_metadata(extra=(), version="'2.1'", schema=FHR_EXTENSION_SCHEMA, first=True,
                       taxon=()):
    """METADATA citing ``schema`` with ``version``; ``x-refget-commonName`` right after
    schemaVersion when ``first``, ``extra`` lines before the checksum line, ``taxon``
    lines inside the taxon object."""
    lines = []
    for item in selection_metadata(schema, version):
        if item is None:
            lines += list(extra)
        lines.append(item)
        if first and item == f"schemaVersion: {version}":
            lines.append("x-refget-commonName: human")
        if item == "  uri: https://identifiers.org/taxonomy:9606":
            lines += list(taxon)
    return lines


def extension_valid(name, kind, lines, rules, description, expected):
    data, value = assemble(header(kind, lines) + body(kind))
    valid(name, kind, data, value, rules, description)
    VALID[-1]["expected_metadata"] = expected


def extension_invalid(name, lines, rule, reason, kind="fasta"):
    data, _ = assemble(header(kind, lines) + body(kind))
    invalid(name, kind, data, rule, reason)


def build_extensions():
    import make_jsonld

    expected = dict(EXPECTED_METADATA, **EXTENSION_VALUES)
    for kind in ("fasta", "gfa"):
        extension_valid(f"{kind}-extension-fields", kind, extension_metadata(EXTENSION_LINES),
                        ["R15", "R11", "R12", "V3"],
                        "FHR 2.1 (v0.5.0) with extension fields of every JSON type, one before "
                        "the standard fields and the rest after them; their bytes are covered "
                        "by the checksum like any other header line.", expected)
    raw_main = f"{RAW_CANONICAL}main/fhr.json"
    extension_valid("fasta-extension-fields-raw-main", "fasta",
                    extension_metadata(schema=raw_main), ["R15", "V1"],
                    "The raw-main URL selects the current schema, FHR 2.1, which accepts an "
                    "extension field in a record that states schemaVersion '2.1'.",
                    dict(EXPECTED_METADATA, schema=raw_main, schemaVersion="2.1",
                         **{"x-refget-commonName": "human"}))
    extension_valid("fasta-extension-named-like-standard-field", "fasta",
                    extension_metadata(["x-genome: Another name (extension only)"]), ["R15"],
                    "x-genome is an extension field like any other; it does not replace "
                    "genome, which keeps its value.",
                    dict(EXPECTED_METADATA, **{"x-genome": "Another name (extension only)"}))
    fhp = fhp_record(schema=FHP_EXTENSION_SCHEMA, schemaVersion="1.1",
                     **{"x-example-curation": {"reviewed": True, "round": 2}})
    fhp_valid("fhp-fasta-extension-fields", fhp_lines(fhp), ["R15", "P1"],
              "FHP 1.1 (v0.5.0) with an extension field holding an object.",
              dict(FHP_EXPECTED, **{"x-example-curation": {"reviewed": True, "round": 2}}))
    fhgff3 = fhgff3_record(schema=FHGFF3_EXTENSION_SCHEMA, schemaVersion="1.1",
                           **{"x-example-pipeline": ["synthetic-step-1", "synthetic-step-2"]})
    fhgff3_valid("fhgff3-extension-fields", fhgff3_lines(fhgff3), ["R15", "G2"],
                 "FHGFF3 1.1 (v0.5.0) with an extension field holding a list.",
                 dict(FHGFF3_EXPECTED,
                      **{"x-example-pipeline": ["synthetic-step-1", "synthetic-step-2"]}))

    # Every other unknown key stays invalid, and so does an x- key where 2.1 does not apply.
    extension_invalid("fasta-unknown-key", extension_metadata(["genomeName: Synthetic"]),
                      "R15", "genomeName is not an FHR field and does not start with x-.")
    for suffix, key, reason in (
        ("uppercase-prefix", "X-refget-commonName", "The prefix is X-, not x-."),
        ("empty-name", "x-", "Nothing follows the x- prefix."),
        ("punctuation-first", "x-_note", "The name after x- starts with _, not a letter or "
                                         "digit."),
        ("space", "'x-common name'", "The key contains a space."),
        ("non-ascii", "x-commonN\u00e4me", "The key contains a non-ASCII letter."),
        ("trailing-line-feed", '"x-note\\n"', "The key ends with a line feed. Python's $ "
                                                "would match before it; no key may contain one."),
    ):
        extension_invalid(f"fasta-extension-key-{suffix}",
                          extension_metadata([f"{key}: value"], first=False), "R15", reason)
    extension_invalid("fasta-extension-nested", extension_metadata(
        taxon=["  x-example-note: placeholder"]), "R15",
        "An x- key inside taxon: nested objects stay closed.")
    lines = extension_metadata()
    lines.insert(lines.index("- name: Synthetic metadata author (placeholder)") + 1,
                 "  x-example-role: placeholder")
    extension_invalid("fasta-extension-nested-author", lines, "R15",
                      "An x- key inside a metadataAuthor item: nested objects stay closed.")
    extension_invalid("fasta-extension-older-version", extension_metadata(version="'2.0'"), "R15",
                      "The record cites v0.5.0 but states schemaVersion '2.0', which has no "
                      "extension fields.")
    extension_invalid("fasta-extension-older-release",
                      extension_metadata(version="'2.0'", schema=FHR_SCHEMA), "R15",
                      f"The record cites {RELEASE}, whose schema (FHR 2.0) has no extension "
                      "fields.")
    extension_invalid("fasta-extension-older-release-new-version",
                      extension_metadata(schema=FHR_SCHEMA), "R15",
                      f"The record cites {RELEASE}, whose schema accepts only schemaVersion "
                      "'2.0' and no extension fields.")
    extension_invalid("gfa-extension-older-version", extension_metadata(version="'2.0'"), "R15",
                      "A GFA header that cites v0.5.0 but states schemaVersion '2.0', which has "
                      "no extension fields.", kind="gfa")
    extension_invalid("fasta-extension-older-version-raw-main",
                      extension_metadata(version="'2.0'", schema=raw_main), "R15",
                      "Raw-main selects the current schema (2.1), but the record states "
                      "schemaVersion '2.0', which has no extension fields.")
    extension_invalid("fasta-extension-yaml-boolean-word",
                      extension_metadata(["x-example-flag: yes"]), "R12",
                      "An extension value written as plain yes, a boolean in YAML 1.1 and a "
                      "string in YAML 1.2.")
    extension_invalid("fasta-extension-nan", extension_metadata(["x-example-ratio: .nan"]),
                      "R13", "An extension value is NaN.")
    big = "1" + "0" * 399
    extension_valid("fasta-extension-huge-integer", "fasta",
                    extension_metadata([f"x-big: {big}"]), ["R13", "R12", "R15"],
                    "R13 as settled by decision 10 (Specification #296): an integer literal of "
                    "400 digits in an extension field is exact and never overflows, although it "
                    "is far beyond binary64 (about 1.8e308), so the record is valid.",
                    dict(EXPECTED_METADATA, **{"x-refget-commonName": "human", "x-big": int(big)}))
    large = list(METADATA[:-1]) + ["vitalStats:", f"  totalBasePairs: {big}", None]
    data, value = assemble(header("fasta", large) + body("fasta"))
    valid("fasta-vital-stats-huge-integer", "fasta", data, value, ["R13", "R12"],
          "R13 as settled by decision 10 (Specification #296): vitalStats.totalBasePairs, an "
          "integer field with no maximum, holds a 400-digit integer literal; it is exact, not "
          "an overflow, so the record is valid.")
    VALID[-1]["expected_metadata"] = dict(EXPECTED_METADATA, vitalStats={"totalBasePairs": int(big)})
    extension_invalid("fasta-extension-float-overflow",
                      extension_metadata(["x-example-ratio: 1.0e+400"]), "R13",
                      "R13 as settled by decision 10 (Specification #296): `1.0e+400`, with a sign, is a "
                      "floating-point literal (with a sign, so YAML 1.1 and 1.2 agree) and overflows binary64 to "
                      "infinity, unlike an integer literal of any length.")
    lines = with_metadata("fasta", insert=[(
        "documentation: Synthetic FHR conformance vector; not a real assembly.",
        ["vitalStats:", "  gcContent: 1.0e+400"])])
    data, _ = assemble(lines + body("fasta"))
    invalid("fasta-float-overflow-vital-stats", "fasta", data, "R13",
            "R13 as settled by decision 10 (Specification #296): vitalStats.gcContent is the "
            "floating-point literal 1.0e+400, which overflows binary64 to infinity.")
    extension_invalid("fasta-extension-duplicate-key",
                      extension_metadata(["x-refget-commonName: other"]), "R8",
                      "The extension key x-refget-commonName appears twice.")
    for kind, record, nested in (
        ("fhp-fasta", fhp_record(schema=FHP_EXTENSION_SCHEMA, schemaVersion="1.0",
                                 **{"x-example-note": "placeholder"}), None),
        ("fhgff3", fhgff3_record(schema=FHGFF3_EXTENSION_SCHEMA, schemaVersion="1.0",
                                 **{"x-example-note": "placeholder"}), None),
        ("fhp-fasta", fhp_record(**{"x-example-note": "placeholder"}), "release"),
        ("fhgff3", fhgff3_record(**{"x-example-note": "placeholder"}), "release"),
        ("fhp-fasta", fhp_record(schema=FHP_EXTENSION_SCHEMA, schemaVersion="1.1",
                                 derivedFrom=[dict(FHP_RECORD["derivedFrom"][0],
                                                   **{"x-example-note": "placeholder"})]),
         "derivedFrom"),
        ("fhgff3", fhgff3_record(schema=FHGFF3_EXTENSION_SCHEMA, schemaVersion="1.1",
                                 derivedFrom=[dict(GENOME_LINK,
                                                   **{"x-example-note": "placeholder"})]),
         "derivedFrom"),
    ):
        lines = fhp_lines(record) if kind == "fhp-fasta" else fhgff3_lines(record)
        data, _ = assemble(lines)
        name = f"{kind}-extension-" + {None: "older-version", "release": "older-release",
                                       "derivedFrom": "nested"}[nested]
        reason = {
            None: "The record cites v0.5.0 but states schemaVersion '1.0', which has no "
                  "extension fields.",
            "release": f"The record cites {RELEASE}, whose schema (1.0) has no extension "
                       "fields.",
            "derivedFrom": "An x- key inside a derivedFrom item: nested objects stay closed.",
        }[nested]
        invalid(name, kind, data, "R15", reason)

    # JSON-LD and microdata carry no extension fields (J9, M5).
    record = jsonld_record(schema=FHR_EXTENSION_SCHEMA, schemaVersion="2.1")
    extended = dict(record, **{"x-refget-commonName": "human",
                               "x-example-object": {"@context": {"@vocab": "https://example.org/"},
                                                    "@id": "https://example.org/extension-only"}})
    jsonld_valid("jsonld-extension-fields-left-out", make_jsonld.to_jsonld(extended), record,
                 ["J7", "J9"], "Writer output for an FHR 2.1 record with extension fields, one "
                 "holding JSON-LD keywords: the writer left them out, so the document holds "
                 "only standard fields.")
    document = dict(make_jsonld.to_jsonld(record), **{"x-refget-commonName": "human"})
    jsonld_invalid("jsonld-extension-field", jsonld_bytes(document), "J9",
                   "A canonical document with the root key x-refget-commonName, which a "
                   "JSON reader would keep and a JSON-LD processor would drop.")
    document = make_jsonld.to_jsonld(record)
    document = {"@context": [document.pop("@context")], **document,
                "x-refget-commonName": "human"}
    jsonld_invalid("jsonld-extension-field-general", jsonld_bytes(document), "J9",
                   "The FHR context as the only item of an array, so the document is read by "
                   "expansion, with the root key x-refget-commonName: the context has no term "
                   "for it (J4).")
    metadata = md_expect(schema=FHR_EXTENSION_SCHEMA, schemaVersion="2.1")
    md_valid("microdata-extension-fields-left-out", md_page(md_content(metadata)), metadata,
             ["M4", "M5"], "Writer output for an FHR 2.1 record with extension fields: the "
             "writer left them out, so the item holds only standard fields.")
    md_invalid("microdata-extension-field", md_page(md_content(metadata, after={
        "genome": md_property("x-refget-commonName", "human")})), "M5",
               "The FHR item has the property x-refget-commonName, although the selected "
               "schema (FHR 2.1) would accept it in JSON or YAML.")


def build_cross_library():
    """Cases on which independent FAIR-bioHeaders libraries disagreed."""
    # R17: a header of another type in each container. Each record is otherwise
    # valid under its own schema, so only the container rule fails.
    fhgff3 = yaml_lines(fhgff3_record()) + [None]
    fhp = yaml_lines(FHP_RECORD) + [None]
    for name, kind, lines, what in (
            ("fasta-fhgff3-header", "fasta", header("fasta", fhgff3) + body("fasta"),
             "An FHGFF3 header in a FASTA file"),
            ("gfa-fhgff3-header", "gfa", header("gfa", fhgff3) + body("gfa"),
             "An FHGFF3 header in a GFA file"),
            ("gfa-fhp-header", "gfa", header("gfa", fhp) + body("gfa"),
             "An FHP header in a GFA file"),
            ("fhgff3-fhp-header", "fhgff3", fhgff3_lines(FHP_RECORD),
             "An FHP header in a GFF3 file"),
            ("fhgff3-fhr-header", "fhgff3",
             [Line(GFF3_VERSION)] + header("fhgff3", METADATA)
             + [Line(text) for text in GFF3_FEATURES],
             "An FHR header in a GFF3 file")):
        data, _ = assemble(lines)
        invalid(name, kind, data, "R17", f"{what}: the record is valid under its own schema "
                "and its checksum matches, but that header type does not go in this file.")

    # R2: text shaped like a checksum line inside a multi-line quoted scalar or a
    # flow collection is not the checksum line. The root checksum key is quoted, so
    # the file has no checksum line; the hidden line's value is what a line scanner
    # would compute without that line. YAML 1.2 requires the continuation lines of
    # a root value to be indented past the root keys, so the hidden line and the
    # closing line are indented by one space: apart from the quoted root key the
    # header is strict YAML 1.2, and the file breaks R2 alone.
    for name, opening, closing, what in (
            ("fasta-checksum-in-double-quoted-scalar", 'x-note: "start', ' end"',
             "a double-quoted scalar"),
            ("fasta-checksum-in-single-quoted-scalar", "x-note: 'start", " end'",
             "a single-quoted scalar"),
            ("fasta-checksum-in-flow-mapping", "x-note: {a: 1,", " }", "a flow mapping")):
        metadata = extension_metadata(first=False)[:-1]
        metadata += [opening, None, closing, '"checksum": ' + "A" * 43 + "="]
        data, _ = assemble(header("fasta", metadata, key=" checksum: ") + body("fasta"))
        invalid(name, "fasta", data, "R2",
                f"The only line shaped like ;~checksum: (indented one space, as YAML requires "
                f"for a continuation line) is inside {what} (x-note), and its value matches "
                "the file without that line; the root checksum key is quoted, so the file has "
                "no checksum line. Apart from that, the header is strict YAML 1.2.")

    # Valid YAML forms that toolkit writers and real headers produce.
    flow = extension_metadata(["x-proj-info: {tool: hifiasm, version: \"0.19\"}"],
                              first=False)
    extension_valid("fasta-extension-flow-mapping", "fasta", flow, ["R12", "R15"],
                    "An extension value written as a YAML flow mapping with plain keys.",
                    dict(EXPECTED_METADATA,
                         **{"x-proj-info": {"tool": "hifiasm", "version": "0.19"}}))
    wrapped_text = ("Synthetic FHR conformance vector: assembled with a synthetic assembler, "
                    "scaffolded with synthetic Hi-C reads, polished twice and checked against "
                    "itself; not a real assembly, it says nothing biological.")
    documentation = METADATA[-2]
    for name, quote in (("fasta-wrapped-single-quoted-value", "'"),
                        ("fasta-wrapped-double-quoted-value", '"')):
        wrapped = [
            f"documentation: {quote}Synthetic FHR conformance vector: assembled with a "
            "synthetic assembler,",
            "  scaffolded with synthetic Hi-C reads, polished twice and checked against itself;",
            f"  not a real assembly, it says nothing biological.{quote}"]
        lines = [item for item in METADATA if item != documentation][:-1] + wrapped + [None]
        data, value = assemble(header("fasta", lines) + body("fasta"))
        valid(name, "fasta", data, value, ["R2", "R3", "R12"],
              f"A long {'single' if quote == chr(39) else 'double'}-quoted value wrapped over "
              "three lines, as the toolkit's YAML writer wraps it; it reads as one line.")
        VALID[-1]["expected_metadata"] = dict(EXPECTED_METADATA, documentation=wrapped_text)
    large = list(METADATA[:-1]) + ["vitalStats:", "  totalBasePairs: 3100000000",
                                   "  N50: 2147483648", None]
    data, value = assemble(header("fasta", large) + body("fasta"))
    valid("fasta-vital-stats-above-int32", "fasta", data, value, ["R12", "R13"],
          "vitalStats integers above 2^31 (a human-sized totalBasePairs); readers must not "
          "use 32-bit integers.")
    VALID[-1]["expected_metadata"] = dict(
        EXPECTED_METADATA, vitalStats={"totalBasePairs": 3100000000, "N50": 2147483648})

    # V4: a raw URL whose ref has several path segments is not main or a release tag.
    selection_invalid("fasta-schema-raw-refs-heads-main",
                      f"{RAW_CANONICAL}refs/heads/main/fhr.json", "'2.0'", "V4",
                      "The raw URL names the ref refs/heads/main, which is neither main nor a "
                      "release tag, so the schema version is unsupported.", result=UNSUPPORTED)


# The next majors (v1.0.0: FHR 3.0, FHP 2.0, FHGFF3 2.0; specs/016, #330). Every
# vector above keeps its bytes and outcome; these cite the prepared v1.0.0 release.
NEXT_RELEASE = "v1.0.0"
FHR_NEXT_SCHEMA = f"{W3ID}fhr/{NEXT_RELEASE}"
FHP_NEXT_SCHEMA = f"{W3ID}fhp/{NEXT_RELEASE}"
FHGFF3_NEXT_SCHEMA = f"{W3ID}fhgff3/{NEXT_RELEASE}"
CANONICAL_PARENT = "A" * 43 + "="  # Canonical placeholder for a parent's checksum (R4).
# A ROR identifier whose check digits are right (ISO/IEC 7064 MOD 97-10 over the
# Crockford base32 value of "0000000"); it names no organization. Identifier checks in
# the schemas are syntactic only: they check neither check digits nor that the id exists.
ROR_PLACEHOLDER = "https://ror.org/000000098"
OTHER_FHR_SCHEMA = "https://example.org/schemas/my-fhr-profile.json"
# The accepted taxon.uri forms for Homo sapiens (docs/SCHEMA-CHANGES-v1.0.md); ITIS
# TSN 180092 is Homo sapiens.
TAXON_FORMS = {
    "identifiers-org": "https://identifiers.org/taxonomy:9606",
    "obo-purl": "http://purl.obolibrary.org/obo/NCBITaxon_9606",
    "obo-purl-https": "https://purl.obolibrary.org/obo/NCBITaxon_9606",
    "ncbi-datasets": "https://www.ncbi.nlm.nih.gov/datasets/taxonomy/9606/",
    "ncbi-browser": "https://www.ncbi.nlm.nih.gov/Taxonomy/Browser/wwwtax.cgi?id=9606",
    "itis": "https://www.itis.gov/servlet/SingleRpt/SingleRpt?search_topic=TSN&search_value=180092",
}
ORCID_AUTHOR = {"name": "Josiah Carberry (ORCID example iD)", "nameType": "Personal",
          "uri": ORCID_EXAMPLE}
ROR_AUTHOR = {"name": "Synthetic organization (placeholder)", "nameType": "Organizational",
                "uri": ROR_PLACEHOLDER}
FHR_NEXT_RECORD = {
    "schema": FHR_NEXT_SCHEMA,
    "schemaVersion": "3.0",
    "genome": GENOME,
    "taxon": {"name": "Homo sapiens", "uri": TAXON_FORMS["identifiers-org"]},
    "version": VERSION,
    "metadataAuthor": [{"name": "Synthetic metadata author (placeholder)"}],
    "assemblyAuthor": [{"name": "Synthetic assembly author (placeholder)"}],
    "dateCreated": "2026-12-20",
    "masking": MASKING,
    "documentation": "Synthetic FHR 3.0 conformance vector; not a real assembly.",
}
FHP_NEXT_RECORD = {
    "schema": FHP_NEXT_SCHEMA,
    "schemaVersion": "2.0",
    "proteome": PROTEOME,
    "sourceType": "predicted",
    "taxon": {"name": "Homo sapiens", "uri": TAXON_FORMS["identifiers-org"]},
    "version": VERSION,
    "metadataAuthor": [{"name": "Synthetic metadata author (placeholder)"}],
    "dateCreated": "2026-12-20",
    "derivedFrom": [{"headerType": "FHR", "checksum": CANONICAL_PARENT,
                     "relationship": "translatedFrom"}],
    "documentation": "Synthetic FHP 2.0 conformance vector.",
}
FHGFF3_NEXT_RECORD = {
    "schema": FHGFF3_NEXT_SCHEMA,
    "schemaVersion": "2.0",
    "annotation": ANNOTATION,
    "taxon": {"name": "Homo sapiens", "uri": TAXON_FORMS["identifiers-org"]},
    "version": VERSION,
    "metadataAuthor": [{"name": "Synthetic metadata author (placeholder)"}],
    "dateCreated": "2026-12-20",
    "derivedFrom": [{"headerType": "FHR", "checksum": CANONICAL_PARENT,
                     "relationship": "annotates"}],
    "documentation": "Synthetic FHGFF3 2.0 conformance vector.",
}
NEXT_BASE = {"fasta": FHR_NEXT_RECORD, "gfa": FHR_NEXT_RECORD, "fhp-fasta": FHP_NEXT_RECORD,
             "fhgff3": FHGFF3_NEXT_RECORD}
NEXT_EXPECTED_KEYS = {"fasta": ("genome", "version", "masking"),
                      "gfa": ("genome", "version", "masking"),
                      "fhp-fasta": ("proteome", "version", "sourceType"),
                      "fhgff3": ("annotation", "version")}
ESCAPED_MARKERS = 'documentation: "contact someone\\x40example.org; contigs \\x3E 1000 bp"'


def next_record(base, drop=(), **changes):
    record = json.loads(json.dumps(base))
    record.update(json.loads(json.dumps(changes)))
    for key in drop:
        record.pop(key)
    return record


def flow_empty_lists(record):
    """yaml_lines(record), with a top-level empty list written as [] rather than null."""
    return [f"{line} []" if line.endswith(":") and record.get(line[:-1]) == [] else line
            for line in yaml_lines(record)]


def next_lines(kind, record, override=None, before=(), after=()):
    """Header lines for ``record`` in a ``kind`` file. ``override`` maps a top-level key
    to the YAML written for it (an escaped scalar, or several lines joined by "\n"),
    which replaces the key's line and its block (indented or "- " lines);
    ``before``/``after`` are other lines before the first and after the last header
    line."""
    lines = flow_empty_lists(record)
    for key, text in (override or {}).items():
        replaced, skipping = [], False
        for line in lines:
            if line.startswith(f"{key}:"):
                replaced.extend(text.split("\n"))
                skipping = True
            elif skipping and line.startswith(("- ", "  ")):
                continue
            else:
                replaced.append(line)
                skipping = False
        lines = replaced
    head = header(kind, lines + [None])
    if kind == "fhgff3":
        return ([Line(GFF3_VERSION)] + [Line(text) for text in before] + head
                + [Line(text) for text in after] + [Line(text) for text in GFF3_FEATURES])
    return [Line(text) for text in before] + head + [Line(text) for text in after] + body(kind)


def next_valid(name, kind, record, rules, description, expected=None, **options):
    data, value = assemble(next_lines(kind, record, **options))
    valid(name, kind, data, value, rules, description)
    VALID[-1]["expected_metadata"] = {key: record[key] for key in NEXT_EXPECTED_KEYS[kind]}
    VALID[-1]["expected_metadata"].update(expected or {})


def next_invalid(name, kind, record, rule, reason, **options):
    data, value = assemble(next_lines(kind, record, **options))
    metadata = dict(record, checksum=value) if kind in ("fhp-fasta", "fhgff3") else None
    invalid(name, kind, data, rule, reason, metadata=metadata)


def build_next_major():
    """FHR 3.0, FHP 2.0 and FHGFF3 2.0: a valid and an invalid case per new constraint."""
    import make_jsonld

    fhr, fhp, gff = FHR_NEXT_RECORD, FHP_NEXT_RECORD, FHGFF3_NEXT_RECORD
    raw_main = {"fhr": f"{RAW}main/fhr.json", "fhp": f"{RAW}main/fhp.json",
                "fhgff3": f"{RAW}main/fhgff3.json"}
    raw_markers = {"documentation": f"documentation: '{RECORD_MARKER_TEXT}'"}
    markers = {"documentation": RECORD_MARKER_TEXT}
    schema_rule = {"fasta": "V3", "gfa": "V3", "fhp-fasta": "P1", "fhgff3": "G2"}
    what = {"fasta": "FHR 3.0", "gfa": "FHR 3.0", "fhp-fasta": "FHP 2.0", "fhgff3": "FHGFF3 2.0"}

    def rejected(name, kind, changes, reason, rule=None, drop=(), **options):
        rule = rule or schema_rule[kind]
        record = next_record(NEXT_BASE[kind], drop=drop, **changes)
        next_invalid(name, kind, record, rule,
                     f"{reason} The v1.0.0 {what[kind].split()[0]} schema the record cites "
                     "rejects it.", **options)

    # Minimal records and the taxon forms.
    for kind, prefix in (("fasta", "fasta-fhr3"), ("gfa", "gfa-fhr3"),
                         ("fhp-fasta", "fhp-fasta-fhp2"), ("fhgff3", "fhgff3-fhgff3v2")):
        rules = {"fasta": ["V3"], "gfa": ["V3"], "fhp-fasta": ["P1", "V3"],
                 "fhgff3": ["G2", "V3"]}[kind]
        next_valid(f"{prefix}-minimal", kind, NEXT_BASE[kind], rules,
                   f"An {what[kind]} record citing v1.0.0: non-blank required values, a named "
                   "author, an identifiers.org taxon.uri and canonical checksums.")
    for form, uri in TAXON_FORMS.items():
        if form != "identifiers-org":
            next_valid(f"fasta-fhr3-taxon-{form}", "fasta",
                       next_record(fhr, taxon={"name": "Homo sapiens", "uri": uri}), ["V3"],
                       f"taxon.uri in the accepted {form} form.")
    next_valid("fasta-fhr3-taxon-uri-only", "fasta",
               next_record(fhr, taxon={"uri": TAXON_FORMS["obo-purl"]}), ["V3"],
               "taxon with a uri and no name: name stays optional.")
    next_valid("gfa-fhr3-taxon-itis", "gfa",
               next_record(fhr, taxon={"name": "Homo sapiens", "uri": TAXON_FORMS["itis"]}),
               ["V3"], "An FHR 3.0 GFA header with an ITIS taxon.uri.")
    next_valid("fhp-fasta-fhp2-taxon-itis", "fhp-fasta",
               next_record(fhp, taxon={"name": "Homo sapiens", "uri": TAXON_FORMS["itis"]}),
               ["P1"], "An FHP 2.0 taxon.uri in the ITIS form.")
    next_valid("fhp-fasta-fhp2-taxon-obo-purl-https", "fhp-fasta",
               next_record(fhp, taxon={"name": "Homo sapiens",
                                       "uri": TAXON_FORMS["obo-purl-https"]}),
               ["P1"], "An FHP 2.0 taxon.uri as the https OBO PURL.")
    species = b"##species https://identifiers.org/taxonomy:9606"
    next_valid("fhgff3-fhgff3v2-taxon-obo-purl", "fhgff3",
               next_record(gff, taxon={"name": "Homo sapiens", "uri": TAXON_FORMS["obo-purl"]}),
               ["G2"], "taxon.uri as the OBO PURL with a ##species directive for the same "
               "NCBI taxid.", after=[species])
    next_valid("fhgff3-fhgff3v2-taxon-itis", "fhgff3",
               next_record(gff, taxon={"name": "Homo sapiens", "uri": TAXON_FORMS["itis"]}),
               ["G2"], "An ITIS taxon.uri with an NCBI ##species directive: the two authorities "
               "are not directly comparable, so no mapping is inferred and the engine gives a "
               "mixed-authority warning; the file is valid. When both identify ITIS taxa their "
               "TSNs are compared; the NCBI comparison is unchanged.", after=[species])
    next_valid("fhgff3-fhgff3v2-taxon-ncbi-datasets", "fhgff3",
               next_record(gff, taxon={"name": "Homo sapiens",
                                       "uri": TAXON_FORMS["ncbi-datasets"]}),
               ["G2"], "taxon.uri as the NCBI Datasets taxonomy page, with its trailing slash.")
    # Author identifiers, matched to nameType; ORCID's documented example iD and a ROR
    # identifier with correct check digits.
    next_valid("fasta-fhr3-author-identifiers", "fasta", next_record(fhr, metadataAuthor=[
        ORCID_AUTHOR, ROR_AUTHOR,
        {"name": "Synthetic author without nameType (placeholder)", "uri": ROR_PLACEHOLDER}]),
               ["V3"], "A Personal author with an ORCID iD, an Organizational author with a ROR "
               "identifier, and an author without nameType, who may carry either.")
    next_valid("fhp-fasta-fhp2-author-identifiers", "fhp-fasta",
               next_record(fhp, metadataAuthor=[ORCID_AUTHOR, ROR_AUTHOR]), ["P1"],
               "FHP 2.0 authors with an ORCID iD (Personal) and a ROR identifier "
               "(Organizational).")
    # Links (R14): printable ASCII, an accepted scheme and a host.
    next_valid("fasta-fhr3-link-schemes", "fasta", next_record(fhr, relatedLink=[
        "https://example.org/synthetic", "HTTP://example.org/upper-case-scheme",
        "ftp://ftp.example.org/synthetic", "doi:10.0000/synthetic",
        "urn:example:synthetic", "info:example/synthetic",
        "https://xn--x-9ia.example/caf%C3%A9", "http://[2001:db8::1]:8080/"]), ["R14"],
               "Every accepted link scheme, scheme letters in any case, a punycode host with "
               "a percent-encoded path (the ASCII form of http://éx.example/café) and an IPv6 "
               "literal with a port.")
    next_valid("fasta-fhr3-link-fields", "fasta", next_record(
        fhr, accessionID={"name": "SYNTHETIC_ASSEMBLY.1", "url": "https://example.org/accession"},
        scholarlyArticle="10.1000/synthetic",
        assemblyProtocol="https://example.org/protocol",
        assemblySoftware=[{"name": "synthetic-assembler", "uri": "https://example.org/software",
                           "commandLineOption": ["-t", "2"]}]), ["R14"],
               "accessionID.url, assemblyProtocol and an assemblySoftware uri with accepted "
               "links.")
    next_valid("fhp-fasta-fhp2-database-source", "fhp-fasta", next_record(
        fhp, drop=["derivedFrom"], sourceType="database",
        source=[{"name": "Synthetic protein database (placeholder)",
                 "url": "https://example.org/synthetic-db"}],
        predictionSoftware=[{"name": "Synthetic predictor (placeholder)",
                             "uri": "https://example.org/predictor"}]), ["P1", "R14"],
               "A database source and a prediction software with non-blank names and https "
               "links.")
    # Non-blank values (FHT 1.0 class), list items and the legacy software string.
    next_valid("fasta-fhr3-non-blank-items", "fasta", next_record(
        fhr, genomeSynonym=["synthetic genome"], instrument=["synthetic sequencer"],
        identifier=["doi:10.0000/synthetic"], assemblySoftware="synthetic-assembler 1.0"),
               ["V3"], "Non-blank genomeSynonym, instrument and identifier items and a "
               "non-blank legacy assemblySoftware string.")
    next_valid("fasta-fhr3-zero-width-space", "fasta",
               next_record(fhr, genomeSynonym=["\u200b"]), ["V3"],
               "A genomeSynonym item that is one zero-width space (U+200B): not whitespace in "
               "Python or ECMA-262, so it is non-blank. Native implementations must use the "
               "same class, not their own trim (docs/SCHEMA-CHANGES-v1.0.md).",
               override={"genomeSynonym": 'genomeSynonym:\n- "\\u200B"'})
    # R11 and R15 in the new majors.
    next_valid("fasta-fhr3-escaped-record-markers", "fasta", fhr, ["R11"],
               "An FHR 3.0 value with '@' and '>' written as \\x40 and \\x3E; it reads back "
               "with the real characters.", expected=markers,
               override={"documentation": ESCAPED_MARKERS})
    next_valid("fhp-fasta-fhp2-escaped-record-markers", "fhp-fasta", fhp, ["P1", "R11"],
               "An FHP 2.0 value with '@' and '>' escaped; it reads back with the real "
               "characters.", expected=markers, override={"documentation": ESCAPED_MARKERS})
    next_valid("fasta-fhr3-comment-record-markers", "fasta", fhr, ["R11"],
               "An ordinary ';' comment line with '@' and '>' before the FHR 3.0 header: R11's "
               "error applies to FAIR-bioHeaders header lines only, so the file is valid (the "
               "comment stays a recommendation).",
               before=[b"; contact someone@example.org; contigs > 1000 bp"])
    next_valid("gfa-fhr3-raw-record-markers", "gfa", next_record(fhr, **markers), ["R11"],
               "A raw '@' and '>' in an FHR 3.0 GFA header: R11 applies to FASTA header lines "
               "only.", expected=markers)
    next_valid("fhgff3-fhgff3v2-raw-record-markers", "fhgff3", next_record(gff, **markers),
               ["R11"], "A raw '@' and '>' in an FHGFF3 2.0 header: R11 applies to FASTA header "
               "lines only.", expected=markers)
    next_valid("fasta-fhr3-extension-field", "fasta",
               next_record(fhr, **{"x-example-count": 3}), ["R15"],
               "An extension field in a record that states 3.0, the first minor of FHR 3.")
    for name, record, reason in (
            ("fasta-fhr3-raw-record-markers", fhr, "A raw '@' and '>'"),
            ("fasta-fhr3-raw-greater-than", next_record(fhr, documentation="contigs > 1000 bp"),
             "A raw '>' alone"),
            ("fasta-fhr3-raw-at-sign", next_record(fhr, documentation="contact someone@example.org"),
             "A raw '@' alone")):
        options = {"override": raw_markers} if record is fhr else {}
        next_invalid(name, "fasta", record, "R11",
                     f"{reason} on an FHR 3.0 FASTA header line: from FHR 3.0 R11 is an error "
                     "(the same value is valid with a warning in a record that states 2.x).",
                     **options)
    next_invalid("fhp-fasta-fhp2-raw-record-markers", "fhp-fasta", next_record(fhp, **markers),
                 "R11", "A raw '@' and '>' on an FHP 2.0 header line: from FHP 2.0 R11 is an "
                 "error.")
    next_invalid("fasta-schema-raw-main-version-3-0-raw-record-markers", "fasta",
                 next_record(fhr, schema=raw_main["fhr"], **markers), "R11",
                 "raw-main with '3.0' selects the current FHR schema, and the stated version is "
                 "3.0, so a raw '@' and '>' is an R11 error.")
    for name, schema, rules, reason in (
            ("fasta-schema-raw-main-version-2-1-raw-record-markers", raw_main["fhr"], ["V8", "R11"],
             "raw-main stating '2.1' is read as FHR 2.1 (V8), so a raw '@' and '>' is valid "
             "with a warning (R11)."),
            ("fasta-schema-other-value-version-2-1-raw-record-markers", OTHER_FHR_SCHEMA,
             ["V5", "V8", "R11"], "A V5 value stating '2.1' is read as FHR 2.1 (V8), so a raw "
             "'@' and '>' is valid with a warning (R11).")):
        next_valid(name, "fasta", next_record(fhr, schema=schema, schemaVersion="2.1",
                                              **markers), rules, reason,
                   expected=dict(markers, schema=schema, schemaVersion="2.1"))
    next_valid("fasta-schema-raw-main-version-3-0", "fasta",
               next_record(fhr, schema=raw_main["fhr"]), ["V1"],
               "raw-main with schemaVersion '3.0' selects the current FHR schema (3.0).",
               expected={"schema": raw_main["fhr"], "schemaVersion": "3.0"})

    # Rejected by the schema of the new major (#330 items 3-8), per type.
    blank = "The value is blank: the FHT 1.0 non-blank class rejects it."
    for kind, prefix, subject in (("fasta", "fasta-fhr3", "genome"),
                                  ("gfa", "gfa-fhr3", "genome"),
                                  ("fhp-fasta", "fhp-fasta-fhp2", "proteome"),
                                  ("fhgff3", "fhgff3-fhgff3v2", "annotation")):
        rejected(f"{prefix}-blank-{subject}", kind, {subject: "   "},
                 f"{subject} is only spaces. {blank}")
        rejected(f"{prefix}-empty-metadata-author", kind, {"metadataAuthor": []},
                 "metadataAuthor is an empty list.")
        if kind == "gfa":
            continue
        rejected(f"{prefix}-author-without-name", kind,
                 {"metadataAuthor": [{"nameType": "Personal", "uri": ORCID_EXAMPLE}]},
                 "A metadata author without a name.")
        rejected(f"{prefix}-blank-author-name", kind, {"metadataAuthor": [{"name": " "}]},
                 "A metadata author whose name is a space.")
        rejected(f"{prefix}-taxon-without-uri", kind, {"taxon": {"name": "Homo sapiens"}},
                 "taxon has no uri; the new majors require one.")
        rejected(f"{prefix}-taxon-uri-leading-zero", kind,
                 {"taxon": {"name": "Homo sapiens",
                            "uri": "https://identifiers.org/taxonomy:09606"}},
                 "A taxon number with a leading zero.")
        rejected(f"{prefix}-orcid-organizational", kind,
                 {"metadataAuthor": [dict(ROR_AUTHOR, uri=ORCID_EXAMPLE)]},
                 "An Organizational author with an ORCID iD.")
        rejected(f"{prefix}-ror-personal", kind,
                 {"metadataAuthor": [dict(ORCID_AUTHOR, uri=ROR_PLACEHOLDER)]},
                 "A Personal author with a ROR identifier.")
        rejected(f"{prefix}-blank-version", kind, {"version": "\u3000"},
                 "version is one ideographic space (U+3000), whitespace in Python and ECMA-262.")
    rejected("gfa-fhr3-link-javascript", "gfa", {"relatedLink": [OTHER_SCHEME_LINK]},
             "A javascript: relatedLink in an FHR 3.0 GFA header.", rule="R14")
    rejected("fasta-fhr3-empty-assembly-author", "fasta", {"assemblyAuthor": []},
             "assemblyAuthor is an empty list.")
    for name, value, escaped in (("bom", "\ufeff", "\\uFEFF"), ("nbsp", "\u00a0", "\\u00A0"),
                                 ("nel", "\u0085", "\\x85")):
        rejected(f"fasta-fhr3-blank-version-{name}", "fasta", {"version": value},
                 f"version is the single character {escaped} (written escaped), which the "
                 "non-blank class counts as blank.",
                 override={"version": f'version: "{escaped}"'})
    for name, changes, reason in (
            ("taxon-blank-name", {"taxon": {"name": " ", "uri": TAXON_FORMS["identifiers-org"]}},
             "taxon.name is present but blank."),
            ("taxon-uri-other-form",
             {"taxon": {"name": "Homo sapiens", "uri": "https://www.ncbi.nlm.nih.gov/taxonomy/9606"}},
             "An NCBI Taxonomy URL that is not one of the accepted forms."),
            ("taxon-uri-zero", {"taxon": {"name": "Homo sapiens",
                                          "uri": "https://identifiers.org/taxonomy:0"}},
             "Taxon number 0: taxids and TSNs start at 1."),
            ("taxon-uri-upper-case-scheme",
             {"taxon": {"name": "Homo sapiens", "uri": "HTTPS://identifiers.org/taxonomy:9606"}},
             "The taxon URL forms are exact, scheme letters included."),
            ("taxon-uri-itis-leading-zero",
             {"taxon": {"name": "Homo sapiens", "uri": TAXON_FORMS["itis"].replace("=180092", "=0180092")}},
             "An ITIS TSN with a leading zero."),
            ("taxon-uri-datasets-without-slash",
             {"taxon": {"name": "Homo sapiens", "uri": TAXON_FORMS["ncbi-datasets"][:-1]}},
             "The NCBI Datasets form is accepted with its trailing slash only."),
            ("taxon-uri-trailing-newline",
             {"taxon": {"name": "Homo sapiens", "uri": TAXON_FORMS["identifiers-org"] + "\n"}},
             "taxon.uri ends with a line feed: ECMA-262's $ does not match before it (#264), "
             "and the not-line-feed guard beside the pattern rejects it where $ does (Python "
             "re, PCRE, Java; #331)."),
            ("author-uri-other", {"metadataAuthor": [
                {"name": "Synthetic metadata author (placeholder)",
                 "uri": "https://example.org/people/synthetic"}]},
             "An author uri that is neither an ORCID iD nor a ROR identifier."),
            ("author-uri-trailing-newline", {"metadataAuthor": [dict(ORCID_AUTHOR, uri=ORCID_EXAMPLE + "\n")]},
             "An author uri that ends with a line feed: ECMA-262's $ rejects it (#264), and "
             "the not-line-feed guard beside the uri and ORCID patterns rejects it in every "
             "engine (#331)."),
            ("author-without-name-assembly", {"assemblyAuthor": [{"nameType": "Personal"}]},
             "An assembly author without a name."),
            ("blank-genome-synonym", {"genomeSynonym": [" "]}, "A genomeSynonym item that is a space."),
            ("blank-instrument", {"instrument": ["\t"]}, "An instrument item that is a tab."),
            ("blank-identifier", {"identifier": ["doi: "]},
             "An identifier item whose part after the prefix is a space."),
            ("blank-legacy-software", {"assemblySoftware": " "},
             "A legacy assemblySoftware string that is a space."),
            ("blank-software-name", {"assemblySoftware": [{"name": " "}]},
             "An assembly software whose name is a space."),
            ("blank-command-line-option",
             {"assemblySoftware": [{"name": "synthetic-assembler", "commandLineOption": [" "]}]},
             "A commandLineOption item that is a space."),
            ("version-2-1", {"schemaVersion": "2.1"},
             "The v1.0.0 FHR schema accepts only schemaVersion '3.0'; V8 never applies to a "
             "versioned URL.")):
        rejected(f"fasta-fhr3-{name}", "fasta", changes, reason)
    rejected("fasta-fhr3-schema-other-value", "fasta", {"schema": OTHER_FHR_SCHEMA},
             "Any other schema value is FHR (V5); FHR 3.0 constrains schema to a "
             "FAIR-bioHeaders FHR URL, so a record that states 3.0 with it is invalid.", rule="V5")
    rejected("fasta-fhr3-schema-trailing-newline", "fasta", {"schema": FHR_NEXT_SCHEMA + "\n"},
             "schema ends with a line feed: it is not a release URL, so it is read as any other "
             "value (V5), which FHR 3.0's schema pattern rejects under ECMA-262 (#264) and its "
             "not-line-feed guard in every engine (#331).", rule="V5")
    links = (
        ("link-javascript", {"relatedLink": [OTHER_SCHEME_LINK]}, "A javascript: relatedLink "
         "(valid with a warning in fasta-link-scheme-warning, which states 2.0)."),
        ("link-empty-authority", {"relatedLink": ["https:///synthetic"]},
         "An https link whose authority is empty."),
        ("link-query-without-host", {"relatedLink": ["http://?q"]},
         "An http link that has a query but no host."),
        ("link-port-without-host", {"relatedLink": ["http://:80/"]},
         "An http link that has a port but no host."),
        ("link-non-ascii", {"relatedLink": ["http://éx.example/"]},
         "A link with a non-ASCII character; percent-encode or punycode it "
         "(fasta-fhr3-link-schemes holds the ASCII form)."),
        ("link-space", {"relatedLink": ["https://example.org/a b"]}, "A link with a space."),
        ("link-trailing-newline", {"relatedLink": ["https://example.org/synthetic\n"]},
         "A link that ends with a line feed: ECMA-262's $ rejects it (#264), and the "
         "not-line-feed guard beside the link pattern rejects it in every engine (#331)."),
        ("accession-url-javascript", {"accessionID": {"name": "SYNTHETIC_ASSEMBLY.1",
                                                      "url": OTHER_SCHEME_LINK}},
         "A javascript: accessionID.url."),
        ("software-uri-javascript", {"assemblySoftware": [{"name": "synthetic-assembler",
                                                           "uri": OTHER_SCHEME_LINK}]},
         "A javascript: assemblySoftware uri."),
        ("protocol-javascript", {"assemblyProtocol": OTHER_SCHEME_LINK},
         "A javascript: assemblyProtocol."))
    for name, changes, reason in links:
        rejected(f"fasta-fhr3-{name}", "fasta", changes, reason, rule="R14")
    for name, text, reason in (
            ("link-bidi", "https://example.org/\\u202Egnp.exe", "A link with a right-to-left "
             "override (U+202E, written escaped)."),
            ("link-zero-width", "https://example.org/a\\u200Bb", "A link with a zero-width space "
             "(U+200B, written escaped)."),
            ("link-trailing-carriage-return", "https://example.org/synthetic\\r", "A link that "
             "ends with a carriage return (written escaped); Java's $ matches before it."),
            ("link-trailing-line-separator", "https://example.org/synthetic\\u2028", "A link "
             "that ends with U+2028 (written escaped); Java's $ matches before it.")):
        rejected(f"fasta-fhr3-{name}", "fasta",
                 {"relatedLink": [text.encode().decode("unicode_escape")]}, reason, rule="R14",
                 override={"relatedLink": f'relatedLink:\n- "{text}"'})
    # Values whose outcome the engines' "." and "\\S" would make differ (#331 N1, N7).
    rejected("fasta-fhr3-identifier-carriage-return", "fasta", {"identifier": ["doi:a\rb"]},
             "An identifier item with a carriage return (written escaped): no line "
             "terminator is allowed, whatever an engine's \".\" matches.",
             override={"identifier": 'identifier:\n- "doi:a\\rb"'})
    rejected("fasta-fhr3-scholarly-article-bom", "fasta",
             {"scholarlyArticle": "10.1000/synthetic\ufeff"},
             "A DOI that ends with U+FEFF (written escaped): blank in the non-blank class, "
             "though Python's \\S matches it.",
             override={"scholarlyArticle": 'scholarlyArticle: "10.1000/synthetic\\uFEFF"'})
    rejected("fhgff3-fhgff3v2-feature-type-nel", "fhgff3",
             {"featureCounts": [{"featureType": "gene\x85", "count": 1}]},
             "A featureType that ends with U+0085 (written escaped): blank in the non-blank "
             "class, though ECMA-262's \\S matches it.",
             override={"featureCounts": 'featureCounts:\n- featureType: "gene\\x85"\n  count: 1'})
    # The not-line-feed guard beside every "$"-anchored pattern of the new majors (#331):
    # Python re, PCRE and Java let "$" match before a final line feed, so without the guard
    # these values pass there. Each is invalid whatever an engine's "$" or format does.
    guard = ("The not-line-feed guard beside the pattern rejects it whatever an engine's $ "
             "matches (Python re, PCRE and Java also match before a final line feed; #331).")
    busco = {"completeSingle": 1, "completeDuplicated": 0, "fragmented": 0, "missing": 1,
             "total": 2}
    for name, kind, changes, reason in (
            ("fasta-fhr3-masking-trailing-newline", "fasta", {"masking": MASKING + "\n"},
             "masking ends with a line feed."),
            ("fasta-fhr3-identifier-trailing-newline", "fasta",
             {"identifier": ["doi:10.0000/synthetic\n"]},
             "An identifier item that ends with a line feed."),
            ("fasta-fhr3-orcid-trailing-newline", "fasta",
             {"assemblyAuthor": [dict(ORCID_AUTHOR, uri=ORCID_EXAMPLE + "\n")]},
             "A Personal assembly author whose ORCID iD ends with a line feed: the author uri "
             "pattern and the ORCID pattern of its nameType both carry the guard."),
            ("fasta-fhr3-ror-trailing-newline", "fasta",
             {"metadataAuthor": [dict(ROR_AUTHOR, uri=ROR_PLACEHOLDER + "\n")]},
             "An Organizational author whose ROR identifier ends with a line feed."),
            ("fhp-fasta-fhp2-author-uri-trailing-newline", "fhp-fasta",
             {"metadataAuthor": [dict(ORCID_AUTHOR, uri=ORCID_EXAMPLE + "\n")]},
             "An FHP 2.0 Personal author whose ORCID iD ends with a line feed."),
            ("fhp-fasta-fhp2-lineage-dataset-trailing-newline", "fhp-fasta",
             {"completeness": dict(lineageDataset="primates_odb10\n", **busco)},
             "An FHP 2.0 BUSCO lineageDataset that ends with a line feed (compare "
             "fhp-fasta-pattern-trailing-newline, FHP 1.0)."),
            ("fhgff3-fhgff3v2-feature-type-trailing-newline", "fhgff3",
             {"featureCounts": [{"featureType": "gene\n", "count": 1}]},
             "An FHGFF3 2.0 featureType that ends with a line feed."),
            ("fhgff3-fhgff3v2-taxon-uri-trailing-newline", "fhgff3",
             {"taxon": {"name": "Homo sapiens", "uri": TAXON_FORMS["identifiers-org"] + "\n"}},
             "An FHGFF3 2.0 taxon.uri that ends with a line feed.")):
        rejected(name, kind, changes, f"{reason} {guard}")
    next_valid("fhgff3-fhgff3v2-feature-counts", "fhgff3",
               next_record(gff, featureCounts=[{"featureType": "gene", "count": 1},
                                               {"featureType": "SO:0000704", "count": 1}]),
               ["G2"], "featureCounts with an SO term name and an SO accession.")
    # R11 counts every '>' or '@' on a header line, YAML syntax and comments included.
    next_invalid("fasta-fhr3-folded-scalar-indicator", "fasta", fhr, "R11",
                 "documentation written as a YAML folded block scalar ('>-'): the indicator "
                 "is a raw '>' on an FHR 3.0 header line. Use '|' or a quoted scalar.",
                 override={"documentation": "documentation: >-\n  Synthetic FHR 3.0 "
                           "conformance vector; not a real assembly."})
    next_invalid("fasta-fhr3-comment-at-sign", "fasta", fhr, "R11",
                 "A YAML comment with '@' on an FHR 3.0 header line: R11 counts the raw line, "
                 "comments included.",
                 override={"version": f"version: '{VERSION}'  # ask someone@example.org"})
    next_invalid("fhp-fasta-fhp2-comment-at-sign", "fhp-fasta", fhp, "R11",
                 "A YAML comment with '@' on an FHP 2.0 header line.",
                 override={"version": f"version: '{VERSION}'  # ask someone@example.org"})
    # FHP 2.0 and FHGFF3 2.0 specific objects.
    parent_b = "B" * 43 + "="
    for kind, prefix, base, software in (("fhp-fasta", "fhp-fasta-fhp2", fhp, "predictionSoftware"),
                                         ("fhgff3", "fhgff3-fhgff3v2", gff, "annotationSoftware")):
        rel = base["derivedFrom"][0]["relationship"]
        parent = "parent" if kind == "fhp-fasta" else "genome-checksum"
        rejected(f"{prefix}-noncanonical-{parent}", kind, {"derivedFrom": [
            {"headerType": "FHR", "checksum": parent_b, "relationship": rel}]},
                 "A derivedFrom checksum that sets an unused base64 bit: a noncanonical "
                 "encoding, diagnosed as R4.non-canonical-checksum (also a schema pattern).",
                 rule="R4")
        rejected(f"{prefix}-blank-software-name", kind, {software: [{"name": " "}]},
                 "A software whose name is a space.")
        rejected(f"{prefix}-blank-source-name", kind,
                 {"source": [{"name": " "}]}, "A source whose name is a space.")
        rejected(f"{prefix}-taxon-uri-other-form", kind,
                 {"taxon": {"name": "Homo sapiens", "uri": "https://www.uniprot.org/taxonomy/9606"}},
                 "A taxonomy URL outside the accepted forms (a UniProt mirror).")
        rejected(f"{prefix}-version-1-2", kind, {"schemaVersion": "1.2"},
                 "The v1.0.0 schema accepts only schemaVersion '2.0'.")
        rejected(f"{prefix}-software-uri-javascript", kind,
                 {software: [{"name": "synthetic-tool", "uri": OTHER_SCHEME_LINK}]},
                 "A javascript: software uri.", rule="R14")
        rejected(f"{prefix}-source-url-javascript", kind,
                 {"source": [{"name": "Synthetic source (placeholder)", "url": OTHER_SCHEME_LINK}]},
                 "A javascript: source url.", rule="R14")
    rejected("fhgff3-fhgff3v2-blank-identifier", "fhgff3", {"identifier": ["ex:\u3000"]},
             "An identifier item whose part after the prefix is an ideographic space.")
    rejected("fhp-fasta-fhp2-blank-command-line-option", "fhp-fasta",
             {"predictionSoftware": [{"name": "synthetic-predictor", "commandLineOption": [""]}]},
             "An empty commandLineOption item.")
    rejected("fhp-fasta-fhp2-link-javascript", "fhp-fasta",
             {"predictionProtocol": OTHER_SCHEME_LINK}, "A javascript: predictionProtocol.",
             rule="R14")
    rejected("fhgff3-fhgff3v2-link-javascript", "fhgff3",
             {"annotationProtocol": OTHER_SCHEME_LINK}, "A javascript: annotationProtocol.",
             rule="R14")
    # The root checksum of an FHP 2.0 carrier: the right digest, noncanonically encoded.
    data, value = assemble(next_lines("fhp-fasta", fhp))
    group = "AEIMQUYcgkosw048"
    assert value[-2] in group and chr(ord(value[-2]) + 1) not in group
    sibling = value[:-2] + chr(ord(value[-2]) + 1) + "="
    invalid("fhp-fasta-fhp2-noncanonical-checksum", "fhp-fasta",
            data.replace(value.encode(), sibling.encode()), "R4",
            "The FHP 2.0 root checksum decodes to the right digest but sets an unused bit; "
            "invalid by R4 in every version and by the schema pattern from FHP 2.0.")

    # V8: raw-main and V5 values that state an earlier major.
    selection_valid("fasta-schema-raw-main-version-2-1", raw_main["fhr"], "'2.1'", ["V8"],
                    "raw-main with schemaVersion '2.1' is checked against v0.8.0, the "
                    "highest-numbered release of FHR 2 (deprecated, not invalid; readers warn).",
                    "2.1")
    selection_valid("fasta-schema-other-value-version-2-1", OTHER_FHR_SCHEMA, "'2.1'",
                    ["V5", "V8"], "Any other schema value stating '2.1' is checked against "
                    "v0.8.0 (V8).", "2.1")
    for suffix, value, reason in (
            ("2-5", "'2.5'", "No release carries FHR 2.5"),
            ("string-1-0", "'1.0'", "FHR 1 is the number 1, so no release carries the string "
             "'1.0'"),
            ("2-01", "'2.01'", "'2.01' is not a MAJOR.MINOR string (no leading zeros)")):
        name = f"fasta-schema-raw-main-version-{suffix}"
        selection_invalid(name, raw_main["fhr"], value, "V8",
                          f"{reason}, so V8 does not apply: raw-main selects the current schema "
                          "(3.0), which rejects it.")
    data, _ = assemble(header("fasta", selection_metadata(raw_main["fhr"], "'2.1'")[:-1] + [
        "vitalStats:", "  N50: not recorded", None]) + body("fasta"))
    invalid("fasta-schema-raw-main-version-2-1-invalid", "fasta", data, "V8",
            "raw-main with '2.1' whose vitalStats.N50 is not an integer: the v0.8.0 schema "
            "it is checked against rejects it.")
    old_parent = {"headerType": "FHR", "checksum": CANONICAL_PARENT,
                  "relationship": "translatedFrom"}
    old_link = dict(old_parent, relationship="annotates")
    for version in ("1.0", "1.1", "1.2"):
        suffix = version.replace(".", "-")
        fhp_valid(f"fhp-fasta-schema-raw-main-version-{suffix}",
                  fhp_lines(fhp_record(schema=raw_main["fhp"], schemaVersion=version,
                                       derivedFrom=[old_parent])), ["V8"],
                  f"FHP raw-main with schemaVersion '{version}' is checked against v0.8.0, the "
                  "highest-numbered release of FHP 1.")
        fhgff3_valid(f"fhgff3-schema-raw-main-version-{suffix}",
                     fhgff3_lines(fhgff3_record(schema=raw_main["fhgff3"], schemaVersion=version,
                                                derivedFrom=[old_link])), ["V8"],
                     f"FHGFF3 raw-main with schemaVersion '{version}' is checked against v0.8.0, "
                     "the highest-numbered release of FHGFF3 1.")
    data, _ = assemble(fhp_lines(fhp_record(schema=raw_main["fhp"], schemaVersion="1.5",
                                            derivedFrom=[old_parent])))
    invalid("fhp-fasta-schema-raw-main-version-1-5", "fhp-fasta", data, "V8",
            "No release carries FHP 1.5: raw-main selects the current FHP schema (2.0), "
            "which rejects it.")

    # JSON-LD and microdata (FHR 3.0): ROR typing and taxon IRIs.
    record = dict(next_record(fhr, taxon={"name": "Homo sapiens", "uri": TAXON_FORMS["obo-purl"]},
                              metadataAuthor=[ROR_AUTHOR], assemblyAuthor=[ORCID_AUTHOR]),
                  checksum=MICRODATA_CHECKSUM[0])
    jsonld_valid("jsonld-fhr3-canonical", make_jsonld.to_jsonld(record), record, ["J1", "V3"],
                 "An FHR 3.0 record in canonical JSON-LD: the ROR author is an Organization, "
                 "the ORCID author a Person, and taxon.uri the node IRI of the taxon.")
    md_valid("microdata-fhr3", md_page(md_content(record)), record, ["M4", "V3"],
             "An FHR 3.0 record in microdata with ORCID and ROR authors and an OBO taxon IRI.")
    bad = dict(record, metadataAuthor=[dict(ORCID_AUTHOR, uri=ROR_PLACEHOLDER)])
    jsonld_invalid("jsonld-fhr3-ror-personal", jsonld_bytes(make_jsonld.to_jsonld(bad)), "J6",
                   "A Personal author with a ROR identifier: the metadata fails FHR 3.0.",
                   metadata=bad)
    bad = dict(record, metadataAuthor=[])
    md_invalid("microdata-fhr3-empty-author", md_page(md_content(bad)), "M4",
               "metadataAuthor is an empty list: the metadata fails FHR 3.0.", metadata=bad)


def jsonld_self_check():
    """Valid JSON-LD vectors read back (rule J1) to their expected metadata."""
    import make_jsonld

    for entry in VALID:
        if entry["kind"] == "jsonld":
            document = json.loads(entry["data"])
            if not any(rule in entry["rules"] for rule in ("J3", "J4", "J5")):
                assert make_jsonld.canonical_record(document) == entry["metadata"], entry["name"]
            else:
                assert not make_jsonld.is_canonical(document), entry["name"]
            assert make_jsonld.context_problem(document) is None, entry["name"]
    for entry in INVALID:
        if entry["kind"] == "jsonld" and entry["rule"] == "J3":
            problem = make_jsonld.context_problem(json.loads(entry["data"]))
            remote = json.loads(entry["data"])["@context"] == "https://schema.org/"
            assert problem is not None or remote, entry["name"]
        elif entry["kind"] == "jsonld" and entry["rule"] != "J2":
            assert make_jsonld.context_problem(json.loads(entry["data"])) is None, entry["name"]


def manifest():
    covered = {}
    vectors = []
    for entry in VALID + INVALID:
        item = {
            "id": entry["name"],
            "file": path_for(entry),
            "format": entry["kind"],
            "compressed": bool(entry["compression"]),
        }
        if entry["compression"]:
            item["compression"] = entry["compression"]
        if entry["status"] == "valid":
            item.update(expected="valid", rules=entry["rules"], description=entry["description"])
            if entry.get("warnings"):
                item.update(warnings=entry["warnings"])
            if entry["kind"] in {"microdata", "jsonld"}:
                item.update(metadata=entry["metadata"])
            else:
                item.update(checksum=entry["checksum"],
                            metadata=entry.get("expected_metadata", EXPECTED_METADATA))
            for rule in entry["rules"]:
                covered.setdefault(rule, set()).add("valid")
        else:
            item.update(expected="invalid", rule=entry["rule"], reason=entry["reason"])
            if entry.get("metadata") is not None:
                item.update(metadata=entry["metadata"])
            if entry.get("result"):
                item.update(result=entry["result"])
            covered.setdefault(entry["rule"], set()).add("invalid")
        vectors.append(item)
    for rule in RULES:
        if rule not in NOT_APPLICABLE:
            assert covered.get(rule) == {"valid", "invalid"}, rule
    return {
        "manifestVersion": MANIFEST_VERSION,
        "specification": "docs/FORMAT.md",
        "microdataSpecification": "docs/MICRODATA.md",
        "jsonldSpecification": "docs/JSONLD.md",
        "fhpSpecification": "docs/FHP.md",
        "fhgff3Specification": "docs/FHGFF3.md",
        "schemaVersionsSpecification": "docs/SCHEMA-VERSIONS.md",
        "checksumDefinition": "base64(SHA-512/256) over the (decompressed) file bytes except the "
                    "root-level checksum line and its terminator (FASTA, GFA, FHP FASTA and FHGFF3 only; in "
                    "microdata and JSON-LD the checksum is an ordinary metadata value)",
        "rules": {
            rule: {"summary": text, **({"notApplicable": NOT_APPLICABLE[rule]}
                                       if rule in NOT_APPLICABLE else {})}
            for rule, text in RULES.items()
        },
        "vectors": vectors,
        "retired": [{"id": name, **retired} for name, retired in RETIRED.items()],
    }


def write(output):
    build()
    self_check()
    for status in ("valid", "invalid"):
        directory = output / status
        if directory.exists():
            shutil.rmtree(directory)
        directory.mkdir(parents=True)
    for entry in VALID + INVALID + PRESERVED:
        (output / path_for(entry)).write_bytes(entry["data"])
    text = json.dumps(manifest(), indent=2, ensure_ascii=True) + "\n"
    (output / "manifest.json").write_bytes(text.encode("ascii"))
    return len(VALID), len(INVALID)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT,
                        help="directory to write (default: conformance/)")
    args = parser.parse_args()
    if "sha512_256" not in hashlib.algorithms_available:
        print("SHA-512/256 is unavailable in this Python build", file=sys.stderr)
        return 1
    valid_count, invalid_count = write(args.output)
    print(f"Wrote {valid_count} valid and {invalid_count} invalid vectors to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
