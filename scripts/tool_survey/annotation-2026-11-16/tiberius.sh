#!/bin/bash
B=$HOME/.cache/annot-survey
export TMPDIR=$B/tmp CUDA_VISIBLE_DEVICES="" TF_CPP_MIN_LOG_LEVEL=2
for v in "$@"; do
  mkdir -p $B/runs/tiberius/$v; cd $B/runs/tiberius/$v
  [ -f genome.fa ] || [ -f genome.fa.gz ] || cp $B/input/genome.${v%%_*}.fa genome.fa
  g=$(ls genome.fa genome.fa.gz 2>/dev/null | head -1)
  /usr/bin/time -f "%e s %M KB" $B/venv-tiberius/bin/python $B/src/Tiberius/tiberius.py --genome $g --model_cfg angiosperms --out tiberius.gtf --codingseq cds.fa --protseq prot.fa > tiberius.log 2>&1
  echo "tiberius $v exit $?" >> $B/logs/done
done
