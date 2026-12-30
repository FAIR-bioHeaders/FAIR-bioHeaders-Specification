# Tool compatibility of FHR-headed files

This survey tests how common bioinformatics tools handle FASTA, GFA and GFF3
files that carry FHR header lines (`;~` in FASTA, `#~` in GFA and GFF3). It
answers [#40](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/40)
(FASTA and GFA tools) and
[#49](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/49) (GFF3
tools; spec 007 FR-006). Run date: 2026-10-08. Later rounds, through 2026-11-27, are
described in their own sections below, and every FASTA reader tested is listed once in the
[inventory](#inventory-of-fasta-readers-all-rounds).

## Summary counts

Counted from the [inventory table](#inventory-of-fasta-readers-all-rounds), one row per tool or
library; upstream status as of 2026-11-30, updated for bowtie2, ClipKIT and salmon on 2026-12-09 and for skani, GTDB-Tk, kb-python, Polypolish and trimAl on 2026-12-21.
`python scripts/tool_survey/inventory_counts.py --check` recomputes these numbers from the table
and fails if they differ.

| Count | Tools |
| --- | --- |
| Tools and libraries tested that read FASTA | 117 |
| Read the headed file unchanged | 37 |
| Failed (all kinds) | 80 |
| Failed: fails | 65 |
| Failed: exit-0 failure | 5 |
| Failed: silent wrong output | 10 |
| Failing tools with an accepted upstream change | 24 |
| Failing tools with an open issue or PR | 26 |
| Failing tools whose upstream declined | 7 |
| Failing only via htslib faidx | 6 |
| Failing tools not contacted | 17 |
| GFA- and GFF3-only tools tested (all work) | 12 |
| All tools and libraries tested | 129 |

The 24 accepted changes are at different stages. For 11 of the tools the fix is in a published
release of the tool or of the library it uses (pyfaidx 0.9.1 for pyfaidx and Liftoff, htsjdk 6.0.0
for Picard, `@gmod/indexedfasta` 5.0.14 for JBrowse 2, DIAMOND 2.2.9, AUGUSTUS 3.6.0,
TransDecoder 7.0.0, BRAKER4 v0.7.0-beta, Trinity 2.16.4, dRep 4.0.4 and ClipKIT 2.16.3). For 12 it
is merged or committed but not released, and InterProScan 6 has a fix promised for its next
release. Picard and GATK do not yet ship htsjdk 6.0.0. Six tools fail only because htslib faidx cannot build an index
for the file (samtools, bedtools getfasta, pysam, PASA, YaHS and wfmash); for samtools region
reads, PASA, YaHS and wfmash a prebuilt `.fai` that skips the header works.

## What "headed" means

A headed file is a valid FHR file: `;~` header lines before the first `>` record (FASTA) or `#~`
lines (GFA, GFF3), written by the FHR converter or `bioheaders combine`, which escape a raw `>` or
`@` in header values as rule R11 of [FORMAT.md](FORMAT.md) requires. The 2026-10-08 and
2026-10-18 rounds predate R11, but their header had no raw `>` or `@`, so it is valid under R11
too; the headers of the later rounds were checked the same way.
Header values that contain a raw `>` or `@` were tested separately from 2026-10-19 (the "raw
`@`/`>`" columns) and are not counted: Mash, seqfu, ape, Kraken2, MMseqs2 and BWA-MEM2 misread or
reject such values but read R11 headers correctly, so they count as working. Concatenated files, which R10
forbids, are also not counted. Each headed file was compared with the same file without the header
(the control); FHT and FHP headers were used for the transcriptome and protein tools.

## Method

Every test runs twice in fresh directories. One run uses a header-free control
file and the other uses the same file with an FHR header. Each output is reduced
to a fingerprint: record names, lengths and an MD5 of the upper-cased sequence
for FASTA/SAM output, sorted `S`/`L`/`P` lines for GFA, and an MD5 of the text
with `;~`/`#~` lines removed for other outputs. For FASTA, only the leading `;`
block is excluded; `;` text inside a record counts as sequence, so absorbed
header text shows up as a change. The two fingerprints are then compared.
Separately, the survey counts how many FHR lines the tool copied into its
output. The runner marks differences as `b?`. Each one was checked by hand
against its diff in
[results/diff](../scripts/tool_survey/results/diff), and all are reported
below as **b**.

| Class | Meaning |
| --- | --- |
| **a** | Works. Exit 0 and output identical to the control run. The header is ignored, or copied through (see "header kept"). |
| **b** | Works but misreads the header as sequence or names. Exit 0 and output differs from the control: silent corruption. |
| **c** | Fails. Non-zero exit, or **c (exit 0)**: prints an error and writes no data but exits 0. |
| n/a | The control file fails too, so the header is not the cause. |

Inputs come from [scripts/tool_survey/make_inputs.py](../scripts/tool_survey/make_inputs.py),
and the runner is [run_survey.py](../scripts/tool_survey/run_survey.py). The
raw results are in [results.tsv](../scripts/tool_survey/results/results.tsv).

- **FASTA**: three records (5000, 3000 and 1200 bp; 60-column lines; one
  soft-masked stretch). The FHR copy is made with `fhr-fasta-combine` 0.3.3 and
  [example.fhr.yaml](../examples/example.fhr.yaml), giving 52 `;~` lines.
  Variants: plain; gzip (made with Python `gzip`, not BGZF); BGZF (written by
  `fhr-fasta-combine -o x.fa.gz`; the BGZF control was made with
  `fhr-fasta-strip`); CRLF line endings; unwrapped (for `fasta-2line`); and
  `edge.comment1.fa`, which has one leading `;` line. That edge file is not
  valid FHR. It probes parsers that read leading lines as an unnamed record.
  Two concatenations, both invalid under R10, test what happens when header
  lines follow a record. `concat.fhr.fa` is `cat genome.fhr.fa extra.fhr.fa`.
  `concat.mixed.fa` is `cat genome.fa extra.fhr.fa`. Both are compared with
  `cat genome.fa extra.fa`.
- **GFA**: GFA1 with four segments, four links and two paths. The FHR copy is
  made with `fhr-gfa-combine`. A copy with numeric segment IDs is used for odgi.
- **GFF3**: three genes (one with two mRNAs), multi-line CDS features, and two
  `##sequence-region` lines. The survey predates the FHGFF3 release, so the 25 `#~` lines are
  hand-written, schema-like YAML rather than toolkit output. The lines follow `##gff-version 3` and come
  either before (`fhr.gff3`) or after (`fhr.sr-before.gff3`) the
  `##sequence-region` lines. A third variant has a `##FASTA` section.
- **Mapping**: 20 exact 150 bp reads. A small BAM for the counting tools is made
  by mapping them to the control genome.

## Environment

Linux x86-64; conda-forge and bioconda through micromamba. The pins are in
[environment.yml](../scripts/tool_survey/environment.yml) and
[environment-graph.yml](../scripts/tool_survey/environment-graph.yml). Other
software: Node 20.19.4 with `@jbrowse/cli` 4.3.0 and `@gmod/gff` 2.1.0
([package.json](../scripts/tool_survey/package.json)), and the FHR converter
(`fhr`) 0.3.3.

## FASTA

| Tool | Version | Command | Inputs | Class | Notes |
| --- | --- | --- | --- | --- | --- |
| samtools faidx | 1.24 (htslib 1.24) | `samtools faidx x.fa`; region fetch | plain, BGZF, CRLF, edge | **c** | `[E::fai_build_core] Format error, unexpected ";" at line 1`; no `.fai` written. Plain gzip is n/a (the control fails too: gzip, not BGZF). |
| samtools dict | 1.24 | `samtools dict x.fa` | plain, BGZF | a | Sequence `@SQ` lines (name, length, M5) match the control. |
| bgzip -t | htslib 1.24 | `bgzip -t x.fa.gz` | BGZF | a | Checks the compression only; the converter's BGZF output is valid. |
| pysam.FastaFile | 0.24.0 | `FastaFile(x).fetch()` | plain, BGZF | **c** | Calls htslib faidx: `OSError` with the same `;` error. |
| pysam.FastxFile | 0.24.0 | iterate records | plain, gzip, BGZF, CRLF, edge | a | kseq parser skips lines before the first `>`. |
| seqkit stats | 2.14.0 | `seqkit stats -T -a` | plain, gzip | **c (exit 0)** | `[ERRO] fastx: invalid FASTA/Q format`; prints only the column header but exits 0. |
| seqkit seq / grep | 2.14.0 | `seqkit seq`, `seqkit grep -p chr2` | plain, gzip, edge | **c** | Exit 255, `invalid FASTA/Q format`. |
| seqkit faidx | 2.14.0 | `seqkit faidx x.fa chr2:1-60` | plain | **c** | `invalid fasta file`. BGZF is n/a (seqkit faidx does not support gzip). |
| seqtk seq / comp | 1.5-r133 | `seqtk seq -l 60`, `seqtk comp` | plain, gzip, CRLF, edge | a | kseq. |
| bioawk | 1.0 | `bioawk -c fastx` | plain, gzip, edge | a | kseq. |
| pyfaidx | 0.9.0.4 | `Fasta(x)` | plain | **c** | `FastaIndexingError: Line length of fasta file is not consistent! ... >None at line 2`. |
| pyfaidx | 0.9.0.4 | `Fasta(x)` | edge (one `;` line) | **b** | Builds a record named `None` whose sequence is the comment text, plus the three real records. See [Silent corruption](#silent-corruption). |
| Biopython `SeqIO` `fasta` | 1.88 | `SeqIO.parse(x, "fasta")` | plain, CRLF, edge | **c** | `ValueError: This FASTA file contains comments at the beginning of the file...`; the message suggests `fasta-pearson`. |
| Biopython `fasta-pearson` | 1.88 | `SeqIO.parse(x, "fasta-pearson")` | plain | a | Skips leading lines. |
| Biopython `fasta-2line` | 1.88 | `SeqIO.parse(x, "fasta-2line")` | unwrapped | **c** | `Expected FASTA record starting with '>'`. |
| BWA | 0.7.19-r1273 | `bwa index`; `bwa mem` | plain, gzip, edge | a | `@SQ` lines and every alignment (name, contig, position, CIGAR) match the control. |
| minimap2 | 2.31-r1302 | `minimap2 -d`; `minimap2 -a` | plain, gzip, edge | a | Same comparison as BWA. |
| bowtie2-build | 2.5.5 | `bowtie2-build x.fa idx` | plain, edge | **c** | `Reference file does not seem to be a FASTA file`. On edge: `Encountered empty reference sequence`, then exit 1. |
| hisat2-build | 2.2.3 | `hisat2-build x.fa idx` | plain | **c** | Same message as bowtie2. |
| STAR | 2.7.11b | `--runMode genomeGenerate` | plain | **c** | `the first character is ';' (59), not '>'`. |
| salmon | 2.8.0 | `salmon index -t x.fa` | plain | **c** | `index build failed`. |
| kallisto | 0.52.0 | `kallisto index`; `inspect` | plain, edge | a | Target, k-mer and unitig counts match. |
| makeblastdb | BLAST 2.17.0+ | `makeblastdb -parse_seqids`; `blastdbcmd -entry all` | plain, edge | a | Records extracted from the database match the control. |
| bedtools getfasta | 2.31.1 | `bedtools getfasta -fi x.fa -bed r.bed` | plain, BGZF, edge | **c** | htslib faidx error; exit 1. |
| Picard CreateSequenceDictionary | 3.5.0 (htsjdk) | `-R x.fa -O x.dict` | plain, edge | **c** | `SAMException: ... Expected > but saw chr(59)`. Leaves a partial `x.dict` containing only `@HD VN:1.6`. |
| UCSC faToTwoBit / faSize | 482 | `faToTwoBit`, `faSize -detailed` | plain | **c** | `Expecting '>' line 1`. |
| pyfastx | 2.3.1 | `pyfastx.Fasta(x)` | plain, gzip | **c** | `not plain or gzip compressed fasta formatted file`. |
| MAFFT | 7.526 | `mafft --auto` | plain, edge | a | Same alignment as the control. |
| gffread `-g` | 0.12.9 | `gffread genes.gff3 -g x.fa -x cds.fa` | plain | **c** | `sequence lines in a FASTA record must have the same length!` |
| AGAT (BioPerl `Bio::DB::Fasta`) | 1.7.0 | `agat_sp_extract_sequences.pl -f x.fa` | plain | **c** | `Each line of the fasta entry must be the same length ... ';~taxon:'`. |
| JBrowse CLI `add-assembly` | 4.3.0 | `jbrowse add-assembly x.fa` | plain | **c** | Needs a `.fai`, which samtools cannot build for this file. |
| Bioconductor Biostrings | 2.80.2 | `readDNAStringSet(x)` | plain | a | Added 2026-10-18. Same names and sequences as the control. Biostrings skips leading `;` lines but rejects `#` or unmarked lines (`">" expected at beginning of line 1`). |
| scikit-bio | 0.7.4 | `skbio.io.read(x, format="fasta")` | plain | **c** | Added 2026-10-18. `FASTAFormatError: Found non-header line when attempting to read the 1st record`. |
| noodles-fasta (Rust) | 0.68.0 | `noodles_fasta::io::Reader::records()` | plain | **c** | Added 2026-10-18. `invalid prefix`. |
| rust-bio (Rust) | 4.2.2 | `bio::io::fasta::Reader::records()` | plain | **c** | Added 2026-10-18. `Expected > at record start.` |
| BioJulia FASTX.jl | 2.2.0 (Julia 1.11.7) | `FASTAReader` | plain | **c** | Added 2026-10-18. `Error when parsing FASTX file. Saw unexpected byte ';' on line 1`. |
| HMMER/Easel `esl-reformat` | HMMER 3.4 | `esl-reformat fasta x.fa` | plain | **c** | Added 2026-10-18. `Parse failed (sequence file x.fa)`. |
| EMBOSS `seqret` | 6.6.0 | `seqret -sequence x.fa -auto` | plain | **c** | Added 2026-10-18. `Unable to read sequence`. With `#` lines instead it is **b**: EMBOSS detects GDE format and writes one sequence made of header text and all records. |
| MMseqs2 `createdb` | 18.8cc5c | `createdb`, then `convert2fasta` | plain | a | Added 2026-10-18. Same sequences as the control. |
| DIAMOND `makedb` | 2.2.8 | `makedb`, then `getseq` (protein) | plain | **c** | Added 2026-10-18. `First line must begin with '>' (FASTA) or '@' (FASTQ)`. |
| CD-HIT `cd-hit-est` | 4.8.1 | `cd-hit-est -c 1.0` | plain | a | Added 2026-10-18. Same representative sequences as the control. |
| Clustal Omega | 1.2.4 | `clustalo -i x.fa` | plain | **c** | Added 2026-10-18. `Can't determine format of sequence file`. |
| MUSCLE `-align` | 5.3 | `muscle -align x.fa` | plain | **c** | Added 2026-10-18. `Expected '>' in FASTA, got ';~schema: ...'`. |
| IQ-TREE | 3.1.4 | `iqtree3 -s x.aln.fa` (DNA alignment) | plain | **c** | Added 2026-10-18. `Unknown sequence format`. With `#` lines it tries NEXUS: `Expecting #NEXUS to be the first token`. Fixed on master by iqtree/iqtree3#235 (merged 2026-11-02; next release). |

bcftools (for example `bcftools norm -f`), GATK and other htslib/htsjdk
reference consumers were not run separately. They load references through the
same faidx/htsjdk code, so they inherit the **c** result above.

## GFA

| Tool | Version | Command | Class | Header kept | Notes |
| --- | --- | --- | --- | --- | --- |
| gfatools stat | 0.4-r214 (bioconda gfatools 0.5.5) | `gfatools stat` | a | n/a | |
| gfatools gfa2fa | same | `gfatools gfa2fa` | a | no | |
| gfatools view | same | `gfatools view` | a | no | `#` lines dropped. |
| vg | 1.76.1 | `vg convert -g x.gfa -f`; `vg stats -lz` | a | no | Warns `[GFAParser] Ignoring unrecognized # line type`. |
| odgi | 0.9.4 | `odgi build -g`; `stats -S`; `view -g` | a | no | Numeric-ID copy. odgi rejects non-numeric segment names whether or not there is a header. |
| gfapy | 1.2.3 | `Gfa.from_file`; `to_file` | a | yes (52) | Comments are kept and written back. |

No GFA tool tested misreads `#~` lines: `#` comments are part of GFA1.

## GFF3

Each row covers three inputs: header before `##sequence-region`, header after
`##sequence-region`, and a file with a `##FASTA` section. Results did not
differ between the first two.

| Tool | Version | Command | Class | Header kept | Notes |
| --- | --- | --- | --- | --- | --- |
| GenomeTools `gt gff3validator` | 1.6.5 | `gt gff3validator` | a | n/a | `input is valid GFF3` for all three. |
| GenomeTools `gt gff3` | 1.6.5 | `gt gff3 -sort -tidy -retainids` | a | yes (25) | Moves `##sequence-region` lines above the `#~` block. |
| gffread | 0.12.9 | `-T`; `-E -o`; `-g genome.fa -x` | a | no | Writes its own `# gffread` comment lines instead. |
| AGAT | 1.7.0 | `agat_convert_sp_gxf2gxf.pl`; `agat_sp_statistics.pl` | a | yes (25) | Header kept in place (after `##gff-version 3`); statistics identical. |
| gffutils | 0.14 | `create_db(..., merge_strategy="create_unique")` | a | n/a | Features and `directives` identical; `#~` lines are not stored. |
| bedtools | 2.31.1 | `sort -header`; `intersect` | a | `sort -header`: yes | The `##FASTA` variant is n/a (bedtools reads the FASTA lines as features). |
| bgzip + tabix | htslib 1.24 | sort, `bgzip`, `tabix -p gff`, region query | a | `tabix -H`: yes | Header lines must stay at the top when sorting (`grep '^#'` first). `##FASTA` is n/a (tabix cannot parse it). |
| htseq-count | HTSeq 2.1.2 | `-f bam -t exon -i Parent` | a | n/a | `##FASTA` is n/a (HTSeq rejects it in the control too). |
| featureCounts | subread 2.1.1 | `-F GTF -t exon -g Parent` | a | n/a | |
| JBrowse CLI | 4.3.0 | `add-track`; `text-index` | a | n/a | Trix index byte-identical to the control. |
| `@gmod/gff` (JBrowse 2 parser) | 2.1.0 | `parseStringSync` | a | as comments | `#~` lines come back as comment items; features, directives and sequences match. |

## Concatenated files (invalid under R10)

`cat a.fhr.fa b.fhr.fa` and `cat a.fa b.fhr.fa` leave `;~` lines after the last
record of the first file. R10 makes such a file invalid, and
`fhr-fasta-validate` rejects it. Concatenating FASTA files is routine, though,
so the survey also ran the FASTA tools on these files.

| Tool | `cat fhr + fhr` | `cat plain + fhr` | Effect when it "works" |
| --- | --- | --- | --- |
| samtools dict | **b** | **b** | chrM length 1200 → 2613 and a different M5: the header text is counted as chrM sequence. |
| pysam.FastxFile, seqtk seq/comp, bioawk | **b** | **b** | chrM 1200 → 2719. |
| minimap2 (`-d`, `-a`) | **b** | **b** | `@SQ SN:chrM LN:2719` in the index and the SAM header. |
| kallisto index | **b** | **b** | k-mers 9,880 → 11,367 (the header is indexed as target sequence). |
| seqkit stats/seq/grep | c | **b** | Rejects a leading `;` but absorbs later `;` lines into chrM. |
| Biopython `fasta` | c | **b** | chrM 1200 → 2613. |
| bowtie2-build, hisat2-build | c | **b** | chrM 1886 in the index. |
| STAR, salmon | c | **b** | STAR `chrNameLength` chrM 2719; salmon offsets show chrM 2687. |
| Picard CreateSequenceDictionary | c | **b** | chrM 2719 with a different M5. |
| UCSC faToTwoBit, faSize | c | **b** | chrM 2279 (non-letters dropped). |
| pyfastx | c | **b** | chrM 2714. |
| BWA | c | c | `bwa index` exits 0, but `bwa mem` then fails: `[bns_restore_core] Parse error reading .amb`. |
| samtools faidx, bedtools getfasta, pysam.FastaFile | c | c | Fails here only because the header lines differ in width from chrM's lines (`Different line length in sequence 'chrM'`). With equal widths faidx indexes the text: `printf '>a\nACGT\n;mid\n>b\nGG\n'` gives `a` length 8, sequence `ACGT;mid`. |
| pyfaidx, MAFFT, gffread, AGAT/BioPerl, seqkit faidx, JBrowse | c | c | |
| makeblastdb, Biopython `fasta-pearson` | a | a | Skip `;` lines anywhere. |

## Silent corruption

**Valid FHR files.** In the FASTA, GFA and GFF3 surveys above, no tool silently
changed sequence data, names or features. Every class **a** result had a
fingerprint identical to its control. This covers BWA, minimap2, kallisto,
makeblastdb, MAFFT, seqtk, bioawk, pysam.FastxFile, Biopython `fasta-pearson`,
and all GFA and GFF3 tools.

The later [annotation and assembly survey](#annotation-and-assembly-tools) found
two silent misreads of valid files, both in the tools' own FASTA parsers: QUAST
counts the header as an extra contig in its threshold rows (ablab/quast#300), and
TransDecoder 6.0.0 predicts ORFs on the header text (fixed in TransDecoder v7.0.0,
released 2026-11-02, TransDecoder/TransDecoder#213). See [Upstream support](#upstream-support).
The [2026-10-22 survey](#more-tools-2026-10-22) found a third: JBrowse 2's unindexed FASTA
adapter (`UnindexedFastaAdapter`, the `parseSmallFasta()` code of `@gmod/indexedfasta`) shows
the header as an extra reference sequence named `;~schema:`. The
[round-5 survey](#more-tools-round-5-2026-10-28) (gene callers, clustering, alignment and
phylogeny tools, including FHP protein files) found none. The later rounds found seven more,
again in the tools' own readers: BBTools `stats.sh` (an extra contig), pyteomics' sequential FASTA
reader (the first protein takes the header as its description), SNAP (no predictions, exit 0),
Trinity's `Fasta_reader.pm` (an extra transcript), gfastats (0 scaffolds), MUMmer 3.23 (shifted
coordinates) and dRep 4.0.3 (a genome that skani skips is clustered on its own). See
[Single-tool tests](#single-tool-tests-2026-10-20-to-2026-11-14),
[Annotation pipelines](#annotation-pipelines-2026-11-16),
[Transcriptome tools](#transcriptome-tools-with-fht-headers-2026-11-20) and
[Round 8](#round-8-2026-11-27). Of the ten silent misreads, QUAST, TransDecoder, JBrowse 2,
pyteomics, SNAP, Trinity and dRep have accepted fixes.

**Concatenated files (above).** These are the main corruption risk. Most
tools that accept a leading header silently append a later header to the
previous record's sequence. That changes its length, its MD5 and SeqCol
digests, any `.dict`, and the aligner indexes. The tools that reject a leading
header (STAR, Picard, UCSC, seqkit, bowtie2, salmon) do the same with a header
that follows a record. The FHR rules already forbid this. Strip each FHR file
before concatenating it with others, and run `fhr-fasta-validate` on inputs.

**One leading comment line (pyfaidx).** With exactly one leading `;` line, or
several of equal width, pyfaidx indexes the comment as an unnamed sequence:

```text
$ printf ';~ab: 1\n;~cd: 2\n>chr1\nACGTACGT\nACGT\n' > eq.fa
$ python -c 'import pyfaidx; f=pyfaidx.Fasta("eq.fa"); print({k: str(f[k][:]) for k in f.keys()})'
{'None': ';~ab: 1;~cd: 2', 'chr1': 'ACGTACGTACGT'}
$ cat eq.fa.fai
None	14	0	7	8
chr1	12	22	8	9
```

Real FHR headers have lines of different widths, so pyfaidx fails with an
error instead. The edge case still affects files with legacy `;` comments.

Related, smaller risks:

- **Errors with exit 0.** `seqkit stats` reports `invalid FASTA/Q format` but
  exits 0 and prints an empty table, so a pipeline does not stop. Likewise,
  `bwa index` succeeds on a concatenated file and the failure appears only at
  `bwa mem`.
- **Partial output.** Picard leaves a `.dict` file holding only `@HD`, which a
  make-style workflow may treat as up to date.
- **Stale headers in derived files.** `gt gff3`, AGAT, `bedtools sort -header`,
  tabix and gfapy copy `#~` lines into files whose bytes have changed. The
  copied `checksum` then no longer matches the file. FHR validation catches
  this; anything that reads the header without validating it does not. `gt`
  also reorders `##sequence-region` lines above the header block (relevant to
  the open placement question in spec 007 FR-001).

## Summary of risks

1. **FASTA indexing is the main gap for valid files.** htslib faidx rejects the
   file, and so does everything built on it: samtools faidx, pysam.FastaFile,
   bedtools getfasta, JBrowse assemblies, Ensembl VEP (which then crashes in
   `Bio::DB::HTS`), and bcftools/GATK-style reference loading. A `.fai` that
   skips the header, as pyfaidx 0.9.1 writes it, lets the region readers work.
   htsjdk (Picard), pyfaidx, seqkit, pyfastx, UCSC tools, gffread, BioPerl
   `Bio::DB::Fasta`, the Burrows-Wheeler builders (bowtie2, HISAT2), STAR,
   salmon and Bakta (Biopython `fasta`) all reject it too. All of these fail
   loudly. So do, among the round-5 tools, MUMmer4 `nucmer` (which aborts), Barrnap
   (through `any2fasta`, or Easel in 0.9), RAxML-NG (coraxlib), Exonerate, Clustal Omega
   and eggNOG-mapper's DIAMOND mode and own reader.
2. **kseq-based tools work.** BWA, BWA-MEM2, minimap2, seqtk, bioawk,
   pysam.FastxFile and kallisto, plus makeblastdb, MAFFT, Kraken2, R's seqinr and
   ape, Biostrings and Biopython `fasta-pearson`, ignore the leading `;` block, and so
   do Prodigal, pyrodigal, tRNAscan-SE, MMseqs2, CD-HIT and CheckM2's genome reader
   (round 5).
3. **Concatenation corrupts data silently.** A header after the first record
   is read as sequence by most tools, including samtools dict, minimap2,
   STAR, salmon, kallisto and Picard. R10 forbids this layout; validation
   and stripping before `cat` avoid it.
4. **GFA and GFF3 headers are compatible** with every tool tested. GFF3 tools
   either drop `#~` comments or keep them (some reordered). Failures seen with
   `##FASTA` sections come from the `##FASTA` section, not from the header.
5. **Some annotation tools misread valid files silently.** QUAST and
   TransDecoder 6.0.0 read the header as sequence (see
   [Annotation and assembly tools](#annotation-and-assembly-tools)), and so does
   JBrowse 2's unindexed FASTA adapter ([More tools](#more-tools-2026-10-22)).

## Recommended workarounds

Strip the header for FASTA tools in class **c**. With the converter (0.3.3),
the output keeps every other byte; a `.gz` output name gives BGZF, which faidx
can index:

```bash
fhr-fasta-strip genome.fhr.fa.gz genome.fa.gz   # BGZF output
samtools faidx genome.fa.gz                      # verified: index and fetch work
fhr-fasta-strip genome.fhr.fa genome.fa          # uncompressed
fhr-fasta-strip genome.fhr.fa - | seqkit stats - # streaming
```

Without the converter, drop every line that starts with `;`. R10 allows FHR
lines only before the first record, and samtools rejects any `;` line anyway:

```bash
sed '/^;/d' genome.fhr.fa > genome.fa
zcat genome.fhr.fa.gz | sed '/^;/d' | bgzip > genome.fa.gz
```

Keep the FHR file as the archival copy; the stripped copy is derived. The FHR
metadata can be kept beside it as JSON/YAML with `fhr-convert`.

- **Biopython**: use `SeqIO.parse(path, "fasta-pearson")`. Avoid `fasta-blast` in
  Biopython 1.85 to 1.88: it gives every record the first record's ID
  (biopython/biopython#5377).
- **GFA**: no action needed. `fhr-gfa-strip` or `grep -v '^#~'` gives the
  original bytes back.
- **GFF3**: no action needed. To remove the header use `grep -v '^#~' x.gff3`
  (verified byte-identical to the control). Re-run FHR combine on derived files
  instead of keeping the copied header.
- **tabix**: when sorting, keep all `#` lines on top:
  `(grep '^#' x.gff3; grep -v '^#' x.gff3 | sort -k1,1 -k4,4n) | bgzip > x.gff3.gz`.

To combine FASTA files, strip each FHR file first:

```bash
for f in *.fhr.fa; do fhr-fasta-strip "$f" -; done > combined.fa
```

Then add a new header to the result with `fhr-fasta-combine` if needed.

Native support in htslib would remove most FASTA stripping. The proposal
([proposals/htslib-fasta-comments.md](proposals/htslib-fasta-comments.md),
samtools/htslib#2103 and #2106) was declined on 2026-10-15, so stripping
remains the route for faidx-based tools. See [Upstream support](#upstream-support).

For region reads there is a second route (checked 2026-10-22): htslib uses an existing `.fai`
rather than rebuilding it, and pyfaidx 0.9.1 writes a `.fai` that skips the header. With that
index, `samtools faidx x.fa chr:start-end`, Ensembl VEP `--fasta` and JBrowse `add-assembly`
read the FHR file unchanged ([More tools](#more-tools-2026-10-22)). Commands that build the
index themselves, such as `samtools faidx x.fa` without a region, still fail.

```bash
python -c 'import pyfaidx; pyfaidx.Fasta("genome.fhr.fa")'   # writes genome.fhr.fa.fai
samtools faidx genome.fhr.fa chr1:1000-2000                  # uses that .fai
```

Stripping a header removes its metadata from the working copy. For files that
cannot carry an FHR header, or tools that need a stripped copy, the
[FAIR header guideline](FAIR_HEADER_GUIDELINE.md) shows how to keep the same
metadata in each format's native header lines (GFF3 `##`/`#!`, VCF `##`,
GAF `!`). `bioheaders assess` reports what a header already provides; its shared
fixtures are in [assessment/](../assessment/README.md).

## Annotation and assembly tools

On 2026-10-19 the survey was extended to tools that consume a genome FASTA in assembly
QC and annotation work. Each was run on the same three-chromosome control genome and on the
FHR file written by fair-bioheaders 0.8.0, whose header follows rule R11 (no raw `>` or `@`).
As in [Comment markers](#comment-markers---or-none), each was also run with the header lines
marked `#` and unmarked, and once more with a header value containing a raw `@` and `>`
(`contact someone@example.org; contigs > 1000 bp`, as a pre-R11 writer would leave it).
Versions are pinned in `scripts/tool_survey/environment-annotation.yml`; results are in
`scripts/tool_survey/results/results-annotation.tsv`.

| Tool | Version | Operation | `;` (R11) | `#` | unmarked | raw `@`/`>` | Cause and notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| QUAST | 5.3.0 | `quast.py` report | **b** | **b** | **b** | **b** | Silent misread: 4 contigs and 10705 bp instead of 3 and 9200; the header becomes an unnamed contig. QUAST's own `quast_libs/fastaparser.py` (`get_chr_lengths_from_fastafile`, `create_fai_file`) counts lines before the first `>` |
| AUGUSTUS | 3.5.0 | `augustus --species=human` | **c** | **c** | **c** | **c** | `GBProcessor::determineFileType(): Couldn't determine input file type. Found bad character ':'`. AUGUSTUS's own format detection A comment line without punctuation (e.g. `;comment`) is instead read silently as an extra `unnamed-1` sequence (found 2026-10-22). |
| Liftoff (FHR genome as target or reference) | 1.6.3 | `liftoff -g genes.gff3` | **c** | **c** | **c** | **c** | `pyfaidx.FastaIndexingError: … Inconsistent line found in >None` (pyfaidx 0.9.0.4) With pyfaidx 0.9.1 (released 2026-10-19) both directions work (class **a**, checked 2026-10-20). |
| gffcompare | 0.12.10 | `gffcompare -r … -s genome.fa` | **c** | **c** | **c** | **c** | `sequence lines in a FASTA record must have the same length!` (gclib `GFastaIndex`, as gffread) |
| Mash | 2.3 | `mash sketch -i`, `mash info` | a | a | a | **b** | With a raw `@` it reads a 572 bp record named `example.org;` (kseq-style scan) |
| sourmash | 4.9.4 | `sourmash sketch dna --singleton` | **c** | **c** | **c** | **c** | `unknown file format` from screed 1.2.0, which decides the format from the first byte |
| seqfu | 1.30.3 | `seqfu cat` | a | a | a | **c (exit 0)** | With a raw `@` it writes nothing and exits 0 |
| TransDecoder | 6.0.0 | `TransDecoder.LongOrfs` | **b** | **b** | **b** | **b** | Silent misread: five ORFs predicted on a sequence named `;~schema:` made of header text. `PerlLib/Fasta_reader.pm` (also shipped with Trinity) treats the header block as a record |
| Prokka | 1.15.6 | `prokka --noanno --fast` | **c** | **c** | **c** | **c** | BioPerl 1.7.8 `Bio::SeqIO::fasta::next_seq` exception |
| BUSCO | 6.1.0 | genome mode, `bacteria_odb12` | **c** | **c** | **c** | **c** | Biopython `SeqIO` `fasta`: `This FASTA file contains comments at the beginning of the file` |
| compleasm | 0.2.10 | `compleasm run -l bacteria` | a | a | a | a | The genome goes to miniprot. The random test genome has no marker hits, so this shows only that the file is read without error |
| RepeatModeler | 2.0.9 | `BuildDatabase` | a | a | **c** | a | Accepts `;` and `#` lines; rejects unmarked text |
| RepeatMasker | 4.1.2.p1 | `RepeatMasker -lib` (custom library) | a | a | a | a | Same masking as the control, with one `FastaDB` warning per header line ("unrecognized format … is being ignored"). 4.2.4 was not run: it needs a Dfam FamDB download even with `-lib` |
| meryl (Merqury's assembly k-mers) | 1.4.2 | `meryl count k=21` | **c** | **c** | **c** | **c** | Segmentation fault |
| Merqury | 1.4.1 | `merqury.sh` | **c (exit 0)** | **c (exit 0)** | **c (exit 0)** | **c (exit 0)** | Exits 0 but writes no QV or completeness: the meryl crash inside `spectra-cn.sh` is not reported |

Not tested here: BRAKER (needs GeneMark and a licence key; tested later in a container, see
[Single-tool tests](#single-tool-tests-2026-10-20-to-2026-11-14)) and Trinity's genome-guided mode
(heavy); Trinity's Perl utilities share TransDecoder's `Fasta_reader.pm` (tested later, see
[Transcriptome tools](#transcriptome-tools-with-fht-headers-2026-11-20)). Bakta and Kraken2 (large
databases) were tested later with a stub or tiny database; see
[More tools (2026-10-22)](#more-tools-2026-10-22).

Failures fixed by upstream changes (status 2026-11-30): Liftoff (pyfaidx v0.9.1, mdshw5/pyfaidx#244,
released 2026-10-19 and verified 2026-10-20), TransDecoder (`PerlLib/Fasta_reader.pm` skips text
before the first `>` from v7.0.0, released 2026-11-02, checked in the tag source 2026-11-12) and
AUGUSTUS (released in 3.6.0, 2026-11-27, whose release notes say "comment lines starting with ';'
are allowed in FASTA input"; Gaius-Augustus/Augustus#452). QUAST is fixed on master (9d9a86e,
2026-11-20; ablab/quast#300) but not yet released, and Prokka will be fixed by the next BioPerl
release (bioperl/bioperl-live#410). gpertea/gclib#15 (merged 2026-10-28) does not reach
gffcompare: gffcompare builds against its own copy of gclib, and its master still failed on
2026-11-16. The raw-`@`/`>` failures of Mash and seqfu do not occur with R11 headers
(fair-bioheaders 0.8.0 and later). The remaining failures (sourmash/screed, BUSCO, meryl/Merqury)
are in the tools' own parsers; all three have open reports (see [Upstream support](#upstream-support)).

## More tools (2026-10-22)

On 2026-10-22 ten more tools were run on a real genome, *Mycoplasmoides genitalium* G37
(NC_000908.2, one 580,076 bp record): the R and Bioconductor FASTA readers, JBrowse 2's FASTA
code, Bakta, Kraken2, BWA-MEM2 and Ensembl VEP. The FHR file was written by
fair-bioheaders 0.8.1 (`bioheaders combine` with FAIR-bioHeaders-Tools
`examples/example.fhr.yaml`; 53 `;~` lines, R11-escaped). Each tool also read the control with a
single `;comment` line, the header marked `#` or unmarked, the header with a raw `@`/`>` value
(as in [Annotation and assembly tools](#annotation-and-assembly-tools)), and gzip or BGZF copies
where the tool reads them. Outputs were fingerprinted as above (record names, lengths and MD5s;
SAM alignments; Kraken2 classifications and `hash.k2d`; VEP consequences and HGVS). Versions are
in `scripts/tool_survey/environment-round4.yml`, inputs and runner in `scripts/tool_survey/round4/`,
and results in `scripts/tool_survey/results/results-round4.tsv`.

| Tool | Version | Operation | `;` (R11) | one `;` line | `#` | unmarked | raw `@`/`>` | gzip / BGZF | Cause and notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Biostrings | 2.80.2 (R 4.5.3) | `readDNAStringSet()`; `fasta.index()` then `readDNAStringSet()` | a | a | **c** | **c** | a | a (gzip) | Skips leading `;` lines only; `#` and unmarked lines give `">" expected at beginning of line 1`. The index offset points at the `>` line |
| seqinr | 4.2.44 | `read.fasta()` | a | a | a | a | a | a (gzip) | Skips everything before the first line that starts with `>` |
| ape | 5.8.1 | `read.FASTA()`, `read.dna(format = "fasta")` | a | a | a | a | **b** | a (gzip) | Starts a record at any `>` byte: a raw `>` gives an extra 253 bp record named `1000`. Not seen with R11 headers |
| JBrowse CLI `add-assembly` | 4.3.0 | `jbrowse add-assembly x.fa --load copy` | **c** | **c** | **c** | **c** | **c** | **c** (BGZF) | `Error: Could not resolve to a file or a URL: "x.fa.fai"`. The CLI builds no index; it needs a `.fai` (and `.gzi`) made beforehand, normally by `samtools faidx`, which rejects the file (htslib, samtools/htslib#2106, declined) |
| JBrowse CLI + `@gmod/indexedfasta` `IndexedFasta`, `BgzipIndexedFasta` | 4.3.0; 5.0.13 | `add-assembly` and region reads, with a `.fai` that skips the header | a | a | a | a | a | a (BGZF) | JBrowse's own indexed reader only follows the `.fai` offsets. With a header-aware `.fai` (pyfaidx 0.9.1 writes one) every variant matches the control |
| `@gmod/indexedfasta` `FetchableSmallFasta` (the parser copied into JBrowse 2's `UnindexedFastaAdapter`) | 5.0.13; `@jbrowse/plugin-sequence` 4.3.0 | `getSequenceNames()`, `fetch()` | **b** | **b** | **b** | **b** | **b** | n/a | Silent misread: an extra reference sequence `;~schema:` of 1,344 bp made of header text. `parseSmallFasta()` splits the whole file on `>`, so text before the first `>` becomes a record (and a raw `>` inside a header line splits it again) |
| Bakta | 1.12.2 | `bakta` genome import | **c** | **c** | **c** | **c** | **c** | **c** (gzip) | `ERROR: wrong genome file format!` `bakta/io/fasta.py` `import_sequences()` uses Biopython `SeqIO.parse(fh, 'fasta')`, which raises `This FASTA file contains comments at the beginning of the file`; `fasta-pearson` would accept it, but Bakta supports Biopython 1.78 and later and `fasta-pearson` only exists from 1.85, so the proposed fix skips the leading lines instead |
| Kraken2 | 2.17.2 | `kraken2-build --add-to-library`, `--build`; `kraken2` on 50 reads | a | a | a | a | a | n/a | `scan_fasta_file.pl` reads taxids only from `>` lines, and the build counts 1 sequence of 580,076 bp; `hash.k2d` and every read classification match the control. `--add-to-library` does not read gzip (control too) |
| Kraken2 | 2.17.2 | `kraken2` with the genome FASTA as the query | a | a | a | a | **b** | a (gzip) | With a raw `@` it classifies an extra 600 bp sequence named `example.org;` (kseq-style scan). Not seen with R11 headers |
| BWA-MEM2 | 2.3 (binary reports 2.2.1) | `bwa-mem2 index`; `bwa-mem2 mem` on 50 reads | a | a | a | a | **c** | a (gzip) | Same as BWA 0.7.19, rerun alongside: `@SQ` and every alignment match. With a raw `@` the index gains a record `example.org;` and `mem` stops with `[bns_restore_core] Parse error reading x.fa.amb` |
| Ensembl VEP | 116.3 (Bio::DB::HTS 3.01, htslib 1.21) | `vep --gff genes.gff.gz --fasta x.fa` (no cache) | **c** | **c** | **c** | **c** | **c** | **c** (BGZF) | `[E::fai_build_core] Format error, unexpected ";" at line 1`, then a segmentation fault (exit 139). VEP loads FASTA through `Bio::DB::HTS::Faidx` (htslib faidx; BioPerl `Bio::DB::Fasta` only when that is missing). `Faidx.xs` does not check `fai_load()` for NULL, so any FASTA that htslib cannot index crashes Perl instead of raising an error. With a header-aware `.fai` VEP gives the control's consequences and HGVS |

**Where the JBrowse failure comes from.** The earlier JBrowse result (`add-assembly`, above) is
htslib's: the CLI only copies an existing `.fai`, and `samtools faidx` cannot make one. That is the
behaviour samtools/htslib#2106 proposed to change. JBrowse's indexed readers work once a `.fai`
exists. JBrowse's own bug is the unindexed path, which silently shows the header as an extra
sequence.

**A header-aware `.fai` unblocks htslib readers.** htslib uses an existing `.fai` instead of
rebuilding it. The `.fai` that pyfaidx 0.9.1 writes for an FHR file
(`python -c 'import pyfaidx; pyfaidx.Fasta("x.fa")'`) skips the header, and with it
`samtools faidx x.fa chr:1000-1010` (1.24), VEP and JBrowse give the same results as for the
control. `samtools faidx x.fa` without a region still tries to rebuild the index and fails.

Not tested: a full Bakta annotation. Its smallest database (db-light 6.0) is 1.34 GB compressed
but 3.8 GB unpacked, so Bakta was run with a stub database and every annotation step skipped.
That runs the genome import, which is where the file is rejected. VEP was run without a cache.
Kraken2 used a minimal custom taxonomy with one genome.

The failures in Bakta, the JBrowse unindexed adapter and `Bio::DB::HTS::Faidx` are in the
projects' own code. All three have since been reported (oschwengers/bakta#458,
GMOD/jbrowse-components#5638, Ensembl/Bio-DB-HTS#113; status in [Upstream support](#upstream-support)).
The JBrowse `add-assembly` failure is htslib's.

## More tools (round 5, 2026-10-28)

On 2026-10-28 twelve more tools were run: gene and RNA callers (Prodigal, pyrodigal, Barrnap,
tRNAscan-SE), clustering and search (MMseqs2, CD-HIT), alignment and phylogeny (MUMmer4, Exonerate,
Clustal Omega, RAxML-NG), and the input steps of eggNOG-mapper and CheckM2. The genome is the
*M. genitalium* G37 control of [More tools (2026-10-22)](#more-tools-2026-10-22) (NC_000908.2), and
its FHR copy was written by fair-bioheaders 0.8.3 (`bioheaders combine`, FAIR-bioHeaders-Tools
`examples/example.fhr.yaml`; 53 `;~` lines, R11-escaped). The protein tools read the genome's 527
proteins predicted by pyrodigal (`-g 4`), or the first 8 of them, without a header and with an FHP
header written by `bioheaders combine` from FHP metadata (24 `;~` lines; `bioheaders verify` checks
the checksum). RAxML-NG read a 6-taxon, 600-column DNA alignment derived from the genome. Each file
also had variants with a single `;comment` line, the header marked `#` or unmarked, a raw `@`/`>`
value (genome only), and gzip copies. Outputs were fingerprinted as before: record names, lengths
and MD5s of predicted proteins or database contents; GFF coordinates; cluster tables; search hits;
`show-coords` and Exonerate `vulgar` lines; RAxML-NG's tree topology and log-likelihood. Versions are in
`scripts/tool_survey/environment-round5.yml`, inputs and runner in `scripts/tool_survey/round5/`, and
results in `scripts/tool_survey/results/results-round5.tsv`.

| Tool | Version | Operation | Input | `;` (R11) | one `;` line | `#` | unmarked | raw `@`/`>` | gzip | Cause and notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Prodigal | 2.6.3 (bioconda build) | `prodigal -i x.fa -g 4 -a p.faa -f gff` | genome | a | a | a | a | a | a | Same proteins and coordinates. Prodigal's own reader ignores lines before the first `>` |
| pyrodigal | 3.7.1 | CLI `pyrodigal -i x.fa -g 4 -a p.faa -f gff`; API `GeneFinder.train()`/`find_genes()` on records from pyrodigal's bundled reader | genome | a | a | a | a | a | a | The bundled reader (`pyrodigal/tests/fasta.py`, used by the CLI) drops text before the first `>` |
| pyrodigal API with Biopython | 3.7.1; Biopython 1.88 | `GeneFinder` on `SeqIO.parse(x, "fasta")`, as in pyrodigal's README | genome | **c** | **c** | **c** | **c** | **c** | **c** | `ValueError: This FASTA file contains comments at the beginning of the file`. The API takes sequences, not files; the error is Biopython's default `fasta` reader, and `fasta-pearson` works (biopython/biopython#5375) |
| Barrnap | 1.10.6 | `barrnap --kingdom bac x.fa` | genome | **c** | **c** | **c** | **c** | **c** | **c** | `[barrnap] ERROR: No sequences found in input`. Barrnap 1.10 normalises its input with `any2fasta -k` (0.8.1), which detects the format from the first line (`qr/^>\S/`, `any2fasta` lines 91 and 136-153; the same on master, 0.9.0) and skips the file with `WARNING: Unfamilar format with first line: ;~schema: ...`. If `any2fasta` passed the lines through, the next step, `seqkit seq`, would reject them until a SeqKit release includes shenwei356/bio#12 |
| Barrnap | 0.9 (the version Prokka 1.15 uses) | `barrnap --kingdom bac x.fa` | genome | **c** | **c** | **c** | **c** | **c** | n/a | `nhmmer failed to run - Error: Unable to guess alphabet for target sequence database file x.fa`: HMMER 3.4's Easel reader, which EddyRivasLab/easel#84 would fix. gzip fails for the control too |
| tRNAscan-SE | 2.0.13 (Infernal 1.1.5) | `tRNAscan-SE -B x.fa` | genome | a | a | a | a | a | n/a | Same 36 tRNAs. tRNAscan-SE reads the FASTA itself before calling Infernal. It does not read gzip (control too) |
| MMseqs2 | 18.8cc5c | `createdb` then `convert2fasta` | genome, proteins | a | a | a | a | **b** | a | Skips text before the first `>`. With a raw `@` it adds a 600 bp record named `example.org;` (kseq-style scan, as Mash and Kraken2); not seen with R11 headers |
| MMseqs2 | 18.8cc5c | `easy-cluster` on the proteins; `easy-search` with 8 proteins as query | proteins | a | a | a | a | n/a | a | Same clusters, representatives and hits |
| CD-HIT | 4.8.1 | `cd-hit -c 0.9` (proteins); `cd-hit-est -c 0.95` (genome) | proteins, genome | a | a | a | a | a | a | Same representatives and cluster members |
| MUMmer4 | 4.0.1 | `nucmer` (FHR file as reference or as query), `show-coords -rclTH` | genome | **c** | **c** | **c** | **c** | **c** | n/a | Aborts (exit 134, core dump). As reference: `what(): First character must be a '>', got ';'` from nucmer's own reader (`src/umd/nucmer.cc:124-126`). As query: `what(): Unsupported format` from the vendored Jellyfish parser (`include/jellyfish/whole_sequence_parser.hpp:106-117`, which accepts only `>` or `@` as the first byte). The `mummer` binary's reader (`src/essaMEM/fasta.cpp:60`) has the same check. nucmer does not read gzip (control too) |
| Exonerate | 2.4.0 | `--model protein2genome` (FHR genome as target); `--model ungapped` (FHP proteins as query) | genome, proteins | **c** | **c** | **c** | **c** | **c** | n/a | A file whose first non-blank byte is not `>` is read as a list of file or server names (`Analysis_FOSN_expand_path_list()`, `src/hub/analysis.c:1128`). For the FHR file it exits 1 after only `looking up hostname: Success`; for `;comment` it gives `** FATAL ERROR **: Cannot read file [;comment]`. Exonerate does not read gzip (control too) |
| Clustal Omega | 1.2.4 | `clustalo -i x.fa --outfmt fa` (8 proteins) | proteins | **c** | **c** | **c** | **c** | n/a | **c** | `FATAL: Can't determine format of sequence file x.fa`; with `#` lines `does not appear to be in FASTA format at line 1`. The bundled SQUID library detects the format from the first non-blank line (`src/squid/sqio.c`, `SeqfileFormat()` line 1224) and its FASTA reader requires `>` there (line 898). Not Easel, so EddyRivasLab/easel#84 does not cover it |
| RAxML-NG | 2.0.3 | `raxml-ng --search1 --msa x.fa --model GTR+G` | alignment | **c** | **c** | **c** | **c** | n/a | n/a | `ERROR: Error loading MSA: cannot parse any format supported by RAxML-NG!`; with `--msa-format FASTA`: `(CORAX-203): Illegal header line in query fasta file`. coraxlib's FASTA reader requires every record to start with `>` (`src/corax/io/fasta.c:162-165`, `corax_fasta_getnext()`); the same code is in libpll-2 |
| eggNOG-mapper | 2.1.12 (DIAMOND 2.2.8) | `emapper.py -m diamond --dmnd_db custom.dmnd --no_annot` (8 proteins) | proteins | **c** | **c** | **c** | **c** | n/a | **c** | `Error running diamond: ... First line must begin with '>' (FASTA) or '@' (FASTQ)`. The query goes straight to DIAMOND, which will accept `;` lines from its next release (bbuchfink/diamond#992) |
| eggNOG-mapper | 2.1.12 (MMseqs2 18.8cc5c) | `emapper.py -m mmseqs --mmseqs_db custom --no_annot` | proteins | a | a | a | a | n/a | a | Same hits: MMseqs2 skips the header |
| eggNOG-mapper `iter_fasta_seqs` | 2.1.12 | its own reader (used by `-m hmmer`, `--md5` and the novel-families mode) | proteins | **c** | **c** | a | **c** | n/a | **c** | `Exception: Error reading sequences: Wrong format.` The reader skips `#` lines but no others before the first `>` (`eggnogmapper/search/hmmer/hmmer_seqio.py:34` and `:61`; lines 45 and 72 on master, v3.0.0-beta6) |
| CheckM2 genome reader | 1.1.0 | `SeqReader().read_nucleotide_sequences()` (contig lengths and GC before Prodigal) | genome | a | a | a | a | a | n/a | A copy of lh3's `readfq.py`: lines before the first line starting with `>` or `@` are skipped. CheckM2 then runs Prodigal (class a above) and DIAMOND on Prodigal's header-free proteins. Prediction itself was not run (no database) |

No tool in this round misread a valid FHR or FHP file silently. The only misread, MMseqs2 with a raw
`@`, does not occur with R11 headers.

**Where the failures come from.** All are in the projects' own readers or in small libraries they
bundle, except where noted: Barrnap 1.10 (`any2fasta`, then SeqKit), Barrnap 0.9 (Easel, covered by
EddyRivasLab/easel#84, since reimplemented on Easel `develop`), the pyrodigal README pattern
(Biopython `fasta`), and eggNOG-mapper's default DIAMOND mode (fixed in DIAMOND 2.2.9,
bbuchfink/diamond#992). Clustal Omega (SQUID) and RAxML-NG (coraxlib) are not covered by any
report. The same Jellyfish parser that rejects the header as a nucmer query is also the reader of
the Jellyfish k-mer counter, tested on 2026-10-30 (see
[Single-tool tests](#single-tool-tests-2026-10-20-to-2026-11-14)).

Not tested in this round: CheckM2 prediction (its database is 1.7 GB compressed and about 3 GB
unpacked, and the environment pulls TensorFlow; run in [round 8](#round-8-2026-11-27)), eggNOG-mapper
annotation (the eggNOG databases are tens of GB) and
InterProScan (Java distribution with several GB of member databases). Update 2026-11-14 (run with Docker,
Coils only): InterProScan 5.78-109.0, the final v5 release, stops with `Error: All input sequences should
include their FASTA header lines` (exit 999) on FHP input; the loader that runs is
`LoadFastaFileIntoDBImpl.java` (lines 177-187). InterProScan 6.0.3.0 accepts FHP protein input with
results identical to the plain file, but a leading `;` line switches off its invalid-character check, and
`--nucleic` runs crash in `esl-translate` on FHR input. Reported in ebi-pf-team/interproscan6#366.

The failures in MUMmer4, Barrnap (`any2fasta`), RAxML-NG (coraxlib), eggNOG-mapper, Exonerate and
Clustal Omega were listed as candidates in FAIR-bioHeaders-Specification#121. MUMmer4
(mummer4/mummer#240), any2fasta (tseemann/any2fasta#43), eggNOG-mapper (eggnogdb/eggnog-mapper#621)
and Exonerate (nathanweeks/exonerate#39) have since been reported; RAxML-NG and Clustal Omega have
not.

## Encoding round 6 (2026-11-10): UTF-8 `#~` bytes and GFF3 tools

Issue [#210](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/210)
tested four byte-controlled FHGFF3 fixtures: plain GFF3 without a header; a
pure-ASCII header; a header with raw UTF-8 (`C3 A9`, two bytes over the ASCII
file); and the same decoded value as an ASCII-only YAML escape (`\u00E9`).
Directives, features, one ordinary `#` comment and the `##FASTA` section are
byte-identical across fixtures. Harness and full tables:
[scripts/tool_survey/round6](../scripts/tool_survey/round6/README.md).

| Tool (pin) | Mode | Accepts all four | Ordinary `#` comments | `#~` lines | Checksum claim after its own rewrite |
| --- | --- | --- | --- | --- | --- |
| fair-bioheaders 0.9.0 (`verify`/`strip`/`combine`) | FH-aware | yes (the plain file exits 1 "no header", by design) | `strip` keeps every other payload byte | `strip` removes exactly the `#~` lines; `combine` regenerates and recomputes (canonical YAML re-writes the escape to raw UTF-8) | always valid: regenerated; a copied checksum over rewritten bytes is rejected |
| simple-gff3 `gff3==1.0.1` | parse only | yes, 0 line errors | kept raw in the parse tree | kept raw as comments, raw `C3 A9` bytes and the `\u00E9` escape alike | n/a (does not write GFF3) |
| gffutils 0.14 | parse + export | yes; feature lines byte-identical | **dropped by export** | **all dropped, `#~checksum` included**; `##sequence-region` and `#!genome-build` also dropped | no header survives: the output silently stops being FHGFF3 |
| ENA gff3tools `main@1bbe070` (v5.6.4) | **not executed** — no releases and the build needs the authenticated EBI package registry (`webin-taxonomy-sdk` 401); no prebuilt jar | source-pinned only | source: lines matching `^#.*$` are skipped | source: `#~` appears nowhere in the project; only `##gff-version` is re-emitted on the write path | any rewrite path drops the header; treat output as unheaded |

The escaped ASCII form changed **no** observed parser outcome: the four
fixtures behaved identically apart from the header bytes themselves. No tested
tool rejected raw UTF-8 comment bytes — including ENA's bundled gff3tools 5.5.1
engine, run later the same day (zero encoding findings on all four fixtures; see
[round6/README §5.7](../scripts/tool_survey/round6/README.md)). Safe handling:
after any third-party GFF3 rewrite re-run `bioheaders verify` and expect "no
header"; regenerate with `combine` rather than relabeling a copied checksum.
simple-gff3 keeps comments in its parse tree, but rewrite behavior was not
tested; gffutils export drops them. The standalone v5.6.4 gff3tools remain
unexecuted — its row records source analysis, not runtime behavior.


## INSDC submission validators (#191, run 2026-11-10)

Submission-tool behaviour was unknown until
[#191](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/191).
Synthetic fixtures only (fictional organism *Exampleus syntheticus*, two contigs
of 240 and 210 bp, one gene/mRNA/exon/CDS); validation-only modes; nothing was
submitted and no account or credential was used. The FHR header is schemaVersion
"2.1", the FHGFF3 header "1.1", both built and verified with fair-bioheaders
0.9.0. Each tool was run on a header-free control and the same file with the
header, and the outputs were compared byte for byte. Harness and transcripts:
[`scripts/tool_survey/insdc-191`](../scripts/tool_survey/insdc-191/README.md).

| Tool | Version | Platform | Input | Class | Header kept | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| table2asn | 1.29.324 (built 2025-09-16, r205bed9d5a) | macOS 27 arm64 | FASTA (`.fsa`) | **a** | no | `-V vb -M n -Z`: `.sqn`, `.gbf` and `.dr` byte-identical to the control (in batch mode `-a s -V v`, `.val`/`.stats` likewise). The header is silently dropped; no message mentions it. |
| table2asn | 1.29.324 | macOS arm64 | GFF3 + FASTA | **a** | no | Logs `Recognized annotation format: GFF3`; features parse identically (`locus-tag`, mRNA, CDS all present); every output byte-identical to the control. |
| asnvalidate | 3.29.324 | macOS arm64 | `.sqn` only | n/a | n/a | Not a FASTA or GFF3 reader: `-i plain.fsa` fails on the **control** too (`FAILURE: Unable to process invalid ASN.1 file`). Both `.sqn` arms validate clean. |
| Webin-CLI | 11.0.0 | OpenJDK 27 | submission directory | **unknown** | unknown | `-validate` and `-validateFiles` exit 2 before reading any file: `ERROR: Missing required option: '-userName=USER'`, then `ERROR: Password must be provided …`. No offline mode. Not tested further. |
| gff3tools (bundled in webin-cli 11.0.0) | 5.5.1 | OpenJDK 27 | GFF3 | **a** (report) / **b** (rewrite) | no | ENA's own GFF3 engine, run directly from the jar; **not** the same as `webin-cli -validate`. Report-only (the default, writes nothing): exit 0, no finding for either arm. With an output argument it rewrites: `#~`, `#!genome-build` and ordinary comments all dropped, `locus_tag` upper-cased, bare `gene` dropped — bytes change, so an FH checksum no longer verifies. A stale-checksum FHGFF3 file passes identically: no FH checking. |
| ddbj-validator | 1.0.94 @ `f3d3599` | macOS, `pip` from git | FASTA (with `.ann`) | **c** | n/a | **Rejects the header.** `SEQ0080:ERR: Missing FASTA definition line (>Entry name)` and `SEQ0090:ERR: Invalid nucleotide code ';' at 1 position`; control 0 errors. Its auto-fix (`fixed/`, written by default) then turns the block into a bogus record named `;~schema:` whose sequence is lower-cased metadata. A single ordinary `;` line, or an 18-line `;` block with no `~`, fails the same way: this is leading-comment intolerance, not a reaction to `~`. The tool is beta and was committed the day it was tested. |
| ddbj-validator | 1.0.94 | — | GFF3 | n/a | n/a | DDBJ has no GFF3 input; its annotation format is `.ann`. FHGFF3 cannot be tested here. |

Controls that make the positive results mean something: a **stale-checksum** FHR
file (one character changed in the checksum value, still canonical base64) and a
**stale-checksum** FHGFF3 file. `bioheaders verify` rejects both; table2asn and
gff3tools produce output byte-identical to the valid-header arm, so they do not
check FH headers, they ignore them. The R11 raw-`>` file is accepted by
table2asn with no bogus record — its `;`-comment handling covers that case.

Corrected download locations: `https://ftp.ncbi.nlm.nih.gov/toolkit/annotation/
current/software/` is **404**; use
`https://ftp.ncbi.nlm.nih.gov/asn1-converters/by_program/<program>/`. The
Webin-CLI repository is [`enasequence/webin-cli`](https://github.com/enasequence/webin-cli),
not `ena-webin-cli/webin-cli` (404). NCBI ships **arm64** macOS builds, so no
Rosetta is needed; its `linux64` builds are x86-64 ELF.

Not proven: whether any INSDC node stores, shows or forwards header content in a
real submission (nothing was submitted); ENA's behaviour end to end (its CLI
needs an account); the portals' own uploaders (WebIn2, NCBI submission portal,
DDBJ NSSS/GGS); large or compressed or CRLF files, a `##FASTA` section,
prokaryotic flags, or real organisms. Single platform, pinned versions, 2026-11-10.

## Single-tool tests (2026-10-20 to 2026-11-14)

These tools were tested one at a time, each against a header-free control, while following up
other results. Scripts for the PEFF and BRAKER tests are in
[scripts/tool_survey/single-tool-2026-11/](../scripts/tool_survey/single-tool-2026-11/README.md).

| Tool | Version | Date | Input | Result | Cause and notes |
| --- | --- | --- | --- | --- | --- |
| BBTools `stats.sh`, `bbmap.sh` | 40.05 | 2026-10-20 | *M. genitalium* G37 FHR genome (as in [More tools](#more-tools-2026-10-22)) | silent wrong output | `stats.sh` (which BUSCO runs for assembly statistics) reports 2 contigs and 581,581 bp instead of 1 and 580,076: the header is counted as a contig. A non-ASCII comment gives an `AssertionError`. The `bbmap.sh` index gains an extra `null` scaffold |
| Jellyfish `jellyfish count` | 2.3.1 (Bioconda `kmer-jellyfish`) | 2026-10-30 | random 2 kb sequence with one leading `;` line | fails | `terminate called after throwing an instance of 'std::runtime_error' what(): Unsupported format`, exit 134. When the commented file is not the first input, it exits 0 and the database is missing k-mers (empty in the test). Same parser as the MUMmer4 query failure |
| pyteomics `fasta.read` / `fasta.FASTA` | 5.0.2 | 2026-11-06 | FHP-headed protein FASTA and PEFF files (fair-bioheaders 0.9.0) | silent wrong output | The sequential reader treats the leading `;` lines as a title, so the first protein gets the description `~schema: …`. The indexed readers (`IndexedFASTA`) are correct. `peff.IndexedPEFF` reads an FHP block placed after the `# PEFF` header lines unchanged, and rejects a file whose first line is not `# PEFF` (`Not a PEFF File`) |
| Comet | 2026.01 rev. 1 (Bioconda `comet-ms`) | 2026-11-06 | the same files, 4 synthetic spectra | works unchanged | Skips everything before the first `>`. With `peff_format = 0` and `2` the hits match the control for every placement of the FHP block |
| BRAKER `braker.pl` | 3.0.8 (`teambraker/braker3` image) | 2026-11-14 | BRAKER's example genome (last 1 Mb of *A. thaliana* TAIR10 Chr5, 8 contigs, soft-masked) with an FHR header (fair-bioheaders 0.11.0), 5,733 example proteins | fails | The run stops in GeneMark-ES. `braker.pl` copies the `;~` lines into its working genome and, in parallel mode, the header chunk from `splitMfasta.pl` becomes a hidden `.fa` file that is skipped |
| GeneMark-ES `probuild`, `reformat_gff.pl` | 4.72 (in the BRAKER image) | 2026-11-14 | same | fails | The `;~` lines become a 482 bp contig `>1_dna`, then `error, unexpected format found: >1_dna` |
| ProtHint `proteins_from_gtf.pl`, `nucseq_for_selected_genes.pl` | 2.6.0 (in the BRAKER image) | 2026-11-14 | same | fails | `error, fasta record without definition line found` |
| TSEBRA | in the BRAKER 3.0.8 image | 2026-11-14 | same | works unchanged | Identical to the control |
| miniprot | 0.12 | 2026-11-14 | same | works unchanged | Identical to the control |

In the same BRAKER test, AUGUSTUS 3.5.0 failed (`Found bad character ':'`) and AUGUSTUS master
997c10c, which has the fix later released in 3.6.0, gave outputs byte-identical to the control
(286 genes) when the GeneMark and ProtHint outputs were supplied. AUGUSTUS's
`scripts/getAnnoFastaFromJoingenes.py` fails with Biopython 1.88 (`SeqIO.parse(..., "fasta")`) but not with the image's Biopython 1.78. samtools 1.13 `faidx`
could not index the file; region reads with a `.fai` from `bioheaders faidx` matched the control.
BUSCO 6.1.0 failed in its miniprot, MetaEuk and AUGUSTUS modes (Biopython `fasta`). Stripping the
header with `bioheaders strip` before BRAKER gave exactly the control result.

## Annotation pipelines (2026-11-16)

Eukaryotic annotation pipelines on the BRAKER test genome above (plain and FHR-headed) with the
5,733 example proteins. Each output was compared with the control run. Scripts:
[scripts/tool_survey/annotation-2026-11-16/](../scripts/tool_survey/annotation-2026-11-16/README.md).

| Tool | Version | Result | vs control | Cause and notes |
| --- | --- | --- | --- | --- |
| funannotate `clean`, `sort`, `mask` | 1.8.17 | works | identical (the header is dropped) | |
| funannotate `predict` | 1.8.17 | fails | 254 vs 269 genes | DIAMOND 2.2.8 fails first, then the BUSCO2 `_check_nucleotide` check and tbl2asn; the SNAP step is silently empty. Running `clean`/`sort` first removes the header |
| DIAMOND | 2.2.8; 2.2.9 | 2.2.8 fails; 2.2.9 works | 2.2.9 identical | Fixed in 2.2.9 (bbuchfink/diamond#992) |
| SNAP (`zoeReadFastaFile`) | 2017_03_01 | silent wrong output | 0 vs 262 predictions | Exit 0 with no predictions |
| tbl2asn | 25.7 | fails | — | |
| Helixer | 0.3.7 | fails | — | `KeyError: ';'` in the dustdas `read_fasta` (`fastahelper.py` lines 63-79) |
| Tiberius | 2.0.9 | works | identical | |
| EVidenceModeler | 2.1.0 | works | identical with `PERL_HASH_SEED=0` | |
| PASA | 2.5.3 | fails | identical with a `.fai` from `bioheaders faidx` | Stops at `samtools faidx` |
| MAKER | 3.01.04 | works | identical (IDs vary between any two runs) | |
| gffread | 0.12.9; master with gclib master | 0.12.9 fails; master works | master identical | gpertea/gclib#15 is in no gffread release yet |
| gffcompare | 0.12.10 and master | fails | — | gffcompare builds against its own copy of gclib, which does not have gclib#15 |
| Liftoff with pyfaidx 0.9.2.2 | 1.6.3 | works | identical in all four FHR/plain combinations | |

## Transcriptome tools with FHT headers (2026-11-20)

Ensembl 116 *S. cerevisiae* R64-1-1 `cdna.all` (6,612 transcripts, 8,772,368 bp) as downloaded
(control), with one added `;` line (`semi`), and with an FHT header written and verified by
`bioheaders combine` (fair-bioheaders 0.13.1, FHT schema 1.0). Paired reads (195,522 pairs) were
simulated with wgsim. Every output file was compared with the control run; quantification tables
were compared by transcript. Scripts and per-step exit codes:
[scripts/tool_survey/fht-2026-11-20/](../scripts/tool_survey/fht-2026-11-20/README.md).

| Tool | Version | one `;` line | FHT header | Cause and notes |
| --- | --- | --- | --- | --- |
| Trinity `TrinityStats.pl` | 2.15.2; master 815ce3f | silent wrong output | silent wrong output | `PerlLib/Fasta_reader.pm` lines 45-62: 6,613 instead of 6,612 transcripts, 882 bp more, and the isoform section dropped. Fixed in Trinity 2.16.4 (trinityrnaseq/trinityrnaseq#1485) |
| Trinity `get_Trinity_gene_to_trans_map.pl` | 2.15.2 | works | works | |
| Trinity `align_and_estimate_abundance.pl --prep_reference` | 2.15.2 | fails | fails | bowtie2-build (`ref_read.h` lines 164-168) and salmon 2.x |
| TransDecoder | 5.7.1 | fails | silent wrong output | A fake 880-aa ORF from the header (`PerlLib/Fasta_reader.pm`) |
| TransDecoder | 7.0.0 | works | works | |
| PyTransDecoder | 0.4.1 | works | works | |
| salmon (Rust) | 2.12.0 | fails | fails | `crates/salmon-index/src/lib.rs` lines 890-915, through needletail |
| salmon | 1.10.3 | works | works | |
| Corset | 1.09 | works | works | |
| kallisto | 0.52.0 | works | works | |
| RSEM `rsem-prepare-reference` | 1.3.3 | fails | fails | `synthesisRef.cpp` lines 175-176, with a misleading message |
| rnaQUAST | 2.3.2 | works | works | |
| BUSCO `-m transcriptome` | 6.1.0 | fails | fails | `busco/analysis/Analysis.py` line 54 (Biopython `fasta`); `fasta-pearson` at lines 54 and 124 gives identical results |
| gffread | 0.12.9; master 05462cd | 0.12.9 fails; master works | 0.12.9 fails; master works | gclib |
| CD-HIT `cd-hit-est` | 4.8.1 | works | works | |
| seqkit | 2.14.0 | fails (`stats` exits 0) | fails (`stats` exits 0) | Fixed on seqkit master (shenwei356/bio#12) |
| EvidentialGene `tr2aacds4.pl` | 23jul15 | works | fails | `scripts/cdna_bestorf.pl` lines 255 and 267: the header becomes a record named `none` |

## Round 8 (2026-11-27)

Assembly, comparison, typing, polishing and phylogeny tools. Inputs: *E. coli* K-12 MG1655
(GCF_000005845.2), *E. coli* O157:H7 Sakai (GCF_000008865.2) and *Shigella flexneri* 2a 301
(GCF_000006925.2) from NCBI RefSeq, each as downloaded (control), with one `;` line, and with an
FHR header written by `bioheaders combine` (fair-bioheaders 0.14.0; 20 `;~` lines); gzip copies
of each. A simulated assembly made from MG1655 by
[`sim.py`](../scripts/tool_survey/round8/sim.py) (12 contigs plus a 60 kb near-duplicate
haplotig, 20x HiFi reads, 30x paired short reads and 200,000 Hi-C pairs, seed 42) served the
assembly tools, and an alignment of the 21 16S rRNA genes of the three genomes (Barrnap, then
MUSCLE) the phylogeny tools. Scripts:
[scripts/tool_survey/round8/](../scripts/tool_survey/round8/README.md).

| Tool | Version | Operation | Result | Cause and notes |
| --- | --- | --- | --- | --- |
| gfastats | 1.3.11 | `gfastats contigs.fa` | silent wrong output | Exit 0 with `# scaffolds: 0`, total length 0 (control: 13 scaffolds, 4,701,652 bp) |
| MUMmer 3.23 | 3.23 | `mummer` (headed reference); `nucmer` (headed query) | silent wrong output | The header is read as sequence: `mummer` reports every reference position 687 bp higher, and `nucmer` reports 726 alignment blocks instead of 568 with shifted query positions. A headed nucmer reference is read correctly |
| dRep | 4.0.3 (skani 0.4.0) | `dRep dereplicate` | silent wrong output | With some genomes headed, skani skips them and dRep clusters each skipped genome on its own with no warning; with all genomes headed it stops with `FileNotFoundError` for skani's output. dRep 4.0.4 reports genomes that skani skipped and no longer counts `;` lines in its length and N50 |
| skani | 0.4.0 | `skani dist`, `skani triangle` | exit-0 failure | `... is not a valid fasta/fastq file; skipping.` When other inputs remain, the headed genome is left out and the exit status is 0; when none remain, `No reference sketches/genomes or query sketches/genomes found` |
| fastANI | 1.34 | `fastANI -q -r` | works unchanged | ANI 97.8563, 1,398 of 1,547 fragments, as for the control |
| pyani | 0.2.13.1 | `average_nucleotide_identity.py -m ANIm`, `-m ANIb` | fails | Biopython `fasta`: `This FASTA file contains comments at the beginning of the file` |
| GTDB-Tk | 2.8.0 | Prodigal stage of `identify` ([`gtdb_prod.py`](../scripts/tool_survey/round8/gtdb_prod.py), no reference data) | fails | Its own FASTA reader (`biolib_lite`) rejects the file; with `--force` it exits 0 and leaves the genome out (log not kept) |
| CheckM | 1.4.0 | genome input | fails | Log not kept |
| CheckM2 | 1.1.0 | `predict` with the 1.7 GB database | works unchanged | Retest of the 2026-10-28 reader result: `quality_report.tsv` identical to the control (log not kept) |
| abricate | 1.4.0 (any2fasta 0.8.1) | `abricate x.fa` | fails | `ERROR: Unfamilar format with first line: ;~schema: ...` (any2fasta) |
| mlst | 2.35.0 (any2fasta 0.8.1) | `mlst x.fa` | fails | `ERRPR: COMMAND FAILED: any2fasta ...`, same any2fasta message |
| RagTag | 2.1.1 | `ragtag.py scaffold` | exit-0 failure | A headed query: `OSError: error when opening file` from pysam `FastaFile` (htslib), no scaffolds written, exit 0. A headed reference works. `correct`, `patch`, `merge`, `splitasm`, `asmstats` and `agp2fa` behave the same with a headed query (checked 2026-11-30) |
| YaHS | 1.2.2 | `yahs contigs.fa hic.bed` | fails | Needs a `.fai`, which `samtools faidx` cannot build for the file. With a `.fai` that skips the header, AGP and FASTA are byte-identical to the control |
| purge_dups | 1.2.6 | `pbcstat`, `calcuts`, `split_fa`, `purge_dups`, `get_seqs` | works unchanged | `purged.fa` and `hap.fa` identical |
| Inspector | 1.3.1 | assembly evaluation | works unchanged | Log not kept |
| assembly-stats | 1.0.1 | `assembly-stats contigs.fa` | fails | `Input file type not recognised as fasta or fastq.  Aborting` |
| Racon | 1.5.0 | polishing | fails | bioparser, its FASTA parser library (log not kept) |
| Polypolish | 0.7.1 | polishing | fails | Log not kept |
| Pilon | 1.24 | polishing | fails | Bundles an htsjdk older than 6.0.0 (log not kept) |
| kb-python | 0.31.0 | — | exit-0 failure | ngs-tools FASTA reader (log not kept) |
| FastTree | 2.2.0 | `FastTree -nt aln.fa` | fails | `Error parsing header line:;~schema: ...` |
| trimAl | 1.5.1 | `trimal -in aln.fa` | fails | `ERROR: Alignment not loaded: ... Check the file's content.` |
| ClipKIT | 2.14.0 (also 2.16) | `clipkit aln.fa` | exit-0 failure | `Format type could not be read.`, exit 0 (Biopython `fasta`) |
| MashMap | 3.1.3 | `mashmap -r -q` | fails | `unknown file format given to seqiter` |
| wfmash | 0.24.1 | `wfmash ref.fa query.fa` | fails | Needs a `.fai`, which `samtools faidx` cannot build for the file. With a `.fai` that skips the header the alignments match the control within run-to-run variation |
| LASTZ | 1.04.60 | `lastz ref.fa query.fa` | fails | `FAILURE: bad fasta character in ... (semicolon ";")` |

Retested in this round with the same results as before: sourmash 4.9.4 (screed), Picard 3.5.0
(htsjdk before 6.0.0), MUSCLE 5.3, RAxML-NG 2.0.4 and IQ-TREE 3.1.4 fail; CheckM2 works. Rows marked
"log not kept" record the result of a run whose log was not kept; the other rows were checked
against the saved logs and outputs.

## Comment markers: `;`, `#` or none

Is `;` the right marker, or would another convention be better supported? On
2026-10-15 the FASTA tests above were rerun three times on the same file, changing
only the lines before the first `>`: the FHR `;~` lines, the same lines starting
with `#~`, and the same lines with no marker. The tools were the versions listed
under [Environment](#environment). There were 29 tests across 22 tools;
UCSC faToTwoBit and the JBrowse CLI gave no result for any variant and are left
out. `scripts/tool_survey/make_marker_variants.py` writes the variants.

| Result | `;` | `#` | no marker |
| --- | --- | --- | --- |
| Works | 11 | 11 | 10 |
| Fails | 18 | 18 | 19 |

- `;` and `#` gave the same result in every test, with the same errors
  (htslib names the character: `unexpected ";"` or `unexpected "#"`).
- The tools that work ignore everything before the first `>`: `samtools dict`,
  pysam `FastxFile`, seqtk, BWA, minimap2, kallisto, bioawk, MAFFT and Biopython
  `fasta-pearson`. None of them copies the header lines into its output, and all
  of them also accept the unmarked lines.
- BLAST's `makeblastdb` is the one tool that recognises comment markers. It
  accepts `;` and `#` lines, but for the unmarked file it warns that the input
  "does NOT appear to be FASTA" and creates no database.
- The tools that fail, fail on all three variants. Some reject any first line
  that is not `>` (samtools faidx, UCSC faSize, Bowtie2); others read the leading
  lines as sequence and then fail on inconsistent line lengths (gffread,
  pyfaidx, AGAT/BioPerl).

On 2026-10-18 the same comparison was run for the 13 parsers added to the FASTA table
(versions in `scripts/tool_survey/environment-extra.yml`; 13 tests across 13 tools,
results in `scripts/tool_survey/results/results-extra.tsv`):

| Result (2026-10-18 additions) | `;` | `#` | no marker |
| --- | --- | --- | --- |
| Works | 3 | 2 | 2 |
| Misreads (silent) | 0 | 1 | 0 |
| Fails | 10 | 10 | 11 |

- Bioconductor Biostrings accepts the `;` lines and rejects `#` and unmarked lines, so
  it implements the Pearson comment form.
- `#` is already meaningful to some formats: EMBOSS detects GDE and silently merges the
  header and every record into one sequence, and IQ-TREE expects NEXUS.
- MMseqs2 and CD-HIT skip anything before the first `>`.

The [2026-10-22 tools](#more-tools-2026-10-22) give the same picture (13 tests across 10 tools,
counting the plain-file runs and leaving out the two header-aware `.fai` runs):

| Result (2026-10-22 additions) | `;` | `#` | no marker |
| --- | --- | --- | --- |
| Works | 9 | 7 | 7 |
| Misreads (silent) | 1 | 1 | 1 |
| Fails | 3 | 5 | 5 |

- Biostrings again accepts `;` and rejects `#` and unmarked lines, in both
  `readDNAStringSet()` and `fasta.index()`.
- seqinr, ape, Kraken2 and BWA-MEM2 skip anything before the first `>`.
- The JBrowse unindexed parser misreads all three variants; JBrowse `add-assembly`
  (htslib), Bakta (Biopython) and VEP (htslib) reject all three.

The [round-5 tools](#more-tools-round-5-2026-10-28) (23 tests across 12 tools, counting the
plain-file runs):

| Result (round-5 additions) | `;` | `#` | no marker |
| --- | --- | --- | --- |
| Works | 12 | 13 | 12 |
| Misreads (silent) | 0 | 0 | 0 |
| Fails | 11 | 10 | 11 |

- Prodigal, pyrodigal, tRNAscan-SE, MMseqs2, CD-HIT and CheckM2's reader skip anything
  before the first `>`; MUMmer4, Barrnap, Exonerate, Clustal Omega, RAxML-NG and
  eggNOG-mapper's DIAMOND mode reject all three variants.
- eggNOG-mapper's own reader (`iter_fasta_seqs`) is the first tool seen that accepts `#`
  lines and rejects `;` lines: it skips lines starting with `#` anywhere, a convention of
  its own rather than a FASTA comment form.

So no competing marker would gain support: most tools are either lenient about text
before the first record or strict. Of the three that tell marked lines apart, makeblastdb
and Biostrings accept `;`, and only eggNOG-mapper's own reader prefers `#`. `;` keeps the advantage of being the
documented FASTA comment form (Pearson and Lipman), it is the form Biostrings
recognises, and unlike `#` it does not collide with GDE or NEXUS.

## Inventory of FASTA readers (all rounds)

One row per tool or library, as a user would name it, across every survey round. A tool tested in
several rounds is listed once, under the round where it was first tested; later retests are noted.
When a tool's commands behave differently, the worst default path decides its result and the notes
say which paths work (samtools, for example, fails because `faidx` cannot index the file, even
though `samtools dict` works). Libraries that turned out to cause another tool's failure (htslib,
htsjdk, gclib, BioPerl, screed, needletail, any2fasta, bioparser, coraxlib) are not counted as
extra tools. GFA and GFF3 tools are listed in their own sections above; none of them failed.

Results:

- **works unchanged**: exit 0 and output identical to the plain control, in the version tested.
  Biopython is counted here because its documented `fasta-pearson` format reads the file; its
  default `fasta` reader fails.
- **fails**: non-zero exit, a crash, or an error before any output.
- **exit-0 failure**: an error is printed or no data is written, but the exit status is 0.
- **silent wrong output**: exit 0 with output that differs from the control (for example the
  header read as an extra sequence).

Upstream status (failing tools only): **Accepted** means the project merged, released or committed
to a fix (the cell says which); **Open** means an issue or PR is waiting; **Declined** means the
project said no; **Via htslib faidx** marks tools that fail only because htslib faidx cannot
index the file; *Not contacted* means no report has been made. "via" names the library that was
contacted when the tool fails inside it. Status checked against GitHub, GitLab and the release
pages on 2026-11-30.

| Tool | Version tested | Tested | Result | Upstream status | Notes |
| --- | --- | --- | --- | --- | --- |
| samtools | 1.24 | [2026-10-08](#fasta) | fails | **Via htslib faidx** ([samtools/htslib#2106](https://github.com/samtools/htslib/pull/2106)) | `samtools faidx`: index build fails on a leading `;`; region reads with a prebuilt `.fai` that skips the header work. `samtools dict` works. Also failed in the BRAKER test (1.13) |
| bedtools getfasta | 2.31.1 | [2026-10-08](#fasta) | fails | **Via htslib faidx** ([samtools/htslib#2106](https://github.com/samtools/htslib/pull/2106)) | htslib faidx error. The GFF3 operations work |
| pysam | 0.24.0 | [2026-10-08](#fasta) | fails | **Via htslib faidx** ([samtools/htslib#2106](https://github.com/samtools/htslib/pull/2106)) | `FastaFile` fails (htslib faidx); `FastxFile` works |
| seqkit | 2.14.0 | [2026-10-08](#fasta) | fails | **Accepted** via [shenwei356/bio#12](https://github.com/shenwei356/bio/pull/12): merged 2026-10-18, in bio v0.16.1, which seqkit master uses; no SeqKit release since 2.14.0 | `stats` prints an error and exits 0; `seq`, `grep`, `faidx` exit non-zero. Same in the FHT survey |
| seqtk | 1.5-r133 | [2026-10-08](#fasta) | works unchanged | — | kseq |
| bioawk | 1.0 | [2026-10-08](#fasta) | works unchanged | — | kseq |
| pyfaidx | 0.9.0.4 | [2026-10-08](#fasta) | fails | **Accepted**: released in 0.9.1 ([mdshw5/pyfaidx#244](https://github.com/mdshw5/pyfaidx/pull/244)) | 0.9.0.4 also makes a silent `None` record from a single `;` line |
| Biopython `SeqIO` | 1.88 | [2026-10-08](#fasta) | works unchanged | — Default reader not changed ([biopython/biopython#5375](https://github.com/biopython/biopython/issues/5375)) | `fasta-pearson` works; the default `fasta` raises from 1.87 |
| BWA | 0.7.19-r1273 | [2026-10-08](#fasta) | works unchanged | — | Retested 2026-10-22 |
| minimap2 | 2.31-r1302 | [2026-10-08](#fasta) | works unchanged | — | |
| bowtie2 | 2.5.5 | [2026-10-08](#fasta) | fails | **Accepted**: merged 2026-12-01 ([BenLangmead/bowtie2#534](https://github.com/BenLangmead/bowtie2/pull/534)); not released yet (latest release 2.5.5, 2026-02-17, checked 2026-12-09) | Also stops Trinity's RSEM route in the FHT survey |
| HISAT2 | 2.2.3 | [2026-10-08](#fasta) | fails | **Open** ([DaehwanKimLab/hisat2#476](https://github.com/DaehwanKimLab/hisat2/pull/476)) | |
| STAR | 2.7.11b | [2026-10-08](#fasta) | fails | **Open** ([alexdobin/STAR#2709](https://github.com/alexdobin/STAR/issues/2709)) | |
| salmon | 2.8.0 | [2026-10-08](#fasta) | fails | **Declined** 2026-12-08 ([COMBINE-lab/salmon#1380](https://github.com/COMBINE-lab/salmon/pull/1380) closed; the parser library declined too, [onecodex/needletail#122](https://github.com/onecodex/needletail/pull/122)) | 2.12.0 also fails; salmon 1.10.3 (the C++ line) works (FHT survey). From salmon 2.13.0 (2026-12-09) a leading `;` block is refused with a clear error that suggests `grep -v '^;'`, and a `;` line after a record is an error that names the record (salmon before 2.13.0 turned it into sequence without a message), so headed FASTA still has to be stripped first ([COMBINE-lab/salmon#1394](https://github.com/COMBINE-lab/salmon/pull/1394)) |
| kallisto | 0.52.0 | [2026-10-08](#fasta) | works unchanged | — | Also identical in the FHT survey |
| BLAST+ `makeblastdb` | 2.17.0+ | [2026-10-08](#fasta) | works unchanged | — | Skips `;` lines anywhere |
| Picard | 3.5.0 | [2026-10-08](#fasta) | fails | **Accepted** via htsjdk: released in htsjdk 6.0.0 ([samtools/htsjdk#1922](https://github.com/samtools/htsjdk/pull/1922)) | No Picard or GATK release uses htsjdk 6.0.0 yet (Picard 3.5.0, GATK 4.7.0.0). Retested 2026-11-27 |
| UCSC `faToTwoBit`, `faSize` | 482 | [2026-10-08](#fasta) | fails | **Declined** ([ucscGenomeBrowser/kent#105](https://github.com/ucscGenomeBrowser/kent/pull/105)) | |
| pyfastx | 2.3.1 | [2026-10-08](#fasta) | fails | **Open** ([lmdu/pyfastx#99](https://github.com/lmdu/pyfastx/pull/99)) | |
| MAFFT | 7.526 | [2026-10-08](#fasta) | works unchanged | — | |
| gffread | 0.12.9 | [2026-10-08](#fasta) | fails | **Accepted** via gclib: merged ([gpertea/gclib#15](https://github.com/gpertea/gclib/pull/15)); no gffread release since 0.12.9 | `-g` fails; gffread master with gclib master works (2026-11-16). The GFF3 operations work |
| AGAT | 1.7.0 | [2026-10-08](#fasta) | fails | **Accepted** via BioPerl: merged ([bioperl/bioperl-live#410](https://github.com/bioperl/bioperl-live/pull/410)); no CPAN release since 1.7.8 | Genome input through `Bio::DB::Fasta`. The GFF3 tools work |
| JBrowse 2 (CLI, `@gmod/indexedfasta`) | CLI 4.3.0; indexedfasta 5.0.13 | [2026-10-08](#fasta) | silent wrong output | **Accepted**: released in `@gmod/indexedfasta` 5.0.14; the jbrowse-components fix is in the 5.0.0 betas only ([GMOD/jbrowse-components#5638](https://github.com/GMOD/jbrowse-components/issues/5638)) | The unindexed adapter shows the header as an extra sequence (2026-10-22). `add-assembly` needs a `.fai`; indexed reads work with one that skips the header |
| Bioconductor Biostrings | 2.80.2 | [2026-10-18](#fasta) | works unchanged | — | Skips leading `;` lines, rejects `#` or unmarked lines |
| scikit-bio | 0.7.4 | [2026-10-18](#fasta) | fails | **Open** ([scikit-bio/scikit-bio#2644](https://github.com/scikit-bio/scikit-bio/issues/2644)) | |
| noodles-fasta | 0.68.0 | [2026-10-18](#fasta) | fails | **Declined** ([zaeleus/noodles#439](https://github.com/zaeleus/noodles/pull/439)) | |
| rust-bio | 4.2.2 | [2026-10-18](#fasta) | fails | **Accepted**: merged 2026-11-26 ([rust-bio/rust-bio#722](https://github.com/rust-bio/rust-bio/pull/722)); no release since 4.2.2 | |
| FASTX.jl | 2.2.0 | [2026-10-18](#fasta) | fails | **Accepted**: merged 2026-10-18 ([BioJulia/FASTX.jl#132](https://github.com/BioJulia/FASTX.jl/pull/132)); no release since 2.2.0 | |
| HMMER / Easel | HMMER 3.4 | [2026-10-18](#fasta) | fails | **Accepted**: reimplemented on Easel `develop` by the maintainer ([76c3bab](https://github.com/EddyRivasLab/easel/commit/76c3bab584c591456144576d4b67eb21a04dfdb2), 2026-11-30; from [EddyRivasLab/easel#84](https://github.com/EddyRivasLab/easel/pull/84)); no HMMER release since 3.4 | Also the cause of the Barrnap 0.9 failure (2026-10-28) |
| EMBOSS `seqret` | 6.6.0 | [2026-10-18](#fasta) | fails | *Not contacted* | With `#` lines it is silent wrong output (GDE) |
| MMseqs2 | 18.8cc5c | [2026-10-18](#fasta) | works unchanged | — | Retested 2026-10-28 with genome and FHP protein input |
| DIAMOND | 2.2.8 | [2026-10-18](#fasta) | fails | **Accepted**: released in 2.2.9 (2026-11-15) ([bbuchfink/diamond#992](https://github.com/bbuchfink/diamond/issues/992)) | 2.2.9 checked 2026-11-16: identical to the plain file |
| CD-HIT | 4.8.1 | [2026-10-18](#fasta) | works unchanged | — | Retested 2026-10-28 and 2026-11-20 |
| Clustal Omega | 1.2.4 | [2026-10-18](#fasta) | fails | *Not contacted* | No public upstream repository |
| MUSCLE | 5.3 | [2026-10-18](#fasta) | fails | **Declined** ([rcedgar/muscle#112](https://github.com/rcedgar/muscle/issues/112)) | Retested 2026-11-27 |
| IQ-TREE | 3.1.4 | [2026-10-18](#fasta) | fails | **Accepted**: merged 2026-11-02 ([iqtree/iqtree3#235](https://github.com/iqtree/iqtree3/pull/235)); no release since 3.1.4 | Retested 2026-11-27 |
| QUAST | 5.3.0 | [2026-10-19](#annotation-and-assembly-tools) | silent wrong output | **Accepted**: fixed on master 2026-11-20 ([9d9a86e](https://github.com/ablab/quast/commit/9d9a86e382a596c73908996049ced503cad6afb3), [ablab/quast#300](https://github.com/ablab/quast/issues/300)); no release since 5.3.0 | Header counted as an extra contig |
| AUGUSTUS | 3.5.0 | [2026-10-19](#annotation-and-assembly-tools) | fails | **Accepted**: released in 3.6.0 (2026-11-27) ([Gaius-Augustus/Augustus#452](https://github.com/Gaius-Augustus/Augustus/issues/452)) | A `;` line without punctuation was read as an extra sequence |
| Liftoff | 1.6.3 | [2026-10-19](#annotation-and-assembly-tools) | fails | **Accepted** via pyfaidx: released in 0.9.1 ([mdshw5/pyfaidx#244](https://github.com/mdshw5/pyfaidx/pull/244)) | Works with pyfaidx 0.9.1 and later (rechecked with 0.9.2.2 on 2026-11-16) |
| gffcompare | 0.12.10 | [2026-10-19](#annotation-and-assembly-tools) | fails | *Not contacted* | gffcompare builds against its own copy of gclib, which does not have gpertea/gclib#15; master also fails (2026-11-16) |
| Mash | 2.3 | [2026-10-19](#annotation-and-assembly-tools) | works unchanged | — | A raw `@` in a header value (not R11) is misread |
| sourmash | 4.9.4 | [2026-10-19](#annotation-and-assembly-tools) | fails | **Open** via screed ([dib-lab/screed#123](https://github.com/dib-lab/screed/issues/123)) | Retested 2026-11-27 |
| seqfu | 1.30.3 | [2026-10-19](#annotation-and-assembly-tools) | works unchanged | — | A raw `@` in a header value (not R11) gives an exit-0 failure |
| TransDecoder | 6.0.0 | [2026-10-19](#annotation-and-assembly-tools) | silent wrong output | **Accepted**: released in 7.0.0 ([TransDecoder/TransDecoder#213](https://github.com/TransDecoder/TransDecoder/issues/213)) | ORFs predicted on the header text. 5.7.1 also misreads; 7.0.0 works (FHT survey) |
| Prokka | 1.15.6 | [2026-10-19](#annotation-and-assembly-tools) | fails | **Accepted** via BioPerl: merged ([bioperl/bioperl-live#410](https://github.com/bioperl/bioperl-live/pull/410)); no CPAN release since 1.7.8 | |
| BUSCO | 6.1.0 | [2026-10-19](#annotation-and-assembly-tools) | fails | **Open** ([ezlab/busco work item 864](https://gitlab.com/ezlab/busco/-/work_items/864)) | Genome and transcriptome modes (Biopython `fasta`) |
| compleasm | 0.2.10 | [2026-10-19](#annotation-and-assembly-tools) | works unchanged | — | |
| RepeatModeler | 2.0.9 | [2026-10-19](#annotation-and-assembly-tools) | works unchanged | — | |
| RepeatMasker | 4.1.2.p1 | [2026-10-19](#annotation-and-assembly-tools) | works unchanged | — | One warning per header line |
| meryl | 1.4.2 | [2026-10-19](#annotation-and-assembly-tools) | fails | **Open** ([marbl/meryl#58](https://github.com/marbl/meryl/issues/58)) | Segmentation fault |
| Merqury | 1.4.1 | [2026-10-19](#annotation-and-assembly-tools) | exit-0 failure | **Open** ([marbl/merqury#182](https://github.com/marbl/merqury/issues/182)) | No QV or completeness written |
| seqinr | 4.2.44 | [2026-10-22](#more-tools-2026-10-22) | works unchanged | — | |
| ape | 5.8.1 | [2026-10-22](#more-tools-2026-10-22) | works unchanged | — | A raw `>` in a header value (not R11) is misread |
| Bakta | 1.12.2 | [2026-10-22](#more-tools-2026-10-22) | fails | **Open** ([oschwengers/bakta#458](https://github.com/oschwengers/bakta/issues/458)) | |
| Kraken2 | 2.17.2 | [2026-10-22](#more-tools-2026-10-22) | works unchanged | — | |
| BWA-MEM2 | 2.3 | [2026-10-22](#more-tools-2026-10-22) | works unchanged | — | |
| Ensembl VEP | 116.3 | [2026-10-22](#more-tools-2026-10-22) | fails | **Open** ([Ensembl/Bio-DB-HTS#113](https://github.com/Ensembl/Bio-DB-HTS/issues/113): the crash on a FASTA that cannot be indexed) | Works with a `.fai` that skips the header |
| Prodigal | 2.6.3 | [2026-10-28](#more-tools-round-5-2026-10-28) | works unchanged | — | |
| pyrodigal | 3.7.1 | [2026-10-28](#more-tools-round-5-2026-10-28) | works unchanged | — | The README's Biopython pattern fails (Biopython's default reader) |
| Barrnap | 1.10.6; 0.9 | [2026-10-28](#more-tools-round-5-2026-10-28) | fails | **Open** via any2fasta ([tseemann/any2fasta#43](https://github.com/tseemann/any2fasta/issues/43)) | Barrnap 0.9 fails in Easel, now fixed on Easel `develop` |
| tRNAscan-SE | 2.0.13 | [2026-10-28](#more-tools-round-5-2026-10-28) | works unchanged | — | |
| MUMmer4 | 4.0.1 | [2026-10-28](#more-tools-round-5-2026-10-28) | fails | **Open** ([mummer4/mummer#240](https://github.com/mummer4/mummer/issues/240)) | `nucmer` aborts |
| Exonerate | 2.4.0 | [2026-10-28](#more-tools-round-5-2026-10-28) | fails | **Open** ([nathanweeks/exonerate#39](https://github.com/nathanweeks/exonerate/issues/39), PR [#40](https://github.com/nathanweeks/exonerate/pull/40)) | |
| RAxML-NG | 2.0.3 | [2026-10-28](#more-tools-round-5-2026-10-28) | fails | *Not contacted* | coraxlib reader. 2.0.4 also fails (2026-11-27) |
| eggNOG-mapper | 2.1.12 | [2026-10-28](#more-tools-round-5-2026-10-28) | fails | **Open** ([eggnogdb/eggnog-mapper#621](https://github.com/eggnogdb/eggnog-mapper/issues/621), PR [#622](https://github.com/eggnogdb/eggnog-mapper/pull/622)) | The default DIAMOND mode is fixed by DIAMOND 2.2.9; `-m mmseqs` works |
| CheckM2 | 1.1.0 | [2026-10-28](#more-tools-round-5-2026-10-28) | works unchanged | — | Genome reader; full prediction retested 2026-11-27 |
| InterProScan | 5.78-109.0; 6.0.3.0 | [2026-11-14](#more-tools-round-5-2026-10-28) | fails | **Accepted** for InterProScan 6: fix promised for the next release ([ebi-pf-team/interproscan6#366](https://github.com/ebi-pf-team/interproscan6/issues/366), open) | v5 stops (exit 999); v6 reads FHP input, but a `;` line switches off its residue check and `--nucleic` crashes |
| NCBI table2asn | 1.29.324 | [2026-11-10](#insdc-submission-validators-191-run-2026-11-10) | works unchanged | — | Header dropped |
| ddbj-validator | 1.0.94 | [2026-11-10](#insdc-submission-validators-191-run-2026-11-10) | fails | *Not contacted* | Beta tool |
| BBTools `stats.sh` | 40.05 | [2026-10-20](#single-tool-tests-2026-10-20-to-2026-11-14) | silent wrong output | **Open** ([bbushnell/BBTools#38](https://github.com/bbushnell/BBTools/issues/38)) | Header counted as an extra contig |
| Jellyfish | 2.3.1 | [2026-10-30](#single-tool-tests-2026-10-20-to-2026-11-14) | fails | **Open** ([gmarcais/Jellyfish#215](https://github.com/gmarcais/Jellyfish/issues/215)) | |
| pyteomics | 5.0.2 | [2026-11-06](#single-tool-tests-2026-10-20-to-2026-11-14) | silent wrong output | **Accepted**: merged 2026-11-20 ([levitsky/pyteomics#236](https://github.com/levitsky/pyteomics/pull/236)); no release since 5.0.2 | The sequential FASTA reader gives the first protein the header as its description |
| Comet | 2026.01 rev. 1 | [2026-11-06](#single-tool-tests-2026-10-20-to-2026-11-14) | works unchanged | — | |
| BRAKER | 3.0.8 | [2026-11-14](#single-tool-tests-2026-10-20-to-2026-11-14) | fails | **Accepted**: fixed in BRAKER4, released from v0.7.0-beta ([Gaius-Augustus/BRAKER#982](https://github.com/Gaius-Augustus/BRAKER/issues/982)) | BRAKER 3 is not changed |
| GeneMark-ES | 4.72 | [2026-11-14](#single-tool-tests-2026-10-20-to-2026-11-14) | fails | *Not contacted* | Closed source; BRAKER4 removes the lines before calling it |
| ProtHint | 2.6.0 | [2026-11-14](#single-tool-tests-2026-10-20-to-2026-11-14) | fails | **Open** ([gatech-genemark/ProtHint#64](https://github.com/gatech-genemark/ProtHint/pull/64), opened by the BRAKER maintainer) | |
| TSEBRA | BRAKER 3.0.8 image | [2026-11-14](#single-tool-tests-2026-10-20-to-2026-11-14) | works unchanged | — | |
| miniprot | 0.12 | [2026-11-14](#single-tool-tests-2026-10-20-to-2026-11-14) | works unchanged | — | |
| funannotate | 1.8.17 | [2026-11-16](#annotation-pipelines-2026-11-16) | fails | **Open** ([nextgenusfs/funannotate#1272](https://github.com/nextgenusfs/funannotate/issues/1272)) | `clean`, `sort` and `mask` work; `predict` fails |
| SNAP | 2017_03_01 | [2026-11-16](#annotation-pipelines-2026-11-16) | silent wrong output | **Accepted**: merged 2026-11-27 ([KorfLab/SNAP#26](https://github.com/KorfLab/SNAP/pull/26)); the project has no releases | Exit 0 with no predictions |
| tbl2asn | 25.7 | [2026-11-16](#annotation-pipelines-2026-11-16) | fails | *Not contacted* | Superseded by table2asn, which works |
| Helixer | 0.3.7 | [2026-11-16](#annotation-pipelines-2026-11-16) | fails | *Not contacted* | |
| Tiberius | 2.0.9 | [2026-11-16](#annotation-pipelines-2026-11-16) | works unchanged | — | |
| EVidenceModeler | 2.1.0 | [2026-11-16](#annotation-pipelines-2026-11-16) | works unchanged | — | |
| PASA | 2.5.3 | [2026-11-16](#annotation-pipelines-2026-11-16) | fails | **Via htslib faidx** ([samtools/htslib#2106](https://github.com/samtools/htslib/pull/2106)) | Stops at `samtools faidx`; identical with a `.fai` that skips the header |
| MAKER | 3.01.04 | [2026-11-16](#annotation-pipelines-2026-11-16) | works unchanged | — | |
| Trinity | 2.15.2 | [2026-11-20](#transcriptome-tools-with-fht-headers-2026-11-20) | silent wrong output | **Accepted**: released in 2.16.4 (2026-11-25) ([trinityrnaseq/trinityrnaseq#1485](https://github.com/trinityrnaseq/trinityrnaseq/pull/1485)) | `TrinityStats.pl` counts the header as a transcript |
| PyTransDecoder | 0.4.1 | [2026-11-20](#transcriptome-tools-with-fht-headers-2026-11-20) | works unchanged | — | |
| Corset | 1.09 | [2026-11-20](#transcriptome-tools-with-fht-headers-2026-11-20) | works unchanged | — | |
| RSEM | 1.3.3 | [2026-11-20](#transcriptome-tools-with-fht-headers-2026-11-20) | fails | **Open** ([deweylab/RSEM#243](https://github.com/deweylab/RSEM/pull/243)) | |
| rnaQUAST | 2.3.2 | [2026-11-20](#transcriptome-tools-with-fht-headers-2026-11-20) | works unchanged | — | |
| EvidentialGene `tr2aacds4` | 23jul15 | [2026-11-20](#transcriptome-tools-with-fht-headers-2026-11-20) | fails | **Declined** 2026-11-27 (reported on the project's discussion group; no issue tracker) | |
| gfastats | 1.3.11 | [2026-11-27](#round-8-2026-11-27) | silent wrong output | **Open** ([vgl-hub/gfastats#58](https://github.com/vgl-hub/gfastats/pull/58), [vgl-hub/gfalibs#15](https://github.com/vgl-hub/gfalibs/pull/15)) | Reports 0 scaffolds, exit 0 |
| MUMmer 3.23 | 3.23 | [2026-11-27](#round-8-2026-11-27) | silent wrong output | *Not contacted* | Superseded by MUMmer4. `mummer` shifts reference positions by the header length |
| dRep | 4.0.3 (skani 0.4.0) | [2026-11-27](#round-8-2026-11-27) | silent wrong output | **Accepted**: released in 4.0.4 (2026-11-30) ([MrOlm/drep#315](https://github.com/MrOlm/drep/issues/315), [#316](https://github.com/MrOlm/drep/pull/316)) | A genome skani skips was clustered on its own without a warning. 4.0.4 reports it; comparing headed genomes still needs skani |
| skani | 0.4.0 | [2026-11-27](#round-8-2026-11-27) | exit-0 failure | **Declined** 2026-12-02 ([bluenote-1577/skani#60](https://github.com/bluenote-1577/skani/issues/60), still open) | Skips headed files with a warning; exit 0 when other inputs remain |
| fastANI | 1.34 | [2026-11-27](#round-8-2026-11-27) | works unchanged | — | |
| pyani | 0.2.13.1 | [2026-11-27](#round-8-2026-11-27) | fails | *Not contacted* | Repository archived. Biopython `fasta` |
| GTDB-Tk | 2.8.0 | [2026-11-27](#round-8-2026-11-27) | fails | **Declined** 2026-12-21 ([Ecogenomics/GTDBTk#742](https://github.com/Ecogenomics/GTDBTk/issues/742)); the next release will warn when skani skips a genome | With `--force` it exits 0 and drops the genome |
| CheckM | 1.4.0 | [2026-11-27](#round-8-2026-11-27) | fails | *Not contacted* | |
| abricate | 1.4.0 | [2026-11-27](#round-8-2026-11-27) | fails | **Open** via any2fasta ([tseemann/any2fasta#43](https://github.com/tseemann/any2fasta/issues/43)) | |
| mlst | 2.35.0 | [2026-11-27](#round-8-2026-11-27) | fails | **Open** via any2fasta ([tseemann/any2fasta#43](https://github.com/tseemann/any2fasta/issues/43)) | |
| RagTag | 2.1.1 | [2026-11-27](#round-8-2026-11-27) | exit-0 failure | **Open** ([malonge/RagTag#215](https://github.com/malonge/RagTag/issues/215)) | A headed query fails in pysam `FastaFile` (htslib) but exits 0; a headed reference works |
| YaHS | 1.2.2 | [2026-11-27](#round-8-2026-11-27) | fails | **Via htslib faidx** ([samtools/htslib#2106](https://github.com/samtools/htslib/pull/2106)) | Needs a `.fai`; byte-identical output with one that skips the header |
| purge_dups | 1.2.6 | [2026-11-27](#round-8-2026-11-27) | works unchanged | — | |
| Inspector | 1.3.1 | [2026-11-27](#round-8-2026-11-27) | works unchanged | — | |
| assembly-stats | 1.0.1 | [2026-11-27](#round-8-2026-11-27) | fails | *Not contacted* | |
| Racon | 1.5.0 | [2026-11-27](#round-8-2026-11-27) | fails | *Not contacted* | bioparser |
| Polypolish | 0.7.1 | [2026-11-27](#round-8-2026-11-27) | fails | **Open** ([rrwick/Polypolish#38](https://github.com/rrwick/Polypolish/pull/38)) | |
| Pilon | 1.24 | [2026-11-27](#round-8-2026-11-27) | fails | *Not contacted* | Bundles an htsjdk older than 6.0.0 |
| kb-python | 0.31.0 | [2026-11-27](#round-8-2026-11-27) | exit-0 failure | **Open** ([pachterlab/kb_python#320](https://github.com/pachterlab/kb_python/pull/320)) | |
| FastTree | 2.2.0 | [2026-11-27](#round-8-2026-11-27) | fails | *Not contacted* | |
| trimAl | 1.5.1 | [2026-11-27](#round-8-2026-11-27) | fails | **Open** ([inab/trimal#131](https://github.com/inab/trimal/pull/131)) | |
| ClipKIT | 2.14.0 | [2026-11-27](#round-8-2026-11-27) | exit-0 failure | **Accepted**: released in 2.16.3 (2026-12-01) ([JLSteenwyk/ClipKIT#95](https://github.com/JLSteenwyk/ClipKIT/pull/95)); 2.17.0 (2026-12-02) also exits 1 when the input cannot be read ([#97](https://github.com/JLSteenwyk/ClipKIT/pull/97)) | Biopython `fasta` |
| MashMap | 3.1.3 | [2026-11-27](#round-8-2026-11-27) | fails | *Not contacted* | |
| wfmash | 0.24.1 | [2026-11-27](#round-8-2026-11-27) | fails | **Via htslib faidx** ([samtools/htslib#2106](https://github.com/samtools/htslib/pull/2106)) | Needs a `.fai`; works with one that skips the header |
| LASTZ | 1.04.60 | [2026-11-27](#round-8-2026-11-27) | fails | *Not contacted* | |

## Upstream support

This is the inventory of tool support for FAIR-bioHeaders headers. It records which tools work
with FHR headers as released and the changes proposed upstream so that the others do. Live status
is tracked in [#121](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/121).

### Tools that work today

These read FHR-headed files with results identical to the control file in the survey above. Biopython's
`fasta-blast` also skips the header, but in 1.85 to 1.88 it gives every record the first record's ID
(biopython/biopython#5377), so it is not listed.

**Caveat for kseq-based readers.** kseq starts a record at the first `>` or `@` character
anywhere, not only at the start of a line. If an FHR header line contains a raw `>` or `@`
(an email address, `length > 1000`), seqtk, bioawk and `samtools dict` read a bogus extra
record (checked 2026-10-18: `;~metadataAuthor: someone@example.org` gives a 0-length record
named `example.org`). BWA, minimap2 and pysam `FastxFile` use the same parser, and
BWA-MEM2, Kraken2 classification and R's ape (which starts a record at any `>`) behave the
same way (checked 2026-10-22), and so does MMseqs2 `createdb` (checked 2026-10-28). Rule R11 of
[FORMAT.md](FORMAT.md) therefore asks FASTA header writers to escape these characters in
double-quoted YAML (`\x40`, `\x3E`), which reads back as the same metadata; the toolkit's
`combine` does this from the release after 0.7.0, and `verify` warns on a raw `>` or `@`
(FAIR-bioHeaders-Specification#127).

| Format | Tools (surveyed version) |
| --- | --- |
| FASTA | BWA 0.7.19 (`index`, `mem`); minimap2 2.31; seqtk 1.5 (`seq`, `comp`); bioawk 1.0; kallisto 0.52.0; MAFFT 7.526; makeblastdb 2.17.0+; samtools 1.24 `dict`; pysam 0.24.0 `FastxFile`; Biopython 1.88 `SeqIO` format `fasta-pearson`; Bioconductor Biostrings 2.80.2 `readDNAStringSet`; MMseqs2 18.8cc5c `createdb`; CD-HIT 4.8.1 `cd-hit-est`; Mash 2.3 `sketch`; seqfu 1.30.3 `cat`; compleasm 0.2.10; RepeatModeler 2.0.9 `BuildDatabase`; RepeatMasker 4.1.2.p1 (with warnings); pyfaidx 0.9.1; Liftoff 1.6.3 (with pyfaidx 0.9.1 or later); Biostrings 2.80.2 `fasta.index`; seqinr 4.2.44 `read.fasta`; ape 5.8.1 `read.FASTA`, `read.dna`; BWA-MEM2 2.3 (`index`, `mem`); Kraken2 2.17.2 (`kraken2-build --add-to-library`, `--build`, `kraken2`); JBrowse CLI 4.3.0 `add-assembly`, `@gmod/indexedfasta` 5.0.13 `IndexedFasta` and Ensembl VEP 116.3 `--fasta` (each with a `.fai` written by pyfaidx 0.9.1); Prodigal 2.6.3; pyrodigal 3.7.1 (CLI, and the API with its bundled reader); tRNAscan-SE 2.0.13; MMseqs2 18.8cc5c `easy-cluster`, `easy-search` (FHP proteins); CD-HIT 4.8.1 `cd-hit` (FHP proteins); eggNOG-mapper 2.1.12 `-m mmseqs` (input step); CheckM2 1.1.0 (genome reader; `predict`, 2026-11-27); NCBI table2asn 1.29.324 (header dropped); Comet 2026.01 (FHP proteins and PEFF); TSEBRA and miniprot 0.12 (BRAKER test); Tiberius 2.0.9; EVidenceModeler 2.1.0; MAKER 3.01.04; funannotate 1.8.17 `clean`, `sort`, `mask`; DIAMOND 2.2.9; TransDecoder 7.0.0; PyTransDecoder 0.4.1; salmon 1.10.3; Corset 1.09; rnaQUAST 2.3.2; Trinity 2.15.2 `get_Trinity_gene_to_trans_map.pl` (FHT transcripts); fastANI 1.34; purge_dups 1.2.6; Inspector 1.3.1; PASA 2.5.3, YaHS 1.2.2 and wfmash 0.24.1 (each with a `.fai` that skips the header) |
| GFA | gfatools 0.4 (`view`, `stat`, `gfa2fa`); gfapy 1.2.3; odgi 0.9.4 (`build`, `stats`, `view`); vg 1.76.1 (`stats`, `convert`) |
| GFF3 | GenomeTools 1.6.5 (`gt gff3 -sort -tidy`, `gt gff3validator`); AGAT 1.7.0 GFF3 tools; gffread 0.12.9 (`-E`, `-T`, `-g -x`); gffutils 0.14; featureCounts 2.1.1; HTSeq 2.1.2 `htseq-count`; bedtools 2.31.1 (`intersect`, `sort`); bgzip and tabix 1.24; `@gmod/gff` 2.1.0; JBrowse CLI 4.3.0 (`add-track`, `text-index`); simple-gff3 1.0.1 (parse); NCBI table2asn 1.29.324; ENA gff3tools 5.5.1 (report mode) |

### FASTA tools: changes proposed upstream

Status as of 2026-11-30 (refreshed against upstream issues, PRs, tags, releases and registries on
2026-11-30), with the bowtie2, salmon and ClipKIT rows and the rows added at the end of the table
checked on 2026-12-09, and the rows for nextclade, vsearch, Kalign, BlobToolKit, pangolin, HyPhy and BUSCO checked on 2026-12-17, and the rows for skani, GTDB-Tk, kb_python, Polypolish, trimAl, Kleborate, Panaroo and PPanGGOLiN checked on 2026-12-21; FAIR-bioHeaders-Specification#121 is the live tracker.

Each proposal asks for the same narrow rule: skip lines starting with `;` **before the first `>`**,
the original Pearson FASTA comment form and FHR rule R10. A `;` line anywhere else keeps its
current meaning, so no file that a tool reads today is read differently.

| Project | Affected tools | Proposal (2026-10-14 unless dated) | Status |
| --- | --- | --- | --- |
| samtools/htslib | samtools faidx, pysam `FastaFile`, bedtools getfasta, JBrowse `add-assembly` (needs a `.fai`) | Issue samtools/htslib#2103; PR samtools/htslib#2106 | Declined 2026-10-15: "the de facto standard is not to use semicolons for comments", unless there is general consensus |
| mdshw5/pyfaidx | pyfaidx (silently created a `None` record) | mdshw5/pyfaidx#244 | **Released in pyfaidx v0.9.1 (2026-10-19)**; also fixes the silent `None` record. Verified 2026-10-20. Current release is 0.9.3 (2026-11-28); the notes since 0.9.1.1 list no change to the leading-comment handling (checked 2026-11-30) |
| samtools/htsjdk | Picard CreateSequenceDictionary, GATK | samtools/htsjdk#1922 | **Released in htsjdk 6.0.0 (2026-10-26)**: the merge commit `ef03603` is an ancestor of the `6.0.0` tag, and its release notes record "A FASTA whose first lines are `;` comments can be read and indexed". Picard's latest release (3.5.0, 2026-07-31) and GATK's (4.7.0.0, 2026-08-18) both predate htsjdk 6.0.0, so they still bundle the old htsjdk: htsjdk shipped, the downstream tool updates are pending (checked 2026-11-30) |
| shenwei356/bio | seqkit `stats`, `seq`, `grep`, `faidx` | shenwei356/bio#12 | **Merged 2026-10-18**; in the `bio` tag v0.16.1, which seqkit master uses. Reaches seqkit users in the next SeqKit release, documented as discarding leading comments (SeqKit is still 2.14.0, 2026-09-24, checked 2026-11-30) |
| biopython/biopython | `SeqIO` `fasta` (`fasta-pearson` already works) | Discussion issue biopython/biopython#5375 | **Supported without changes** through `SeqIO.parse(handle, "fasta-pearson")`. The default `fasta` reader is unchanged (2026-10-16): 1.78 to 1.84 skip text before the first record silently, 1.85 and 1.86 warn, and 1.87 (2026-03-30) and later raise an error, so tools built on it, such as BUSCO, are approached individually. Avoid `fasta-blast` in 1.85 to 1.88 (biopython/biopython#5377) |
| lmdu/pyfastx | pyfastx | lmdu/pyfastx#99 | Open (PR) |
| ucscGenomeBrowser/kent | faToTwoBit, faSize | ucscGenomeBrowser/kent#105 | Declined 2026-10-19: UCSC's FASTA parsing serves its own pipelines and NCBI input |
| gpertea/gclib | gffread `-g` | gpertea/gclib#15 | **Merged 2026-10-28**; reaches gffread with its next release (still 0.12.9, 2026-04-10, checked 2026-11-30). gffcompare builds against its own copy of gclib, which does not have the change (gffcompare 0.12.10 and master still fail, 2026-11-16) |
| bioperl/bioperl-live | `Bio::DB::Fasta`, AGAT genome input, Prokka | bioperl/bioperl-live#410 | **Merged 2026-10-19** (`Bio::DB::Fasta` and `Bio::SeqIO::fasta`); reaches AGAT and Prokka users with the next BioPerl release (MetaCPAN still lists BioPerl 1.7.8, 2021-02-03, as the latest release, checked 2026-11-30) |
| BenLangmead/bowtie2 | bowtie2-build (also Trinity's RSEM route) | BenLangmead/bowtie2#534 | **Accepted 2026-12-01**: merged (993e4f7) after the maintainer pushed a follow-up commit (2026-10-23) so debug builds also accept `;`; not released yet (latest release 2.5.5, 2026-02-17, checked 2026-12-09) |
| DaehwanKimLab/hisat2 | hisat2-build | DaehwanKimLab/hisat2#476 | Open; the same debug-build follow-up added 2026-10-23 |
| alexdobin/STAR | STAR `genomeGenerate` | Feature request alexdobin/STAR#2709, with a suggested patch | Open |
| onecodex/needletail, COMBINE-lab/salmon | salmon `index` (2.x, through piscem-rs), other needletail users | onecodex/needletail#122; then PR COMBINE-lab/salmon#1380 (2026-11-25), which skips the lines in salmon's index code | needletail: declined 2026-10-26 (the change implements only part of Pearson-style FASTA, and the maintainer has not seen `;` comments in real-world files). salmon#1380: **declined 2026-12-08** (closed as superseded by COMBINE-lab/salmon#1394): salmon does not skip `;` lines. #1394, merged the same day and in salmon 2.13.0 (2026-12-09), makes both cases fail clearly: a leading `;` block gets an error that suggests `grep -v '^;'`, and a `;` line after a record is an error that names the record (before, `salmon index` turned it into sequence without a message). This is a fixed silent-corruption bug, not compatibility: headed FASTA must still be stripped before salmon. salmon 1.10.3 (the C++ line) reads FHT and FHR files unchanged (2026-11-20) |
| scikit-bio/scikit-bio | `skbio.io.read(format="fasta")` | Issue scikit-bio/scikit-bio#2644 (2026-10-18; their guide asks for an issue first) | Maybe (2026-10-20): the maintainer will leave the parser as is while watching consensus; an explicit opt-in would avoid changing the format sniffer |
| zaeleus/noodles | noodles-fasta reader, async reader and indexer | zaeleus/noodles#439 (2026-10-18) | Declined 2026-10-19 |
| rust-bio/rust-bio | `bio::io::fasta::Reader` | rust-bio/rust-bio#722 (2026-10-18) | **Merged 2026-11-26**; reaches users with the next rust-bio release (still 4.2.2, 2026-10-12, checked 2026-11-30) |
| BioJulia/FASTX.jl | `FASTA.Reader`, `validate_fasta`, `faidx` | BioJulia/FASTX.jl#132 (2026-10-18) | **Merged 2026-10-18**; on `master` (checked 2026-11-30); reaches Julia users with the next FASTX.jl release (latest tag and registry version 2.2.0, 2026-08-30) |
| EddyRivasLab/easel | HMMER, Infernal and the Easel miniapps; Barrnap 0.9 | EddyRivasLab/easel#84 (2026-10-18) | **Accepted 2026-11-30**: the maintainer reimplemented the change on `develop` ([76c3bab](https://github.com/EddyRivasLab/easel/commit/76c3bab584c591456144576d4b67eb21a04dfdb2), "FASTA parser now skips ; comment lines before the first record") and closed #84; reaches users with the next HMMER and Infernal releases (HMMER is still 3.4, 2023-08-15) |
| bbuchfink/diamond | `diamond makedb` and other FASTA input; eggNOG-mapper's default mode; funannotate | Issue bbuchfink/diamond#992 (2026-10-18; asked before a PR, since its readers seek by byte offset) | **Released in DIAMOND 2.2.9 (2026-11-15)**: its release notes say "The tool now allows FASTA files to contain comment lines at the beginning"; 2.2.9 gave results identical to the plain file (2026-11-16) |
| iqtree/iqtree3 | IQ-TREE FASTA alignment input | iqtree/iqtree3#235 (2026-10-18) | **Accepted 2026-11-02**: merged into iqtree3 master; in the next IQ-TREE release (still 3.1.4, 2026-09-10, checked 2026-11-30) |
| revbayes/revbayes | RevBayes `readDiscreteCharacterData()` FASTA input (vendored NCL reader) | Issue revbayes/revbayes#1141 opened by the RevBayes maintainer (2026-11-09); PR revbayes/revbayes#1143 at his request | **Accepted 2026-11-09**: merged into `development`; not in a release yet (v1.4.2, 2026-11-05, predates the merge; checked 2026-11-30) |
| mtholder/ncl | NCL (Nexus Class Library) FASTA reader, used by RevBayes and other phylogenetics tools | mtholder/ncl#37 (2026-11-09; upstream of revbayes/revbayes#1143, at the RevBayes maintainer's suggestion) | **Accepted 2026-11-10**: merged by the NCL author (`f02320ca`); the GitHub repository carries no tags or releases, so downstream consumers pick the change up from the branch (checked 2026-11-12) |
| Gaius-Augustus/BRAKER | BRAKER genome preparation (passes leading `;` lines to GeneMark-ES, which aborts) | Issue Gaius-Augustus/BRAKER#982 (2026-11-14; local BRAKER 3.0.8 test) | **Accepted 2026-11-15**: fixed in the separate BRAKER4 repository, commit [Gaius-Augustus/BRAKER4@ed9f372](https://github.com/Gaius-Augustus/BRAKER4/commit/ed9f3725609957c0f109e091a3736543e32b6500), not in Gaius-Augustus/BRAKER: genome preparation drops `;` lines before the first record; BRAKER 3 will not be changed. Included in BRAKER4 v0.7.0-beta (2026-11-18) and later (latest v0.8.1-beta, 2026-11-25); container not checked. ProtHint PR gatech-genemark/ProtHint#64, opened by the BRAKER maintainer, is open (checked 2026-11-30) |
| ebi-pf-team/interproscan6 | InterProScan 6 FASTA validation and `--nucleic` translation | Issue ebi-pf-team/interproscan6#366 (2026-11-14) | **Accepted 2026-11-17**: the maintainers will fix it in the next release. Issue open; no release since 6.0.3.0 (2026-10-15, checked 2026-11-30) |
| rcedgar/muscle | MUSCLE FASTA input | Issue rcedgar/muscle#112 (2026-10-18; the author asks to be consulted before changes) | **Declined 2026-10-18**: the author is moving the code to a new repository and suggested stripping the header first; issue closed |
| ezlab/busco (GitLab) | BUSCO genome mode (Biopython `fasta`) | Issue gitlab.com/ezlab/busco/-/work_items/864 (2026-10-20; tested `fasta-pearson` fix, identical completeness) | Open: assigned to the lead developer, no comment yet (checked 2026-12-17) |
| ablab/quast | QUAST threshold rows (`# contigs (>= 0 bp)`, `Total length (>= 0 bp)`) | Issue ablab/quast#300 (2026-10-20; tested patch, PR offered) | **Accepted 2026-11-20**: the maintainer applied the fix to master ([9d9a86e](https://github.com/ablab/quast/commit/9d9a86e382a596c73908996049ced503cad6afb3)) and closed the issue; not released yet (latest release 5.3.0, 2024-11-10, checked 2026-11-30) |
| TransDecoder/TransDecoder | `TransDecoder.LongOrfs` (same reader in Trinity's `PerlLib`) | Issue TransDecoder/TransDecoder#213 (2026-10-20; tested patch, PR offered) | **Released in TransDecoder v7.0.0 (2026-11-02)**: `PerlLib/Fasta_reader.pm` at that tag skips text before the first `>` line (warning to stderr when the skipped text is non-empty), checked in the tag source 2026-11-12; issue closed 2026-11-24 |
| marbl/meryl (marbl/meryl-utility) | `meryl count` (segfault on any input it can't open, e.g. a leading `;` block) | Issue marbl/meryl#58 (2026-10-21; tested null check and `;`-skipping in `bufSeqFile`, PRs offered) | Open |
| marbl/merqury | `merqury.sh` exits 0 with no QV or completeness when `meryl count` fails | Issue marbl/merqury#182 (2026-10-21; tested exit-status checks, PR offered) | Open |
| dib-lab/screed (used by sourmash) | `screed.open()` / `sourmash sketch dna`: "unknown file format" for a leading `;` block | Issue dib-lab/screed#123 (2026-10-22; tested patch, identical sketches; PR offered) | Open |
| Gaius-Augustus/Augustus | `augustus`: leading `;` lines fail type detection ("Found bad character") or, without punctuation, become an extra `unnamed-1` sequence | Issue Gaius-Augustus/Augustus#452 (2026-10-22; tested patch, identical predictions; PR offered) | **Released in AUGUSTUS 3.6.0 (2026-11-27)**: the maintainers implemented a broader fix themselves (`;` lines are ignored anywhere in a FASTA file read by `augustus`); the 3.6.0 release notes say "comment lines starting with ';' are allowed in FASTA input". `load2sqlitedb` and the Perl scripts are not covered, and `scripts/getAnnoFastaFromJoingenes.py` still uses Biopython `fasta` |
| oschwengers/bakta | `bakta` genome import, `bakta_proteins` input and `--proteins` (Biopython `fasta`, which raises from 1.87): "wrong genome file format!" | Issue oschwengers/bakta#458 (2026-10-23; tested patch keeping Biopython ≥1.78 support, identical outputs; PR offered) | Open |
| GMOD/jbrowse-components, GMOD/indexedfasta-js | `UnindexedFastaAdapter` and `parseSmallFasta`: leading `;` lines become an extra reference sequence (silent) | Issue GMOD/jbrowse-components#5638 (2026-10-27; tested patches for both repos, identical names/lengths/sequences) | **Accepted 2026-10-27**: fixed by the maintainer the same day in jbrowse-components (672a2cf) and indexedfasta-js (18674c2), **released in `@gmod/indexedfasta` 5.0.14 (2026-10-27)**. The jbrowse-components fix ships only on the 5.0.0 prerelease line (`5.0.0-beta.18` and later; latest `5.0.0-beta.23`, 2026-11-25); the latest stable JBrowse 2 release is still 4.3.0 (2026-05-21), checked 2026-11-30 |
| bbushnell/BBTools | `stats.sh` (used by BUSCO for assembly statistics): leading `;` lines counted as an extra contig (2 contigs / 581,581 bp for an FHR file; silent), `AssertionError` on non-ASCII comments; `bbmap.sh` index gains an extra `null` scaffold | Issue bbushnell/BBTools#38 (2026-10-28; tested patch for both readers, outputs identical to the plain file; PR offered) | Open |
| tseemann/any2fasta (used by Barrnap 1.10, abricate, mlst, snippy-core) | first-line format detection rejects a leading `;` line ("Unfamilar format"); Barrnap: "No sequences found in input"; abricate and mlst stop (2026-11-27) | Issue tseemann/any2fasta#43 (2026-10-28; tested patch, Barrnap output identical to the plain genome; PR offered) | Open |
| Ensembl/Bio-DB-HTS | Ensembl VEP `--fasta`: segmentation fault when htslib cannot index the FASTA | Issue Ensembl/Bio-DB-HTS#113 (2026-11-03; a NULL check, so the failure becomes an error message) | Open |
| mummer4/mummer | `nucmer` aborts (core dump) on a leading `;` line, as reference or query | Issue mummer4/mummer#240 (2026-10-30; tested patch, PR offered) | Open |
| gmarcais/Jellyfish | `jellyfish count` aborts on a leading `;` line, or exits 0 with k-mers missing when the file is not the first input | Issue gmarcais/Jellyfish#215 (2026-10-30; PR offered) | Open |
| nathanweeks/exonerate | Exonerate reads a file that starts with `;` as a list of file or server names | Issue nathanweeks/exonerate#39 (2026-11-04); PR nathanweeks/exonerate#40 | Open |
| eggnogdb/eggnog-mapper | `iter_fasta_seqs` (`-m hmmer`, `--md5`, novel families): `Wrong format` | Issue eggnogdb/eggnog-mapper#621 (2026-11-03); PR eggnogdb/eggnog-mapper#622 | Open. The default DIAMOND mode is fixed by DIAMOND 2.2.9 |
| levitsky/pyteomics | `fasta.read` / `fasta.FASTA`: the first protein takes the header as its description (silent) | Issue levitsky/pyteomics#235 (2026-11-12); PR levitsky/pyteomics#236 | **Accepted 2026-11-20**: merged together with the maintainer's refactor of the sequential FASTA reader; not in a release yet (latest 5.0.2, 2026-10-27, checked 2026-11-30) |
| KorfLab/SNAP | `snap` (`zoeReadFastaFile`): no predictions and exit 0 for a genome that starts with `;` lines (silent); also funannotate's SNAP step | Issue KorfLab/SNAP#25 (2026-11-21); PR KorfLab/SNAP#26 | **Accepted 2026-11-27**: merged by the author; the project publishes no releases |
| nextgenusfs/funannotate | `funannotate predict` (DIAMOND, the BUSCO nucleotide check, tbl2asn, SNAP) | Issue nextgenusfs/funannotate#1272 (2026-11-23) | Open. The DIAMOND and SNAP parts are fixed upstream (DIAMOND 2.2.9, KorfLab/SNAP#26) |
| trinityrnaseq/trinityrnaseq | Trinity `PerlLib/Fasta_reader.pm` (`TrinityStats.pl` and other utilities): the header becomes an extra transcript (silent) | PR trinityrnaseq/trinityrnaseq#1485 (2026-11-24; port of the TransDecoder 7.0.0 fix) | **Released in Trinity v2.16.4 (2026-11-25)**: merged into `devel` and listed in the v2.16.4 release notes |
| deweylab/RSEM | `rsem-prepare-reference` (`synthesisRef.cpp`, `extractRef.cpp`) | PR deweylab/RSEM#243 (2026-11-28) | Open |
| vgl-hub/gfastats, vgl-hub/gfalibs | gfastats reports 0 scaffolds with exit 0 (silent) | PR vgl-hub/gfastats#58 and PR vgl-hub/gfalibs#15 (2026-11-28) | Open |
| bluenote-1577/skani | skani skips headed genomes with a warning (exit 0 when other inputs remain); dRep then misclusters them | Issue bluenote-1577/skani#60 (2026-11-29; branch offered as a PR) | **Declined 2026-12-02**; issue still open |
| MrOlm/drep | dRep clustered genomes that skani skipped on their own, with no warning (silent) | Issue MrOlm/drep#315 and PR MrOlm/drep#316 (2026-11-29) | **Released in dRep 4.0.4 (2026-11-30)**: merged through MrOlm/drep#317; dRep now reports genomes missing from skani's results and does not count `;` lines in genome length and N50. Comparing headed genomes still needs skani to read them (bluenote-1577/skani#60) |
| Ecogenomics/GTDBTk | GTDB-Tk `identify` (own FASTA reader): fails; with `--force` it exits 0 and leaves the genome out, because skani skips it | Issue Ecogenomics/GTDBTk#742 (2026-12-03; patch offered) | **Declined 2026-12-21** for `;` support (skani still skips such files); the next release will warn when skani skips a genome |
| pachterlab/kb_python | `kb ref`: genome FASTA with leading `;` lines fails, exit 0 | PR pachterlab/kb_python#320 (2026-12-02) | Open |
| rrwick/Polypolish | Polypolish FASTA input: "is not correctly formatted", exit 1 | PR rrwick/Polypolish#38 (2026-12-18) | Open |
| inab/trimal | trimAl 1.5 and 2.0 RC: "Alignment not loaded", exit 255 | PR inab/trimal#131 (2026-12-20) | Open |
| malonge/RagTag | RagTag with a headed query: pysam `FastaFile` error, exit 0 with no output | Issue malonge/RagTag#215 (2026-11-30; branch offered as a PR) | Open |
| EvidentialGene | `tr2aacds4.pl` (`cdna_bestorf.pl`): the header becomes a record named `none` | Report with a one-line patch on the project's discussion group (2026-11-27); the project has no issue tracker | Declined 2026-11-27 |
| galaxyproject/galaxy | Galaxy datatypes | PR galaxyproject/galaxy#24967 (a new `pearson_fasta` datatype for FASTA with a leading `;` block) | **Merged 2026-11-24** for Galaxy 27.0 (not released). It adds a datatype; it does not change how Galaxy reads other FASTA files, and it is not counted in the inventory |
| JLSteenwyk/ClipKIT | ClipKIT FASTA input: exit 0 with no output ("Format type could not be read", Biopython `fasta`) | PR JLSteenwyk/ClipKIT#95 (2026-12-01; skips `;` and blank lines before the first record); PR JLSteenwyk/ClipKIT#97 (2026-12-02; exit status 1 when the input cannot be read) | **Released**: #95 merged 2026-12-01 and in ClipKIT 2.16.3 (2026-12-01); #97 merged 2026-12-02 and in 2.17.0 (2026-12-02) |
| sokrypton/ColabFold | `colabfold_batch`: `IndexError` for a FASTA that starts with `;` lines | PR sokrypton/ColabFold#877 (2026-12-08; skips `;` lines only before the first record, because ColabFold uses `;` inside SMILES strings) | **Accepted 2026-12-09**: merged by the maintainer (c47b0db); reaches users with the next ColabFold release (latest v1.6.3, 2026-09-14, checked 2026-12-09). Tested outside the survey rounds, so it is not counted in the inventory |
| mothur/mothur | `summary.seqs` and other commands: leading `;` lines become a made-up first sequence (silent) | PR mothur/mothur#876 (2026-12-07) | Open. Tested outside the survey rounds, so it is not counted in the inventory |
| marcelm/dnaio | `dnaio.open` and `read_chunks`: `FastaFormatError` for a leading `;` line; cutadapt reads FASTA through dnaio | PR marcelm/dnaio#160 (2026-12-07; skips leading `;` lines like `#`, as dnaio#34 did for the chunked reader) | Open. Tested outside the survey rounds, so it is not counted in the inventory |
| rrwick/Unicycler | `misc.load_fasta()` and `load_fasta_with_full_header()`: text before the first `>` is added to the first sequence (silent) | Issue rrwick/Unicycler#361 (2026-12-08; fix offered) | Open. Tested outside the survey rounds, so it is not counted in the inventory |
| nextstrain/nextclade | `nextclade run`: "Expected character '>' at record start."; with several input files, a later file's leading `;` lines are read as sequence of the previous file's last record | Issue nextstrain/nextclade#1866 (2026-12-09); PR nextstrain/nextclade#1868 | **Accepted 2026-12-17**: nextstrain/nextclade#1868 merged; the FASTA reader skips `;` and `#` lines anywhere, in the CLI and the web app, and the multi-file case is fixed too. Not released yet (release expected "mid next week"). Tested outside the survey rounds, so it is not counted in the inventory |
| mikolmogorov/Flye | Flye FASTA input (reads and `--polish-target`): "Invalid sequence symbol" and exit 1; the C++ reader would read the lines as sequence, a latent risk not seen in a release | Issue mikolmogorov/Flye#823 (2026-12-06; patch offered) | Open. Tested outside the survey rounds, so it is not counted in the inventory |
| torognes/vsearch | vsearch FASTA input | Issue torognes/vsearch#662; PR torognes/vsearch#663 (tests in frederic-mahe/vsearch-tests#3) | **Released in vsearch 2.33.0 (2026-12-16)**: torognes/vsearch#663 was merged by frederic-mahe (commits 72d6a2ec and 819750d2), who extended it so `;` lines are also skipped inside records. Tested outside the survey rounds, so it is not counted in the inventory |
| TimoLassmann/kalign | Kalign (3.6.0, 4.0.0) and kalign-python: a leading `;` line crashes with a segmentation fault (exit 139) | PR TimoLassmann/kalign#70 (2026-12-16), closed unmerged | **Released in Kalign 4.0.1 (2026-12-17)**: the maintainer fixed it himself (commit 44a6205c, "Malformed input gives an error message instead of a crash"); `;` lines are skipped anywhere, and stray text before the first header is an error. Checked on a build of the v4.0.1 tag: a file with leading `;` lines and an FHR `;~` file both exit 0 with output byte-identical to the same files without those lines. Tested outside the survey rounds, so it is not counted in the inventory |
| genomehubs/blobtoolkit | BlobToolKit FASTA reading: the `groupby` reader gets out of phase, then `RuntimeError` | PR genomehubs/blobtoolkit#288 (2026-12-11) | Open. Tested outside the survey rounds, so it is not counted in the inventory |
| cov-lineages/pangolin | pangolin FASTA input: Biopython 1.85 and later `fasta` raises an error; the fix uses `fasta-pearson` | PR cov-lineages/pangolin#585 (2026-12-12) | Open. Tested outside the survey rounds, so it is not counted in the inventory |
| veg/hyphy | HyPhy alignment input: "format not recognized" (the reader fell through to PHYLIP) | PR veg/hyphy#2053 (2026-12-14) | Open. Tested outside the survey rounds, so it is not counted in the inventory |
| klebgenomics/Kleborate | Kleborate `load_fasta()`: text before the first `>` is added to the first contig, giving wrong contig statistics and a false ambiguous-bases QC warning (silent) | PR klebgenomics/Kleborate#145 (2026-12-21) | Open. Tested outside the survey rounds, so it is not counted in the inventory |
| gtonkinhill/panaroo | Panaroo gene refinding: a leading `;` line gives `ValueError` (strict Biopython `fasta` reader) | PR gtonkinhill/panaroo#384 (2026-12-17) | Open. Tested outside the survey rounds, so it is not counted in the inventory |
| labgem/PPanGGOLiN | PPanGGOLiN 2.3.3 `annotate`, `all`, projection and `write_genomes`: error or unrecognised file type for leading `;` lines | PR labgem/PPanGGOLiN#427 (2026-12-21) | Open. Tested outside the survey rounds, so it is not counted in the inventory |

Until these are released, the workarounds above apply: strip the header for the tool (`fhr-fasta-strip`)
and keep the FHR file as the record of provenance.

## Not tested

- **Bandage**: GUI only.
- **Checked, not pursued (2026-12-17)**: LAST (gives a clear error; no outside code), HH-suite, strobealign, Bismark (clear errors), SibeliaZ (inactive) and AMRFinderPlus (clear error: "FASTA should start with '>'").
- **GATK**: large install; it uses htsjdk, as Picard does.
- **pybedtools**: wraps bedtools.
- **GFA2 and rGFA tags**: only GFA1 was tested.
- **ENA gff3tools (standalone)**: pinned source `main@1bbe070` (v5.6.4) is not
  buildable without the authenticated EBI package registry and ships no release
  jar; the round-6 row in
  [Encoding round 6](#encoding-round-6-2026-11-10-utf-8--bytes-and-gff3-tools)
  records source analysis only, not runtime behavior
  ([#210](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/210)).
  An older engine, gff3tools 5.5.1, ships inside
  [the Webin-CLI 11.0.0 jar and was run from it](#insdc-submission-validators-191-run-2026-11-10).
- **ENA Webin-CLI `-validate`.** The CLI refuses to run without a Webin account
  (exit 2 at option parsing), so its end-to-end header behavior is untested. See
  [INSDC submission validators](#insdc-submission-validators-191-run-2026-11-10).
- **Protein FASTA**: MAFFT/MUSCLE protein modes were not tested (not needed for #40). FHP
  protein files were tested in [round 5](#more-tools-round-5-2026-10-28) with MMseqs2,
  CD-HIT, Exonerate, Clustal Omega and eggNOG-mapper.
- **GFF3 and GFA concatenation**: `#~` lines after features are ordinary
  comments to these tools, so data cannot be corrupted. The result is still
  invalid FHR.
