import json,re,unicodedata,collections,sys
def norm(s):
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()
    return re.sub(r'\s+',' ',s.replace('´',"'")).strip()
ST=[('BIF',r'bif\.? ?la encina(?!-alicante| - alicante)|bifurcacion la encina'),
    ('TRAMO',r'la encina ?- ?alicante|bif\. la encina-alicante'),
    ('LA_ENCINA','^la encina|cc la encina$'),
    ('CAUDETE','caudete'),('SUB_VILLENA','subestacion villena'),('VILLENA','villena'),('SAX','^sax|anden sax'),
    ('NOVELDA','novelda'),('SUB_ELDA','subestacion elda'),('TUN_ELDA','tunel (de )?elda'),('ELDA','elda'),('MONOVAR','monovar'),
    ('SUB_MONFORTE','subestacion monforte'),('MONFORTE','monforte'),('AGOST','agost'),('SANT_VICENT','s[ae]n[t]? vi[n]?cen[tc]'),
    ('PUENTE_VINALOPO','vinalopo'),('TUN_ALICANTE','inicio tunel|final tunel|tunel cercano'),]
def loc_of(com):
    c=norm(com)
    for k,p in ST:
        if re.search(p,c): return k
    return None
def qty(l):
    v=None
    for k in ('n','l','a','h'):
        x=l[k].strip()
        if x:
            try: f=float(x)
            except: continue
            v=f if v is None else v*f
    return v or 0.0
R=json.load(open(sys.argv[1]))
out=[]
for r in R:
    ctx=None; acc=collections.OrderedDict(); det=collections.defaultdict(list)
    for l in r['lines']:
        L=loc_of(l['com']); q=qty(l)
        if L: ctx=L
        key=L or ctx or 'GLOBAL'
        if q: acc[key]=acc.get(key,0)+q; det[key].append(l['com'])
    if not r['lines']: acc['GLOBAL']=r['qty']
    s=sum(acc.values())
    r2=dict(r); r2['reparto']=acc; r2['detalle']={k:v for k,v in det.items()}; r2['suma_lineas']=s
    out.append(r2)
json.dump(out,open(sys.argv[2],'w'),ensure_ascii=False)
tot=collections.Counter(); imp=collections.Counter()
for r in out:
    for k,v in r['reparto'].items(): tot[k]+=1; imp[k]+=v*r['price']
for k in imp: print(k,tot[k],round(imp[k]))
bad=[r for r in out if abs(r['suma_lineas']-r['qty'])>0.01*max(1,r['qty'])]
print('descuadres medicion', len(bad))
for r in bad[:30]: print(r['code'],r['qty'],r['suma_lineas'],r['res'][:60])
