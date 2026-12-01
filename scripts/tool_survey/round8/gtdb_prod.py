"""Run GTDB-Tk's Prodigal stage (the first genome-reading step of identify) on files, without the reference data."""
import sys, os, logging
logging.basicConfig(level=logging.INFO)
from gtdbtk.external.prodigal import Prodigal
out = sys.argv[1]
files = {os.path.basename(f).split('.')[0] + '_' + os.path.basename(f).split('.')[1]: f for f in sys.argv[2:]}
p = Prodigal(2, os.path.join(out, 'failed.tsv'), out, '_protein.faa', '_protein.fna', '_protein.gff', os.environ.get('FORCE') == '1')
r = p.run(files, {})
for k, v in sorted(r.items()):
    n = sum(1 for l in open(v['aa_gene_path']) if l.startswith('>')) if os.path.exists(v['aa_gene_path']) else -1
    print(k, 'proteins', n, 'tt', v['best_translation_table'])
