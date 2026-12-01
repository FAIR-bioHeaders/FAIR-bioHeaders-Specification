# Annotation pipelines (2026-11-16)

Scripts of the annotation-pipeline survey in
[docs/TOOL_COMPATIBILITY.md](../../../docs/TOOL_COMPATIBILITY.md#annotation-pipelines-2026-11-16).
They are kept as run, with their working directory under `$HOME/.cache/annot-survey`.

| File | Purpose |
| --- | --- |
| `install.sh` | Creates the conda environments (gffread/gffcompare/Liftoff, EVidenceModeler, PASA, funannotate, MAKER) |
| `fun_predict.sh`, `fun_predict2.sh`, `fun_predict3.sh` | `funannotate predict` on one variant (`plain` or `fhr`); the later versions add `EXTRA_PATH` (to try DIAMOND 2.2.9) and `EXTRA_ARGS` |
| `maker.sh` | MAKER on each variant |
| `tiberius.sh` | Tiberius on each variant (CPU only) |

Input: BRAKER's example genome (the last 1 Mb of *A. thaliana* TAIR10 Chr5, 8 contigs,
soft-masked), plain and with an FHR header written by `bioheaders combine`, and BRAKER's 5,733
example proteins. SNAP, Helixer, EVidenceModeler, PASA, gffread, gffcompare and Liftoff were run
by hand; their commands are not scripted here.
