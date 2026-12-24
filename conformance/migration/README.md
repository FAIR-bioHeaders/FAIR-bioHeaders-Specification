# C-V100 migration cases

These proposed file-level migration vectors accompany [Specification #330](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/330#issuecomment-8044546721).
They exercise the [M3–M10 migration contract](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Tools/blob/9ec535806f87297179e9c1889f3829d0db173909/specs/020-spec-v1-support/contracts/migrate.md).
The targets refer to the [prepared v1.0.0 schemas](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/tree/7f7c395479a8e99462087ef645328cdbaf2acebf).
This separate suite leaves the released carrier manifest, registry and authoring
release untouched. Inclusion here does not publish a schema or qualify a CLI.

## Reproduce

Run from the Specification root.

```sh
python scripts/check_migration.py
python -m unittest discover -s tests -p test_migration_vectors.py -v
```

The first command uses the standard library. The tests use PyYAML from
`requirements-validation.txt`. They verify inventory, checksums, payloads and
the allowed metadata changes without calling the implementation.

For a separate execution receipt, install the binding built from
[Tools 9ec53580](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Tools/commit/9ec535806f87297179e9c1889f3829d0db173909)
into an isolated environment. Record the commit and wheel digest. A matching
package version alone cannot identify this build. The prepared engine pin
`896341a2` and the linked candidate have identical FHR, FHP, FHGFF3 and FHT
schema bytes. Their carrier manifests differ.

```sh
python -I scripts/check_migration.py --engine
```

The engine option requires a compatible installed binding. It runs both check
and write modes, propagates the actual parent entry and verifies each output
and its second migration. A fixture-only run reports engine replay as NOT_RUN.

## Portable interpretation

Read [cases.json](cases.json) in order. Resolve input and non-null output
paths under `files/` as bytes. The inventory uses SHA-256. The embedded
checksum is base64 SHA-512/256 over every byte except the entire root checksum
line, including the GFF3 directive, nested checksums and original line endings.
All cases use uncompressed input and the family-1 profile. In-memory calls
use the input filename as label. Supply any listed operations, limits and
the named prior case's ledger. No input or expected output may be overwritten.

| Cases | Required observation |
| --- | --- |
| parent, raw-v8, graph | Upgrade FHR to 3.0. Preserve CRLF payload bytes, select the earlier raw-main record using V8 and normalise the leading-zero taxon identifier in GFA. |
| ask-producer, supply-uri | First require user input at the missing URI. Apply the explicit synthetic value only in the second case. |
| no-map, parent-first, current-relink | The FHP child retains an unmapped checksum with a warning. A verified parent mapping changes the link even for an already-current child. |
| annotation | Upgrade FHGFF3 to 2.0 while keeping the version directive first and the feature bytes intact. |
| current, transcript | FHR 3.0 and FHT 1.0 stay unchanged. |
| legacy, carrier, injected-carrier | Refuse FHR 1 and either source or working-record FHGM carriers. Presence alone triggers the safeguard. No model verdict is claimed. |
| budget, tamper | Distinguish a header budget refusal from a changed sequence byte. Never restamp the tampered source. |

The optional `selection`, `code`, `warning` and `need` fields identify required
observations. Only a migrated write returns bytes. A check returns the same
prospective ledger entry without bytes. Unchanged inputs yield an identity
entry. Refused and needs-input cases yield neither bytes nor entries.

All examples are synthetic. The [legacy input](../valid/fasta-schema-raw-main-version-1-integer.fhr.fasta)
is copied byte-for-byte. Other pairs were authored from the rules using
PyYAML safe dumping with insertion order and independently stamped with
Python hashlib. No engine output was used to generate the expected files.
Review fixture and digest changes together.

The project-owned arrangement of this new test collection is covered by
[ODbL 1.0](https://opendatacommons.org/licenses/odbl/). The copied legacy
fixture retains its original terms. The checker and tests use MPL-2.0.
