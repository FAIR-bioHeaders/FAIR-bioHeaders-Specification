#!/bin/bash
# Run fair-bioheaders 0.9.0 validate/verify/strip on each test file; log commands, exit codes, output.
B=$HOME/.cache/peff/envs/py/bin/bioheaders
cd $HOME/.cache/peff/files
mkdir -p ../out
run() { echo "\$ $*"; out=$("$@" 2>&1); rc=$?; echo "$out" | head -8; echo "[exit $rc]"; echo; }
for f in base.peff fhp_first.peff fhp_after.peff plain.fhp.fasta; do
  t=""; [[ $f == *.peff ]] && t="fasta"
  run $B validate $f
  [ -n "$t" ] && run $B validate --from fasta $f
  run $B verify $f
  [ -n "$t" ] && run $B verify --type fasta $f
  run $B strip ${t:+--type fasta} $f ../out/$f.stripped
  [ -f ../out/$f.stripped ] && { echo "strip diff vs base/plain:"; if [[ $f == *.peff ]]; then cmp ../out/$f.stripped base.peff && echo identical-to-base.peff; else cmp ../out/$f.stripped plain.fasta && echo identical-to-plain.fasta; fi; echo; }
done
