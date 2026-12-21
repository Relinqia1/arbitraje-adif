import json, collections
items=json.load(open('items.json'))
ps=[l.split()[0] for l in open('/tmp/dco/ps.txt')]
info={l.split()[0]:l.split() for l in open('/tmp/dco/ps.txt')}
M=collections.defaultdict(dict)
for it in items:
    for lab,v in it['lines']:
        if lab.startswith('PS-'): M[lab][it['code']]=M[lab].get(it['code'],0)+v[-1]
codes=[it['code'] for it in items if any(l[0].startswith('PS-') for l in it['lines'])]
print('labels not in memoria:',set(M)-set(ps))
for c in codes:
    have=[p for p in ps if c in M[p]]; miss=[p for p in ps if c not in M[p]]
    vals=collections.Counter(M[p][c] for p in have)
    print(f"{c}: {len(have)} PS, valores {dict(vals)}; faltan({len(miss)}): {' '.join(miss) if len(miss)<30 else str(len(miss))}")
json.dump({p:M[p] for p in ps},open('matrix.json','w'))
