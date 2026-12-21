import json
D=json.load(open('descomp.json')); R=json.load(open('res.json')); P=json.load(open('/tmp/an/prices.json'))
items={i['code']:i for i in json.load(open('/tmp/an/items.json'))}
out=[]; T={'23':0,'25':0,'26':0}
cls=lambda k:'MO' if k.startswith('MO') else 'MQ' if k.startswith('MQ') else 'MAT'
byc={}
for c,v in D.items():
    q,pr,imp=P[c]
    base=sum(r['imp'] for r in v if not r['code'].startswith('%'))
    if base==0: out.append((c,q,pr,imp,None,None,'sin descompuesto')); T['23']+=imp;T['25']+=imp;T['26']+=imp; continue
    s25=s26=0; bajas=[]
    for r in v:
        k=r['code']
        if k.startswith('%'): continue
        e=R[k]; rend=r['imp']/r['price'] if r['price'] else 0
        p25=e['p25'] if isinstance(e['p25'],(int,float)) else r['price']
        p26=e['p26'] if isinstance(e['p26'],(int,float)) else (r['price'] if e['p26'] is None else p25)
        if e['p26']=='BAJA': bajas.append(k)
        s25+=rend*p25; s26+=rend*p26
        byc.setdefault(cls(k),[0,0,0]); x=byc[cls(k)]; x[0]+=q*r['imp']*pr/base; x[1]+=q*rend*p25*pr/base; x[2]+=q*rend*p26*pr/base
    f25=s25/base; f26=s26/base
    out.append((c,q,pr,imp,f25,f26,','.join(bajas)))
    T['23']+=imp; T['25']+=imp*f25; T['26']+=imp*f26
print({k:round(v) for k,v in T.items()})
print({k:[round(x) for x in v] for k,v in byc.items()})
for o in sorted(out,key=lambda o:-(o[3]*((o[5] or 1)-1))) [:20]:
    print(o[0],round(o[3]), o[4] and round((o[4]-1)*100,1), o[5] and round((o[5]-1)*100,1), round(o[3]*((o[5] or 1)-1)), o[6], items[o[0]]['title'][:50])
json.dump(out,open('imp.json','w'))
