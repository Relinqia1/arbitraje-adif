import json,openpyxl
D=json.load(open('/tmp/bpa/descomp.json'))
ref=json.load(open('/mnt/project-files/arbitraje/herramientas/reglas/salida_agujas/referencia_recursos.json'))
wb=openpyxl.load_workbook('/mnt/project-files/arbitraje/bpa_evolucion/BPA_evolucion_2024_2026_y_piezas_nuevas.xlsx',read_only=True)
ch={}
for ws in [wb['Cambios_precio'],wb['Cambios'],wb['Familias_altas_bajas']]:
    for r in ws.iter_rows(min_row=2,values_only=True):
        per,tipo,cl,cap,sub,cod=r[:6]
        ch.setdefault(cod,[]).append((per,tipo,r[8],r[9],r[10],r[11]))
json.dump({k:v for k,v in ch.items()},open('/tmp/bpa/ch.json','w'),default=str)
res={}
for c,v in D.items():
    for r in v:
        k=r['code']
        if k.startswith('%'): continue
        e=res.setdefault(k,dict(desc=r['desc'][:70],ud=r['ud'],p23=r['price'],uses=[]))
        e['uses'].append((c,r['rend']))
def p(k,year):
    rows=ch.get(k,[])
    if year==2025:
        if k in ref: return ref[k][1]
        for per,t,a,b,var,d in rows:
            if per=='2024-2025' and t=='cambio precio': return float(b)
        return None
    if year==2026:
        for per,t,a,b,var,d in rows:
            if per=='2025-2026' and t=='cambio precio': return float(b)
            if per=='2025-2026' and t=='baja': return 'BAJA'
        return p(k,2025)
found=0
for k,e in res.items():
    e['p25']=p(k,2025); e['p26']=p(k,2026); e['ch']=ch.get(k,[])
    if e['p25'] is not None: found+=1
print(len(res),found)
for k,e in sorted(res.items()):
    if e['p25'] is not None and abs(e['p25']-e['p23'])>0.005*e['p23']:
        print(k,e['ud'],e['desc'][:45],e['p23'],e['p25'],e['p26'])
json.dump(res,open('/tmp/bpa/res.json','w'),default=str,ensure_ascii=False)
