import re, json
L=open('/tmp/dco/pres_raw.txt').read().split('\n')
end=[i for i,l in enumerate(L) if l.startswith('2.CUADRO DE PRECIOS')][0]
L=L[:end]
skip=re.compile(r'^(MEDICIONES|PROYECTO CONSTRUCTIVO|CÓDIGO RESUMEN|PÁGINA \d+)')
hdr=re.compile(r'^([A-Z][A-Z0-9]{2,}[a-z0-9]*) (m|ud|u|m2|m3|kg|h|pa|PA|ml|t|Ud|UD|km|mes|d|l|M) (.*)$')
cap=re.compile(r'^(\d{2}(?:\.\d{2})*) ([A-ZÁÉÍÓÚÑ].*)$')
num=r'-?[\d\.]+,\d+|-?\d+'
items=[];cur=None;chap={}
for l in L:
    l=l.strip()
    if not l or skip.match(l): continue
    m=cap.match(l)
    if m and not hdr.match(l):
        chap[m.group(1).count('.')]=m.group(1)+' '+m.group(2)
        for k in list(chap):
            if k>m.group(1).count('.'): del chap[k]
        continue
    m=hdr.match(l)
    if m:
        cur=dict(code=m.group(1),ud=m.group(2),title=m.group(3),desc=[],lines=[],total=None,chap=chap.get(2) or chap.get(1)); items.append(cur); continue
    if cur is None: continue
    if l.startswith('____'): cur['_t']=True; continue
    if cur.get('_t') and re.fullmatch(num,l):
        cur['total']=float(l.replace('.','').replace(',','.')); cur['_t']=False; continue
    mm=re.match(r'^(.*?)((?: (?:'+num+r'))+)$',l)
    if mm and (mm.group(1).startswith('PS-') or len(mm.group(2).split())>=2):
        vals=[float(v.replace('.','').replace(',','.')) for v in mm.group(2).split()]
        cur['lines'].append((mm.group(1).strip(),vals))
    else:
        if not cur['lines']: cur['desc'].append(l)
json.dump(items,open('items.json','w'),ensure_ascii=False)
print(len(items))
for it in items:
    nps=len({x[0] for x in it['lines'] if x[0].startswith('PS-')})
    print(it['code'],it['ud'],it['total'],nps,it['title'][:80],'|',(it['chap'] or '')[:40])
