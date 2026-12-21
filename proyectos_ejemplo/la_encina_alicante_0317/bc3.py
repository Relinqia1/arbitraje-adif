import re,sys,json
txt=open(sys.argv[1],encoding='utf-8').read().replace('\r\n','\n')
recs=[r for r in re.split(r'\n?~',txt) if r]
C={};D={};M={};T={}
for r in recs:
    f=r.split('|')
    t=f[0]
    if t=='C':
        code=f[1].split('\\')[0]
        C[code]=dict(unit=f[2],res=f[3],price=float((f[4].split('\\')[0] or 0)),tipo=f[6] if len(f)>6 else '')
    elif t=='D':
        code=f[1]; parts=f[2].split('\\'); ch=[]
        for i in range(0,len(parts)-2,3):
            if parts[i]: ch.append((parts[i],float(parts[i+1] or 1),float(parts[i+2] or 0)))
        D[code]=ch
    elif t=='M':
        par,child=f[1].split('\\'); pos=f[2]; tot=float(f[3] or 0)
        lines=f[4].split('\\') if len(f)>4 else []
        L=[]
        for i in range(0,len(lines)-5,6):
            L.append(dict(tipo=lines[i],com=lines[i+1],n=lines[i+2],l=lines[i+3],a=lines[i+4],h=lines[i+5]))
        M[(par,child)]=dict(pos=pos,tot=tot,lines=L)
    elif t=='T':
        T[f[1]]=f[2]
root=[k for k in C if k.endswith('##')][0]
rows=[]
def walk(code,path):
    for ch,fac,q in D.get(code,[]):
        key=ch
        if ch.endswith('#') or ch in D and ch.endswith('#'):
            walk(ch,path+[(ch.rstrip('#'),C.get(ch,{}).get('res',''))])
        else:
            c=C.get(ch,{})
            m=M.get((code.rstrip('#')+'#' if not code.endswith('#') else code, ch)) or M.get((code,ch)) or {}
            rows.append(dict(cap=path[0][0] if path else '',cap_t=path[0][1] if path else '',sub=path[-1][0] if len(path)>1 else '',sub_t=path[-1][1] if len(path)>1 else '',
              code=ch,unit=c.get('unit',''),res=c.get('res',''),price=c.get('price',0),qty=q,imp=round(q*c.get('price',0),2),lines=m.get('lines',[]),texto=T.get(ch,'')[:1500]))
walk(root,[])
json.dump(rows,open(sys.argv[2],'w'),ensure_ascii=False)
print(C[root]['res'],C[root]['price'],len(rows))
import collections
cap=collections.OrderedDict()
for r in rows: cap.setdefault((r['cap'],r['cap_t']),0); cap[(r['cap'],r['cap_t'])]+=r['imp']
for k,v in cap.items(): print(k,round(v,2))
