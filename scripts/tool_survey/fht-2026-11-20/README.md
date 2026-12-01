# Transcriptome tools with FHT headers (2026-11-20)

Scripts of the FHT transcriptome survey in
[docs/TOOL_COMPATIBILITY.md](../../../docs/TOOL_COMPATIBILITY.md#transcriptome-tools-with-fht-headers-2026-11-20).
They are kept as run, with their working directory under `$HOME/.cache/fht-survey`.

| File | Purpose |
| --- | --- |
| `mkenv.sh` | Creates one conda environment per tool (`mkenv.sh NAME PACKAGES...`) |
| `run.sh` | `run.sh TOOL VARIANT` runs one tool on `data/VARIANT.fa` (`plain`, `semi` or `fht`) in a fresh directory and appends each step's exit code to `rc.tsv` |
| `batch.sh` | Runs `run.sh` (a frozen copy) for a list of tools on all three variants |
| `compare.py` | Compares every output file of a tool's `semi` and `fht` runs with its `plain` run |
| `qcmp.py` | Compares two quantification tables by transcript (rows, lengths, values, correlation) |
| `exit-codes.tsv` | Exit code of every step in the final batches (A to G). seqkit and gffread were run separately and are not in it |

Inputs: Ensembl 116 *S. cerevisiae* R64-1-1 `cdna.all` (6,612 transcripts) as downloaded
(`plain`), with one added `;` line (`semi`), and with an FHT header written and verified by
`bioheaders combine` (fair-bioheaders 0.13.1, FHT schema 1.0) (`fht`); 195,522 read pairs
simulated with wgsim.

Tool keys in `run.sh`: `td571` and `td700` are TransDecoder 5.7.1 and 7.0.0, `pytd` is
PyTransDecoder, `salmon` is salmon 2.12.0 (with Corset), `salmon110` is salmon 1.10.3,
`trinity` is Trinity 2.15.2 and `trinitymaster` Trinity master 815ce3f, `trinitys110` runs
Trinity's abundance script with salmon 1.10.3, `buscoP` is BUSCO with the `fasta-pearson`
patch, and `evigene` is EvidentialGene `tr2aacds4.pl`.
