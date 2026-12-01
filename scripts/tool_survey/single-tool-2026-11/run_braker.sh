#!/bin/bash
# usage: run_braker.sh <run-name> <genome-in-input/> <augustus-config-dir> [extra docker -v args...] -- [extra braker args]
set -u
name=$1; genome=$2; cfg=$3; shift 3
dockerextra=(); while [ $# -gt 0 ] && [ "$1" != "--" ]; do dockerextra+=("$1"); shift; done; [ $# -gt 0 ] && shift
B=$HOME/.cache/braker-test
rm -rf "$B/runs/$name" "$B/$cfg/species/at_$name"; mkdir -p "$B/runs/$name"
cmd="braker.pl --genome=/work/input/$genome --species=at_$name --workingdir=/work/runs/$name/wd --threads=4 --gm_max_intergenic 10000 --skipOptimize $*"
echo "$cmd" > "$B/runs/$name/cmd.txt"
docker run --rm -u $(id -u):$(id -g) -e HOME=/work/home -e AUGUSTUS_CONFIG_PATH=/work/$cfg \
  -v "$B":/work "${dockerextra[@]}" -w /work/runs/$name teambraker/braker3:latest \
  bash -c "export GENEMARK_PATH=\$GENEMARK_PATH/gmes; ( time $cmd ) > /work/runs/$name/run.log 2>&1; echo EXIT=\$? >> /work/runs/$name/run.log"
