#!/bin/bash
# usage: mkenv.sh name pkgs...
S=$HOME/.cache/fht-survey; export CONDA_PKGS_DIRS=$HOME/.cache/fhr-mamba/pkgs
n=$1; shift
$HOME/miniforge3/bin/mamba create -y -q -p $S/envs/$n -c conda-forge -c bioconda "$@" > $S/logs/env-$n.log 2>&1
echo "$n done $?" >> $S/logs/env.done
