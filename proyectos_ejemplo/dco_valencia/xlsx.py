import geopandas as gpd, pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
d=gpd.read_file('/tmp/out/dco_valencia_l600.gpkg',layer='dco_pasos_superiores').drop(columns='geometry')
d=d.sort_values(['puntuacion','pk_proyecto'],ascending=[False,True])
cols=[('paso_superior','Paso superior'),('pk_proyecto','PK'),('edificio_tecnico','Edificio técnico'),('provincia','Provincia'),('facilidad','Facilidad'),('puntuacion','Puntuación /100'),
 ('tipo_via_PS','Vía sobre el paso'),('nombre_via','Nombre vía (OSM)'),('entorno','Entorno'),('edif_250m','Edificios a 250 m'),('camino_paralelo_m','Camino paralelo a vía ±200 m (m)'),
 ('red_caminos_500m','Red de caminos 500 m (m)'),('pendiente_media_pct','Pendiente media 100 m (%)'),('desnivel_100m','Desnivel 100 m (m)'),('tipo','Tipo PS'),('armario','Armario'),('lado','Lado'),
 ('p_via','Pts vía /40'),('p_entorno','Pts entorno /15'),('p_acceso_via','Pts acceso /15'),('p_orografia','Pts orografía /10'),('p_tipo_PS','Pts tipo PS /10'),('p_armario','Pts armario /5'),('p_estacion','Pts fuera estación /5'),
 ('lon','Lon'),('lat','Lat'),('google_maps','Google Maps')]
wb=Workbook(); ws=wb.active; ws.title='Ranking DCO'
H=Font(bold=True,color='FFFFFF'); HF=PatternFill('solid',fgColor='1F3864')
fill={'Fácil':'C6EFCE','Media':'FFEB9C','Difícil':'FFC7CE'}
ws.append([c[1] for c in cols])
for c in ws[1]: c.font=H; c.fill=HF; c.alignment=Alignment(wrap_text=True,vertical='center')
for _,r in d.iterrows():
    ws.append([r[c[0]] if pd.notna(r[c[0]]) else None for c in cols])
    row=ws.max_row
    ws.cell(row,5).fill=PatternFill('solid',fgColor=fill[r['facilidad']])
    g=ws.cell(row,len(cols)); g.hyperlink=r['google_maps']; g.value='Abrir'; g.font=Font(color='0563C1',underline='single')
for i,w in enumerate([12,8,22,10,9,9,22,30,11,9,12,12,10,9,7,9,5]+[7]*7+[9,9,8],1): ws.column_dimensions[get_column_letter(i)].width=w
ws.row_dimensions[1].height=45; ws.freeze_panes='B2'; ws.auto_filter.ref=ws.dimensions
r2=wb.create_sheet('Resumen por ET')
p=pd.crosstab(d.edificio_tecnico,d.facilidad).reindex(columns=['Fácil','Media','Difícil'],fill_value=0)
order=d.groupby('edificio_tecnico').pk_proyecto.min().sort_values().index
p=p.loc[order]; r2.append(['Edificio técnico','Fácil','Media','Difícil','Total'])
for c in r2[1]: c.font=H; c.fill=HF
for et,row in p.iterrows(): r2.append([et,*map(int,row.values),int(row.sum())])
r2.append(['TOTAL',*[int(p[c].sum()) for c in p.columns],int(p.values.sum())]); r2.column_dimensions['A'].width=28
c3=wb.create_sheet('Criterios')
txt=[('Puntuación de facilidad de ejecución por entorno (0-100). Más alta = más fácil.',),
('',),('Criterio','Puntos','Cómo se mide'),
('Vía sobre el paso superior','40','Camino/vía local o agrícola 40; calle 30; carretera local 25; autonómica 15; principal 8; nacional/autovía 3; autopista 0. Refleja la dificultad de cortar o desviar el tráfico y de coordinar con el titular de la vía.'),
('Entorno','15','Edificios a menos de 250 m (Overture Maps): rural (<15) 15; periurbano (15-79) 8; urbano (80 o más) 0.'),
('Acceso a nivel de vía','15','Metros de camino o vía de servicio que corren paralelos a la vía (a menos de 40 m del eje) en ±200 m del paso: 100 m o más 15; 30-99 m 8; menos 0. Sirve para llegar con vehículo al pie del paso, al armario y a la canaleta.'),
('Orografía','10','Pendiente media del terreno en 100 m (MDT Copernicus 30 m): <6 % 10; 6-12 % 5; >12 % 0.'),
('Tipo de PS (Tabla 2 de la Memoria)','10','C1 10; C2 7; C3 5; C4 3; C5 2; C6 0 (más longitud a cubrir = más paneles pivotantes).'),
('Armario','5','Pilar 5; pedestal 0 (el pedestal necesita cimentación).'),
('Fuera de estación','5','Tipo sin "b" 5; con "b" (entre señales de entrada de una estación) 0.'),
('',),('Clases: Fácil 80-100; Media 60-79; Difícil menos de 60.',),
('',),('Cómo se situó cada DCO',),
('Eje de la L600 tomado de OpenStreetMap (vía Overture Maps, release 2026-12-16), calibrado con los PK del proyecto (Apéndice 1 de la Memoria) y ajustado al cruce real carretera-vía más próximo. Los 97 pasos se han ajustado a un puente a menos de 62 m del PK previsto (la mayoría a menos de 10 m).',),
('En Castellón hay una ecuación de PK de unos 4 km (variante soterrada): está tenida en cuenta.',),
('Limitaciones: las clases de vía y los caminos vienen de OSM y pueden estar incompletos; no se ha visitado ningún punto. Revisar con la ortofoto PNOA antes de decidir.',)]
for t in txt: c3.append(list(t))
c3['A1'].font=Font(bold=True,size=12); 
for c in c3[3]: c.font=H; c.fill=HF
c3.column_dimensions['A'].width=34; c3.column_dimensions['B'].width=8; c3.column_dimensions['C'].width=110
for row in c3.iter_rows(min_row=4,max_row=10):
    for c in row: c.alignment=Alignment(wrap_text=True,vertical='top')
wb.save('/tmp/out/DCO_Valencia_ranking_facilidad.xlsx')
print(p)
