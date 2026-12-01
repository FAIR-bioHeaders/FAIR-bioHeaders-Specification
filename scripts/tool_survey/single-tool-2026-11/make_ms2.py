"""Write a tiny synthetic MS2 file with b/y ions (charge 2 precursors).
Usage: make_ms2.py OUT PEPTIDE[+DELTA@POS] ...   (POS is 1-based within the peptide)"""
import sys
from pyteomics import mass
P = 1.007276
out = ["H\tExtractor\tsynthetic (FHP issue 20 test)"]
for i, arg in enumerate(sys.argv[2:], 1):
    pep, delta, pos = arg, 0.0, None
    if '+' in arg:
        pep, rest = arg.split('+')
        d, pos = rest.split('@'); delta, pos = float(d), int(pos)
    M = mass.calculate_mass(sequence=pep) + delta
    out += [f"S\t{i}\t{i}\t{(M + 2*P)/2:.5f}", f"Z\t2\t{M + P:.5f}"]
    ions = []
    for k in range(1, len(pep)):
        b = mass.fast_mass(pep[:k], ion_type='b', charge=1) + (delta if pos and pos <= k else 0)
        y = mass.fast_mass(pep[k:], ion_type='y', charge=1) + (delta if pos and pos > k else 0)
        ions += [b, y]
    out += [f"{m:.4f}\t1000.0" for m in sorted(ions)]
open(sys.argv[1], 'w').write("\n".join(out) + "\n")
