"""Read each test file with pyteomics.peff.IndexedPEFF and pyteomics.fasta.read."""
import sys, pyteomics
from pyteomics import peff, fasta
print("pyteomics", pyteomics.__version__ if hasattr(pyteomics,'__version__') else '')
for path in sys.argv[1:]:
    print("==", path)
    for ic in (False, True):
        try:
            r = peff.IndexedPEFF(path, ignore_comments=ic)
            ents = list(r)
            print(f"  IndexedPEFF(ignore_comments={ic}): OK version={r.version} blocks={len(r.header_blocks)} "
                  f"NumberOfEntries(sum)={r.number_of_entries} entries_read={len(ents)} comments={len(r.comments)}")
            for b in r.header_blocks: print("    block keys:", list(b.keys()))
            for d, s in ents:
                print(f"    {d.get('Prefix','?')}:{d.get('Tag', d.get('DbUniqueId','?'))} len={len(s)} Length={d.get('Length')} ';' in seq={';' in s} keys={sorted(k for k in d.keys())[:12]}")
        except Exception as e:
            print(f"  IndexedPEFF(ignore_comments={ic}): {type(e).__name__}: {e}")
    try:
        ents = list(fasta.read(path, ignore_comments=True))
        print(f"  fasta.read(ignore_comments=True): {len(ents)} entries; first description={ents[0].description[:50]!r} seqlens={[len(e.sequence) for e in ents]}")
    except Exception as e:
        print(f"  fasta.read: {type(e).__name__}: {e}")
