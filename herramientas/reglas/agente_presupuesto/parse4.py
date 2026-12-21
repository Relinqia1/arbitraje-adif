import json,re
items=json.load(open('/tmp/an/items.json')); codes=[i['code'] for i in items]
L=[l.strip() for l in open('/tmp/dco/an4_raw.txt')]
f=lambda s:float(s.replace('.','').replace(',','.'))
END=re.compile(r'(-?[\d\.]+,\d+) € (-?[\d\.]*,?\d+) (-?[\d\.]+,\d+) €$')
RS=re.compile(r'^((?:%[A-Z]+\d+)|(?:[A-Z]{2}[A-Z0-9]*\d[A-Z0-9]*))\s*(\S*)\s*(.*)$')
out={}
for c in codes:
    idx=[i for i,l in enumerate(L) if l==c or l.startswith(c+' ')]
    i=idx[0]; res=[]; cur=None; started=False
    for j in range(i+1,len(L)):
        l=L[j]
        if l.startswith('Total partida'): break
        if l.startswith('Clase ') or l.startswith('Otros '): continue
        m=RS.match(l)
        if m and (m.group(1).startswith(('MO','MN','MQ','MP','AU','%','UO','UN','CI','CA','CL','PB','TC','TF','OE','EZ','AO','CO','GB','GA','PN','RK','CH','CN','AR','MS')) ) and len(m.group(1))>=6 and m.group(1)!=c:
            cur=[m.group(1),m.group(2),m.group(3)]; started=True
        elif cur is not None:
            cur[2]+=' '+l
        if cur is not None:
            e=END.search(cur[2])
            if e:
                desc=cur[2][:e.start()].strip()
                try: rend=f(e.group(2)) if ',' in e.group(2) else float(e.group(2))
                except: rend=None
                res.append(dict(code=cur[0],ud=cur[1],desc=desc,price=f(e.group(1)),rend=rend,imp=f(e.group(3))))
                cur=None
    out[c]=res
json.dump(out,open('/tmp/bpa/descomp.json','w'),ensure_ascii=False)
n=sum(len(v) for v in out.values()); print(n, sum(1 for v in out.values() if not v))
P=json.load(open('/tmp/an/prices.json'))
bad=[]
for c,v in out.items():
    s=sum(r['imp'] for r in v)
    if abs(s-P[c][1])>0.03*P[c][1]+0.05: bad.append((c,round(s,2),P[c][1]))
print(len(bad),bad[:15])
