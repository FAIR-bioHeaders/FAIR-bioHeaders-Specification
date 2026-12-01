#!/bin/bash
# usage: mk.sh envname pkgs...
export MAMBA_ROOT_PREFIX=$HOME/.cache/fhr-mamba CONDA_PKGS_DIRS=$HOME/.cache/fhr-mamba/pkgs
n=$1; shift
$HOME/miniforge3/bin/mamba create -y -q -p $HOME/.cache/survey8/envs/$n --override-channels -c conda-forge -c bioconda "$@" > $HOME/.cache/survey8/envs/$n.log 2>&1
echo "$n exit $?"
