#!/bin/bash
# usage: batch.sh LABEL TOOL...  (uses a frozen copy of run.sh)
S=$HOME/.cache/fht-survey; L=$1; shift
mkdir -p $S/scripts/frozen; cp $S/scripts/run.sh $S/scripts/frozen/run-$L.sh
for t in "$@"; do for v in plain semi fht; do bash $S/scripts/frozen/run-$L.sh $t $v; done; done
echo BATCH $L DONE
