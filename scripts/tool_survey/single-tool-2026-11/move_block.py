"""Move the leading ;~ block of an FHP file to just before the first '>' line and
recompute the SHA-512/256 checksum (FORMAT.md R1-R4). Usage: move_block.py IN OUT"""
import sys, hashlib, base64, re
lines = open(sys.argv[1], 'rb').read().splitlines(keepends=True)
fhp = [l for l in lines if l.startswith(b';~')]
rest = [l for l in lines if not l.startswith(b';~')]
i = next(k for k, l in enumerate(rest) if l.startswith(b'>'))
out = rest[:i] + fhp + rest[i:]
h = hashlib.new('sha512_256')
for l in out:
    if not re.match(rb';~checksum:', l):
        h.update(l)
digest = base64.b64encode(h.digest())
out = [re.sub(rb'^(;~checksum: ).*', rb'\g<1>' + digest, l) if l.startswith(b';~checksum:') else l for l in out]
open(sys.argv[2], 'wb').write(b''.join(out))
print(digest.decode())
