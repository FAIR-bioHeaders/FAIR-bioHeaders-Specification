#!/bin/bash
B=$HOME/.cache/annot-survey
export PATH=$B/envs/maker/bin:$PATH TMPDIR=$B/tmp AUGUSTUS_CONFIG_PATH=$B/envs/maker/config
for v in "$@"; do cd $B/runs/maker/$v; /usr/bin/time -f "%e s" maker -base ATH > maker.log 2>&1; echo "maker $v exit $?" >> $B/logs/done; done
