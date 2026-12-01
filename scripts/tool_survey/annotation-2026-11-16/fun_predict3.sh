#!/bin/bash
B=$HOME/.cache/annot-survey
export PATH=${EXTRA_PATH:+$EXTRA_PATH:}$B/envs/funannotate/bin:$PATH TMPDIR=$B/tmp AUGUSTUS_CONFIG_PATH=$B/envs/funannotate/config FUNANNOTATE_DB=$B/fundb
export EVM_HOME=$(ls -d $B/envs/funannotate/opt/evidencemodeler*)
v=$1
cd $B/runs/funannotate/$v; OUT=${OUT:-predict}
/usr/bin/time -v funannotate predict -i genome.fa -o $OUT -s "Arabidopsis thaliana" --name ATH --augustus_species arabidopsis --busco_db embryophyta --protein_evidence $B/input/proteins.fa --cpus 4 $EXTRA_ARGS --tmpdir $B/tmp > $OUT.log 2>&1
echo "$OUT $v exit $?" >> $B/logs/done
