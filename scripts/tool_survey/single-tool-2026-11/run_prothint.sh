#!/bin/bash
# usage: run_prothint.sh <name> <genome>
B=$HOME/.cache/braker-test; name=$1; g=$2
rm -rf $B/runs/$name; mkdir -p $B/runs/$name
cmd="prothint.py /work/input/$g /work/input/proteins.fa --geneMarkGtf /work/runs/plain_aug350/wd/GeneMark-ES/genemark.gtf --threads 4 --workdir /work/runs/$name"
echo "$cmd" > $B/runs/$name.cmd.txt
docker run --rm -u $(id -u):$(id -g) -e HOME=/work/home -v $B:/work teambraker/braker3:latest bash -c "( time $cmd ) > /work/runs/$name.log 2>&1; echo EXIT=\$? >> /work/runs/$name.log"
