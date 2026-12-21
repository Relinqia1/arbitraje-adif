exec(open('/tmp/w/diff.py').read())
import json
pairs=[('2024','2025',C4,C5,P4,P5),('2025','2026',C5,C6,P5,P6)]
rows=[]  # cambios
for ya,yb,A,B,PA,PB in pairs:
    for c in sorted(set(A)|set(B)):
        a=A.get(c); b=B.get(c)
        k=kind(c,B if b else A)
        if k=='CAP': 
            if a is None or b is None: rows.append(dict(periodo=f'{ya}-{yb}',tipo='alta capítulo' if a is None else 'baja capítulo',cod=c,kind=k,grupo=grupo(c),res_antes=(a or {}).get('res',''),res_despues=(b or {}).get('res','')))
            continue
        base=dict(periodo=f'{ya}-{yb}',cod=c,kind=k,grupo=grupo(c),res_antes=(a or {}).get('res',''),res_despues=(b or {}).get('res',''),pre_antes=(a or {}).get('pre'),pre_despues=(b or {}).get('pre'))
        if a is None: rows.append(dict(base,tipo='alta'));continue
        if b is None: rows.append(dict(base,tipo='baja'));continue
        if norm(a['res'])!=norm(b['res']): rows.append(dict(base,tipo='renombre'))
        if k!='PAR' and a['pre'] and b['pre'] and abs(a['pre']-b['pre'])>0.005:
            rows.append(dict(base,tipo='cambio precio',var_pct=round((b['pre']/a['pre']-1)*100,2)))
        if k=='PAR':
            ha,hb=hdr(PA.get(c)),hdr(PB.get(c))
            if ha!=hb:
                det=[]
                da=dict(ha);db=dict(hb)
                for n,o in hb:
                    if n not in da: det.append(f'nuevo parámetro {n}: {o}')
                    else:
                        add=[x for x in o if x not in da[n]]; rem=[x for x in da[n] if x not in o]
                        if add: det.append(f'{n} +{add}')
                        if rem: det.append(f'{n} -{rem}')
                for n,o in ha:
                    if n not in db: det.append(f'quita parámetro {n}')
                rows.append(dict(base,tipo='paramétrico: opciones',detalle='; '.join(det) or 'reordenado/renombrado',comb_antes=ncomb(ha),comb_despues=ncomb(hb)))
            ma,mb=mats(PA.get(c)),mats(PB.get(c))
            if ma!=mb:
                rows.append(dict(base,tipo='paramétrico: recursos',detalle=f'+{sorted(mb-ma)} -{sorted(ma-mb)}'))
            elif body(PA.get(c))!=body(PB.get(c)) and ha==hb:
                rows.append(dict(base,tipo='paramétrico: fórmulas/rendimientos'))
    # descompuestos UD
    if ya=='2025':
        for c in set(D5)&set(D6):
            if kind(c,C6)=='UD' and dict(D5[c])!=dict(D6[c]):
                a,b=dict(D5[c]),dict(D6[c])
                rows.append(dict(periodo='2025-2026',cod=c,kind='UD',grupo=grupo(c),res_antes=C5[c]['res'],res_despues=C6[c]['res'],tipo='descompuesto',detalle=f'+{sorted(set(b)-set(a))} -{sorted(set(a)-set(b))} cant.cambiadas {[k for k in a if k in b and a[k]!=b[k]][:6]}'))
json.dump(rows,open('/tmp/w/cambios.json','w'),ensure_ascii=False)
import pandas as pd
df=pd.DataFrame(rows)
print(pd.crosstab([df.periodo],[df.tipo]))
print(pd.crosstab([df.kind],[df.tipo,df.periodo]))
