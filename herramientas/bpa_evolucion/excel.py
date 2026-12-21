exec(open('/tmp/w/diff.py').read())
import json,pandas as pd
df=pd.DataFrame(json.load(open('/tmp/w/cambios.json')))
fam=pd.read_pickle('/tmp/w/fam26.pkl')
KN={'PAR':'Unidad paramétrica','UD':'Unidad/auxiliar simple','MAT':'Material','MO':'Mano de obra','MQ':'Maquinaria','CAP':'Capítulo'}
df['clase']=df.kind.map(KN)
df['capitulo']=df.cod.str[:1].map({k:v for k,v in caps.items() if len(k)==1})
df['subcapitulo']=df.cod.str[:2].map(caps)
# ---- Resumen
res=pd.crosstab([df.clase,df.tipo],df.periodo).reset_index()
cp=df[df.tipo=='cambio precio']
idx=cp.groupby(['periodo','clase']).var_pct.agg(['count','median','mean']).round(2).reset_index().rename(columns={'count':'nº con cambio','median':'variación mediana %','mean':'variación media %'})
size=pd.DataFrame([{'versión':y,'conceptos':len(C),'paramétricos':sum(1 for c in C if c.endswith('$')),'materiales':sum(1 for c in C if kind(c,C)=='MAT'),'mano de obra':sum(1 for c in C if kind(c,C)=='MO'),'maquinaria':sum(1 for c in C if kind(c,C)=='MQ'),'unidades simples':sum(1 for c in C if kind(c,C)=='UD')} for y,C in Y.items()])
# fechas
rows=[]
for c,v in C6.items():
    k=kind(c,C6)
    if k in ('PAR','UD') and len(v['fec'])==8: rows.append((caps.get(c[:1],c[:1]),int(v['fec'][-4:])))
d=pd.DataFrame(rows,columns=['capítulo','año'])
d['periodo']=pd.cut(d['año'],[1990,2009,2014,2018,2021,2023,2026],labels=['≤2009','2010-14','2015-18','2019-21','2022-23','2024-26'])
fechas=pd.crosstab(d['capítulo'],d.periodo).reset_index()
# %O changes
orows=[]
for c in sorted(set(P5)&set(P6)):
    a=[l for l in body(P5[c]) if l.startswith('%O')]; b=[l for l in body(P6[c]) if l.startswith('%O')]
    if a!=b: orows.append(dict(cod=c,resumen=C6[c]['res'],subcapitulo=caps.get(c[:2]),O_2025=' '.join(a),O_2026=' '.join(b)))
O=pd.DataFrame(orows)
# brechas: families flags
fam['subcapítulo']=fam['sub'].map(caps); fam['capítulo']=fam['cap'].map(caps)
br=fam.groupby('capítulo')[['banda','vol','trab','excep','tunel','sust','tres']].mean().mul(100).round(0).reset_index()
br.columns=['capítulo','% con BANDA DE MANTENIMIENTO','% con CONDICIONES (volumen escaso)','% con TRABAJO (franja)','% con opción EXCEPCIONAL','% con opción TÚNEL','% con opción SUSTITUCIÓN','% con TERCER CARRIL/3 HILOS']
br['nº familias']=fam.groupby('capítulo').size().values
cms=fam[fam.cap=='C'][['cod','subcapítulo','res','trab','excep','banda','vol','tunel','sust','tres']].rename(columns={'res':'resumen','trab':'tiene TRABAJO','excep':'tiene EXCEPCIONAL','banda':'tiene BANDA','vol':'tiene VOLUMEN ESCASO','tunel':'tiene TÚNEL','sust':'tiene SUSTITUCIÓN','tres':'tiene 3 HILOS'})
pickle.dump((res,idx,size,fechas,O,br,cms),open('/tmp/w/tabs.pkl','wb'))
df.to_pickle('/tmp/w/df.pkl')
print(size); print(idx); print(fechas); print(br.to_string())
