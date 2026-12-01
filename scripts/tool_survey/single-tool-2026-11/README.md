# Single-tool tests (2026-11-06 and 2026-11-14)

Scripts of two of the single-tool tests in
[docs/TOOL_COMPATIBILITY.md](../../../docs/TOOL_COMPATIBILITY.md#single-tool-tests-2026-10-20-to-2026-11-14).
They are kept as run, with their working directories under `$HOME/.cache`.

PEFF and FHP protein files (2026-11-06; pyteomics 5.0.2, Comet 2026.01 rev. 1, fair-bioheaders 0.9.0):

| File | Purpose |
| --- | --- |
| `move_block.py` | Moves the leading `;~` block of an FHP file to just before the first `>` line and recomputes the checksum |
| `make_ms2.py` | Writes a small synthetic MS2 file (b/y ion ladders) for given peptides |
| `pyteomics_test.py` | Reads each file with `pyteomics.peff.IndexedPEFF` and `pyteomics.fasta.read` |
| `run_comet.sh` | Searches the MS2 file against each database with Comet, `peff_format` 0 and 2 |
| `run_toolkit.sh` | Runs `bioheaders validate`, `verify` and `strip` on each file |

BRAKER (2026-11-14; `teambraker/braker3:latest` image with BRAKER 3.0.8):

| File | Purpose |
| --- | --- |
| `run_braker.sh` | Runs `braker.pl` in the container on one genome (plain or FHR) with a chosen AUGUSTUS config |
| `run_prothint.sh` | Runs ProtHint in the container with the GeneMark output of the plain run |

The BBTools (2026-10-20) and Jellyfish (2026-10-30) tests were single commands; they are given
in bbushnell/BBTools#38 and gmarcais/Jellyfish#215.
