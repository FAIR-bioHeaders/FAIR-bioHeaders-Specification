#!/usr/bin/env python3
"""qcmp.py A B namecol lencol valcol [skip_header]: compare quant tables by transcript name."""
import sys, math
def load(p, n, l, v):
    d = {}
    with open(p) as f:
        next(f)
        for line in f:
            x = line.rstrip('\n').split('\t')
            d[x[n]] = (x[l], float(x[v]))
    return d
a, b = load(sys.argv[1], *map(int, sys.argv[3:6])), load(sys.argv[2], *map(int, sys.argv[3:6]))
only_a, only_b = set(a) - set(b), set(b) - set(a)
common = sorted(set(a) & set(b))
lendiff = sum(a[k][0] != b[k][0] for k in common)
va = [a[k][1] for k in common]; vb = [b[k][1] for k in common]
ma, mb = sum(va)/len(va), sum(vb)/len(vb)
cov = sum((x-ma)*(y-mb) for x, y in zip(va, vb))
r = cov / math.sqrt(sum((x-ma)**2 for x in va) * sum((y-mb)**2 for y in vb))
maxd = max(abs(x-y) for x, y in zip(va, vb))
ndiff = sum(abs(x-y) > 1e-6 for x, y in zip(va, vb))
print(f'rows {len(a)} vs {len(b)}; only_in_A {sorted(only_a)[:3]} only_in_B {sorted(only_b)[:3]}; length_diffs {lendiff}; value_diffs {ndiff}; max_abs_diff {maxd:.3f}; sum {sum(va):.1f} vs {sum(vb):.1f}; r={r:.6f}')
