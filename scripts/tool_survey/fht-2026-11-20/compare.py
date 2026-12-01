#!/usr/bin/env python3
"""compare.py TOOL: compare every file under runs/TOOL/plain with semi and fht."""
import sys, os, filecmp, gzip
S = os.path.expanduser('~/.cache/fht-survey/runs')
tool = sys.argv[1]
base = os.path.join(S, tool, 'plain')
files = []
for root, _, fs in os.walk(base):
    for f in fs:
        files.append(os.path.relpath(os.path.join(root, f), base))
files.sort()
for v in ('semi', 'fht'):
    other = os.path.join(S, tool, v)
    ofiles = set()
    for root, _, fs in os.walk(other):
        for f in fs:
            ofiles.add(os.path.relpath(os.path.join(root, f), other))
    same, diff, miss = [], [], []
    for f in files:
        if f == 'transcripts.fa':
            continue
        p = os.path.join(other, f)
        if not os.path.exists(p):
            miss.append(f)
        elif filecmp.cmp(os.path.join(base, f), p, shallow=False):
            same.append(f)
        else:
            diff.append(f)
    extra = sorted(ofiles - set(files))
    print(f'== {tool} {v}: {len(same)} identical, {len(diff)} differ, {len(miss)} missing, {len(extra)} extra')
    for f in diff: print('  DIFF', f)
    for f in miss[:30]: print('  MISSING', f)
    for f in extra[:30]: print('  EXTRA', f)
