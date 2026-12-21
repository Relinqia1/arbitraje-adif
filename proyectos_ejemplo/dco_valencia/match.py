import json, numpy as np
o=json.load(open('crossings.json'))
bad={'footway','cycleway','steps','path','pedestrian','bridleway'}
cand=[c for c in o if c['cls'] not in bad and not c['tunnel'] and c['level']>=0]
for c in cand: c['strong']=c['bridge'] or c['level']>0
ps=[]
for l in open('/tmp/dco/ps.txt'):
    t=l.split()
    ps.append(dict(ps=t[0],pk=float(t[1].replace(',','.')),et=' '.join(t[2:-3]),lado=t[-3],tipo=t[-2],armario=t[-1]))
ps.sort(key=lambda p:(p['pk'],p['ps']))
anc=[(0,9.70),(19.293,9.66),(26.642,9.72),(33.383,9.70),(42.687,9.70),(52.066,9.70),(66.343,9.71),(67.6,9.71),(67.7,5.65),(69.0,5.65),(82.103,5.68),(90.764,5.59),(105.529,5.93),(119.495,5.92),(140.784,5.58),(146.757,5.57),(162.186,5.56),(185.18,5.57),(207.332,5.49),(220,5.49)]
def off(pk,anc):
    a=np.array(anc); return np.interp(pk,a[:,0],a[:,1])
def snap(anc,tol=0.35):
    res=[]
    for p in ps:
        pred=(p['pk']-off(p['pk'],anc))*1000
        best=None
        for c in cand:
            d=abs(c['ch']-pred)
            if d>tol*1000: continue
            s=d - (150 if c['strong'] else 0)
            if best is None or s<best[0]: best=(s,c,d)
        res.append((p,pred,best))
    return res
res=snap(anc)
# refine: anchors from strong matches with d<120
for it in range(2):
    a2=[(0,9.70)]+[(p['pk'],p['pk']-b[1]['ch']/1000) for p,pr,b in res if b and b[1]['strong'] and b[2]<150]+[(220,5.49)]
    a2.sort()
    # median filter offsets
    v=np.array([x[1] for x in a2]); 
    med=np.array([np.median(v[max(0,i-2):i+3]) for i in range(len(v))])
    a2=[(x[0],m) for x,m in zip(a2,med)]
    # keep jump at Castellon
    a2=[x for x in a2 if not (66.4<x[0]<69.1)]+[(66.343,9.71),(67.6,9.71),(67.7,5.65),(69.0,5.65)]; a2.sort()
    res=snap(a2,0.3)
out=[]
for p,pred,b in res:
    if b: c=b[1]; out.append(dict(**p,ch=c['ch'],x=c['x'],y=c['y'],via=c['cls'],nombre_via=c['name'],puente_osm=c['strong'],desvio_m=round(b[2]),metodo='ajustado a cruce'))
    else: out.append(dict(**p,ch=pred,x=None,y=None,via=None,nombre_via=None,puente_osm=False,desvio_m=None,metodo='solo PK'))
    print(p['ps'],p['et'][:12],round(pred/1000,3), (round(b[1]['ch']/1000,3),b[1]['cls'],b[1]['strong'],round(b[2]),b[1]['name']) if b else 'NO MATCH')
json.dump(out,open('dco_match.json','w'),ensure_ascii=False)
