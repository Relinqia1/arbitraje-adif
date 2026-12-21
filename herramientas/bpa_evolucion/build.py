import pickle,pandas as pd
exec(open('/tmp/w/cand.py').read())
res,idx,size,fechas,O,br,cms=pickle.load(open('/tmp/w/tabs.pkl','rb'))
df=pd.read_pickle('/tmp/w/df.pkl')
cols=['periodo','tipo','clase','capitulo','subcapitulo','cod','res_antes','res_despues','pre_antes','pre_despues','var_pct','detalle','comb_antes','comb_despues']
ch=df[cols].rename(columns={'cod':'código','res_antes':'resumen antes','res_despues':'resumen después','pre_antes':'precio antes','pre_despues':'precio después','var_pct':'variación %','comb_antes':'combinaciones antes','comb_despues':'combinaciones después'})
fam=ch[(ch.clase.isin(['Unidad paramétrica','Unidad/auxiliar simple']))&(ch.tipo.isin(['alta','baja']))]
precios=ch[ch.tipo=='cambio precio']
otros=ch[ch.tipo!='cambio precio']
out='/mnt/project-files/arbitraje/bpa_evolucion/BPA_evolucion_2024_2026_y_piezas_nuevas.xlsx'
with pd.ExcelWriter(out,engine='openpyxl') as w:
    pd.DataFrame({'Evolución de la Base de Precios de Adif 2024 → 2025 → 2026':[
     'Fuentes: BPA_2024_v2.men (Menfis), BPA_2025.bc3 y BPA_2026.bc3 de 02_Bases_de_Precios_Historicos\\01_Cuadros_de_Precios_ADIF.',
     'Hojas: Patrones (10 patrones), Piezas_nuevas (16 candidatos), Resumen, Brechas_por_capitulo, Brechas_CMS, Coef_banda_2026, Antiguedad_familias, Familias_altas_bajas, Cambios (sin precios), Cambios_precio.',
     'Código propuesto según el criterio ya usado en el proyecto (NAG 9-0-0.0): variante de familia BPA con dígito 10 = Z; material nuevo con 7º carácter W; sin familia, código de capítulo + W.',
     'Los precios de las unidades paramétricas no están en el BC3 (se calculan): sus cambios se miden por opciones, recursos y fórmulas.',
     'Antigüedad: fecha que trae cada concepto en el BC3 2026; no siempre se actualiza cuando cambia la fórmula.']}).to_excel(w,sheet_name='LEEME',index=False)
    P.to_excel(w,sheet_name='Patrones',index=False)
    Cd.to_excel(w,sheet_name='Piezas_nuevas',index=False)
    size.to_excel(w,sheet_name='Resumen',index=False)
    res.to_excel(w,sheet_name='Resumen',index=False,startrow=6)
    idx.to_excel(w,sheet_name='Resumen',index=False,startrow=6+len(res)+3)
    br.to_excel(w,sheet_name='Brechas_por_capitulo',index=False)
    cms.to_excel(w,sheet_name='Brechas_CMS',index=False)
    O.to_excel(w,sheet_name='Coef_banda_2026',index=False)
    fechas.to_excel(w,sheet_name='Antiguedad_familias',index=False)
    fam.to_excel(w,sheet_name='Familias_altas_bajas',index=False)
    otros.to_excel(w,sheet_name='Cambios',index=False)
    precios.to_excel(w,sheet_name='Cambios_precio',index=False)
from openpyxl import load_workbook
from openpyxl.styles import Font,Alignment,PatternFill
wb=load_workbook(out)
for ws in wb:
    for c in ws[1]: c.font=Font(bold=True,color='FFFFFF'); c.fill=PatternFill('solid',fgColor='1F4E79'); c.alignment=Alignment(wrap_text=True,vertical='top')
    ws.freeze_panes='A2'
    for col in ws.columns:
        L=max(len(str(c.value or '')) for c in list(col)[:200]); ws.column_dimensions[col[0].column_letter].width=min(max(10,L*0.9),60)
    if ws.title in ('Patrones','Piezas_nuevas','LEEME'):
        for row in ws.iter_rows(min_row=2):
            for c in row: c.alignment=Alignment(wrap_text=True,vertical='top')
    if ws.max_row>1: ws.auto_filter.ref=ws.dimensions
wb['LEEME'].column_dimensions['A'].width=150
wb.save(out)
print('ok',len(otros),len(precios))
