# Round 8 (2026-11-27)

Helper scripts of the round-8 survey in
[docs/TOOL_COMPATIBILITY.md](../../../docs/TOOL_COMPATIBILITY.md#round-8-2026-11-27)
(assembly, comparison, typing, polishing and phylogeny tools). They are kept as run, with
their working directory under `$HOME/.cache/survey8`.

| File | Purpose |
| --- | --- |
| `mk.sh` | Creates one conda environment per tool group (`mk.sh NAME PACKAGES...`, conda-forge and bioconda) |
| `sim.py` | Makes the deterministic test assembly from a plain genome FASTA (seed 42): 12 contigs plus a 60 kb near-duplicate haplotig, 20x 10 kb HiFi reads, 30x paired 150 bp reads and 200,000 Hi-C pairs (BED) |
| `gtdb_prod.py` | Runs GTDB-Tk's Prodigal stage, the first step of `identify` that reads the genomes, without the reference data |

Inputs: *E. coli* K-12 MG1655 (GCF_000005845.2), *E. coli* O157:H7 Sakai (GCF_000008865.2) and
*S. flexneri* 2a 301 (GCF_000006925.2) from NCBI RefSeq. For each genome the survey used the
file as downloaded (control), a copy with one leading `;` line, and an FHR copy written by
`bioheaders combine` (fair-bioheaders 0.14.0, 20 `;~` lines), plus gzip copies. The 16S
alignment (21 sequences) was made with Barrnap and MUSCLE from the three genomes.

The tool commands themselves were run by hand, one tool group at a time, and are listed in the
"Operation" column of the round-8 table; there is no single runner script. Tool versions are in
that table.
