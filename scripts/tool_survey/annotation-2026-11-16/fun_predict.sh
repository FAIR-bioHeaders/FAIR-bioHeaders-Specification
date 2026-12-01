#!/bin/bash
B=$HOME/.cache/annot-survey
export PATH=$B/envs/funannotate/bin:$PATH TMPDIR=$B/tmp AUGUSTUS_CONFIG_PATH=$B/envs/funannotate/config FUNANNOTATE_DB=$B/fundb
export EVM_HOME=$(ls -d $B/envs/funannotate/opt/evidencemodeler*)
v=$1
cd $B/runs/funannotate/$v
/usr/bin/time -v funannotate predict -i genome.fa -o predict -s "Arabidopsis thaliana" --name ATH --augustus_species arabidopsis --busco_db embryophyta --protein_evidence $B/input/proteins.fa --cpus 4 --tmpdir $B/tmp > predict.log 2>&1
echo "predict $v exit $?" >> $B/logs/done
