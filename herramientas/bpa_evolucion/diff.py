import pickle,re
from collections import Counter,defaultdict
C4,P4,(C5,D5,P5,T5),(C6,D6,P6,T6)=pickle.load(open('/tmp/w/all.pkl','rb'))
def kind(c,C):
    v=C[c]
    if c.endswith('$'): return 'PAR'
    if v['raw'].endswith('#') or v.get('tip')=='1' and 'ide' in v: return 'CAP'
    if re.match(r'^MO',c): return 'MO'
    if re.match(r'^MQ',c): return 'MQ'
    if re.match(r'^M[NPT]',c): return 'MAT'
    return 'UD'   # unidad con descompuesto u otro
Y={'2024':C4,'2025':C5,'2026':C6}
caps={}
for C in (C4,C5,C6):
    for v in C.values():
        if kind(v['cod'],C)=='CAP': caps[v['cod']]=v['res']
def grupo(c):
    if c.startswith('M'):
        for L in (4,3,2):
            if c[:L] in caps: return c[:L]
        return c[:2]
    return c[:2]
def norm(s): return re.sub(r'\s+',' ',(s or '').strip().upper())
def hdr(p):
    # parameter header lines start with backslash
    out=[]
    for line in (p or '').replace('\r','').split('\n'):
        l=line.strip()
        if l.startswith('\\'):
            parts=[x.strip() for x in l.strip('\\').split('\\')]
            out.append((parts[0],[x for x in parts[1:] if x]))
        elif out and not l.startswith('\\'): 
            if l=='' : continue
            break
    return out
def body(p):
    lines=(p or '').replace('\r','').split('\n')
    out=[re.sub(r'\s+',' ',l.split('#')[0]).strip().rstrip('|').rstrip() for l in lines if l.strip() and not l.strip().startswith('\\')]
    return [x for x in out if x]
def mats(p):
    return set(re.findall(r'^\s*([A-Z]{2}[A-Z0-9]{6,})\s*:',(p or '').replace('\r',''),re.M))
def ncomb(h):
    n=1
    for _,o in h: n*=max(1,len(o))
    return n

import difflib
def bdiff(a,b):
    a,b=body(a),body(b)
    d=[l for l in difflib.unified_diff(a,b,lineterm='',n=0) if not l.startswith(('---','+++','@@'))]
    return d
def ltype(l):
    x=l[1:].strip()
    if x.startswith('%O'): return 'coef. franja/turno (%O)'
    if x.startswith('%E') or x.startswith('$E'): return 'exclusiones'
    if re.match(r'^[A-Z]{2}[A-Z0-9]{6,}\s*:',x): return 'línea de recurso'
    if x.startswith('%'): return 'tabla rendimientos/cantidades'
    if x.startswith('$') or x.startswith('#'): return 'textos'
    return 'otras'
