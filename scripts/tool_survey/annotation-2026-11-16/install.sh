#!/bin/bash
export CONDA_PKGS_DIRS=$HOME/.cache/annot-survey/pkgs TMPDIR=$HOME/.cache/annot-survey/tmp
M=$HOME/miniforge3/bin/mamba
E=$HOME/.cache/annot-survey/envs
L=$HOME/.cache/annot-survey/logs
$M create -y -p $E/gff -c conda-forge -c bioconda gffread gffcompare liftoff pyfaidx minimap2 samtools > $L/gff.log 2>&1; echo gff $? >> $L/done
$M create -y -p $E/evm -c conda-forge -c bioconda evidencemodeler > $L/evm.log 2>&1; echo evm $? >> $L/done
$M create -y -p $E/pasa -c conda-forge -c bioconda pasa > $L/pasa.log 2>&1; echo pasa $? >> $L/done
$M create -y -p $E/funannotate -c conda-forge -c bioconda funannotate > $L/fun.log 2>&1; echo fun $? >> $L/done
$M create -y -p $E/maker -c conda-forge -c bioconda maker > $L/maker.log 2>&1; echo maker $? >> $L/done
