#!/bin/bash
# Search test.ms2 against each database with Comet; record exit code, console output and top hits.
C=$HOME/.cache/peff/envs/comet/bin/comet
D=$HOME/.cache/peff/files
OBO=$HOME/.cache/peff/src/ProteomicsPEFF/x/var/CV/unimod.obo
cd $HOME/.cache/peff/comet
for spec in "base.peff 2" "fhp_first.peff 2" "fhp_after.peff 2" "plain.fhp.fasta 2" \
            "base.peff 0" "fhp_first.peff 0" "fhp_after.peff 0" "plain.fhp.fasta 0"; do
  set -- $spec; db=$1; pf=$2; name=${db}.pf$pf
  sed -e "s#^database_name = .*#database_name = $D/$db#" \
      -e "s#^output_txtfile = .*#output_txtfile = 1#" \
      -e "s#^output_pepxmlfile = .*#output_pepxmlfile = 0#" \
      -e "s#^num_threads = .*#num_threads = 1#" \
      -e "s#^decoy_search = .*#decoy_search = 0#" \
      -e "s#^database_name = .*#&\npeff_format = $pf\npeff_obo = $OBO\npeff_verbose_output = 1#" comet.params.new > $name.params
  echo "\$ comet -P$name.params -N$name test.ms2    (database_name=$db, peff_format=$pf)"
  $C -P$name.params -N$name test.ms2 > $name.log 2>&1; rc=$?
  sed 's/\r/\n/g' $name.log | grep -v -E '^\s*$|^ *[0-9]+%|Search start|Search end|Comet version|\(c\) University|Input file|^ - |Load spectra|Search:|Post analysis' | head -12
  echo "[exit $rc]"
  if [ -f $name.txt ]; then
    echo "top hits:"
    python3 -I -c '
import sys, csv
rows = list(csv.reader(open(sys.argv[1]), delimiter="\t"))
h = next(i for i, r in enumerate(rows) if r and r[0] == "scan"); hdr = rows[h]
for r in rows[h+1:]:
    d = dict(zip(hdr, r))
    if d.get("num") == "1":
        print("  scan", d["scan"], d.get("modified_peptide"), "protein=" + repr(d.get("protein")), "xcorr", d.get("xcorr"))
' $name.txt
  fi
  echo
done
