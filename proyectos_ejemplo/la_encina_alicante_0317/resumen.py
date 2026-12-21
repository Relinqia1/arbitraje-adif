import json,collections,openpyxl
from openpyxl.styles import Font,PatternFill,Alignment
R=json.load(open('/home/user/p317/partidas_loc.json'))
NAME={'LA_ENCINA':'La Encina','BIF':'Bif. La Encina','CAUDETE':'Caudete','VILLENA':'Villena','SUB_VILLENA':'Sub. Villena','SAX':'Sax','TUN_ELDA':'Túnel Elda','ELDA':'Elda-Petrer','SUB_ELDA':'Sub. Elda','MONOVAR':'Monóvar','PUENTE_VINALOPO':'Ptes. Vinalopó','NOVELDA':'Novelda','MONFORTE':'Monforte','SUB_MONFORTE':'Sub. Monforte','AGOST':'Agost','SANT_VICENT':'Sant Vicent','TUN_ALICANTE':'Túnel Alicante','TRAMO':'Todo el tramo','GLOBAL':'Sin ubicación'}
ORD=list(NAME)
M=collections.defaultdict(float); caps=collections.OrderedDict()
for r in R:
    caps[r['cap']]=r['cap_t']
    for k,q in r['reparto'].items(): M[(r['cap'],k)]+=q*r['price']
wb=openpyxl.Workbook(); ws=wb.active; ws.title='Capítulo x ubicación (€)'
ws.append(['Cap.','Capítulo']+[NAME[k] for k in ORD]+['TOTAL'])
for c,t in caps.items():
    row=[c,t]+[round(M[(c,k)],2) or None for k in ORD]; row.append(round(sum(M[(c,k)] for k in ORD),2)); ws.append(row)
ws.append(['','TOTAL']+[round(sum(M[(c,k)] for c in caps),2) for k in ORD]+[round(sum(M.values()),2)])
for cell in ws[1]: cell.font=Font(bold=True,color='FFFFFF'); cell.fill=PatternFill('solid',fgColor='1F4E78'); cell.alignment=Alignment(wrap_text=True)
for row in ws.iter_rows(min_row=2,min_col=3):
    for c in row: c.number_format='#,##0'
ws.column_dimensions['B'].width=42
for i in range(3,3+len(ORD)+1): ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width=12
ws.freeze_panes='C2'
ws2=wb.create_sheet('Partidas x ubicación')
ws2.append(['Cap.','Subcap.','Código','Ud','Resumen','Precio','Ubicación','Cantidad','Importe','Líneas de medición'])
for r in R:
    for k,q in r['reparto'].items():
        ws2.append([r['cap'],r['sub'],r['code'],r['unit'],r['res'],r['price'],NAME[k],q,round(q*r['price'],2),'; '.join(r['detalle'].get(k,[]))[:500]])
for cell in ws2[1]: cell.font=Font(bold=True)
ws2.auto_filter.ref=ws2.dimensions; ws2.freeze_panes='A2'; ws2.column_dimensions['E'].width=70
wb.save('/home/user/out/Alcance_0317_por_capitulo_y_ubicacion.xlsx')
for c,t in caps.items(): print(c,t,round(sum(M[(c,k)] for k in ORD)))
