"""Make test data from a plain single-record genome FASTA (deterministic).
contigs.fa: genome split into 12 contigs + a 60 kb near-duplicate haplotig;
hifi.fq: 20x 10 kb reads, 0.3% subs; sr_1/2.fq: 30x 150bp pairs (insert 400, 0.2% subs);
hic.bed: 200k Hi-C pairs on the contigs (power-law distance), BED6 name-paired."""
import random, sys
random.seed(42)
g = ''.join(l.strip() for l in open(sys.argv[1]) if not l.startswith(('>', ';'))).upper()
out = sys.argv[2]
G = len(g)
cuts = sorted(random.sample(range(200000, G - 200000), 11))
b = [0] + cuts + [G]
ctg = [(f'ctg{i+1}', g[b[i]:b[i+1]]) for i in range(len(b) - 1)]
def mut(s, r):
    s = list(s)
    for i in range(len(s)):
        if random.random() < r: s[i] = random.choice('ACGT'.replace(s[i], '') or 'A')
    return ''.join(s)
hap = mut(ctg[3][1][10000:70000], 0.005)
ctg.append(('ctg13_hap', hap))
rc = str.maketrans('ACGT', 'TGCA')
with open(f'{out}/contigs.fa', 'w') as f:
    for n, s in ctg:
        f.write(f'>{n}\n' + '\n'.join(s[i:i+80] for i in range(0, len(s), 80)) + '\n')
with open(f'{out}/hifi.fq', 'w') as f:
    for k in range(G * 20 // 10000):
        p = random.randrange(0, G - 10000); s = mut(g[p:p+10000], 0.003)
        if random.random() < .5: s = s.translate(rc)[::-1]
        f.write(f'@h{k}\n{s}\n+\n' + 'I' * len(s) + '\n')
with open(f'{out}/sr_1.fq', 'w') as f1, open(f'{out}/sr_2.fq', 'w') as f2:
    for k in range(G * 30 // 300):
        p = random.randrange(0, G - 400); fr = g[p:p+400]
        a = mut(fr[:150], .002); c = mut(fr[-150:].translate(rc)[::-1], .002)
        f1.write(f'@s{k}/1\n{a}\n+\n' + 'I' * 150 + '\n'); f2.write(f'@s{k}/2\n{c}\n+\n' + 'I' * 150 + '\n')
# Hi-C: positions on genome mapped to contigs
starts = b[:-1]
import bisect
def loc(p):
    i = bisect.bisect_right(starts, p) - 1
    return ctg[i][0], p - starts[i]
with open(f'{out}/hic.bed', 'w') as f:
    for k in range(200000):
        p = random.randrange(0, G - 100)
        d = int(1000 * (random.paretovariate(0.8)))
        q = (p + d) % (G - 100)
        for j, x in ((1, p), (2, q)):
            c, o = loc(x); f.write(f'{c}\t{o}\t{o+100}\tp{k}/{j}\t60\t+\n')
