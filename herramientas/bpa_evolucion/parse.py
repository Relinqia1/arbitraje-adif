import re, json, subprocess, csv, io, sys
csv.field_size_limit(10**9)
def bc3(path):
    raw=open(path,'rb').read().decode('cp1252',errors='replace')
    recs=[r for r in re.split(r'(?:\r?\n|^)~(?=[A-Z]\|)',raw) if r][1:] if not raw.startswith('~') else re.split(r'(?:\r?\n)~(?=[A-Z]\|)',raw[1:])
    C={};D={};P={};T={}
    for r in recs:
        t=r[0]; body=r[2:] if len(r)>1 else ''
        f=body.split('|')
        if t=='C':
            codes=f[0].split('\\'); code=codes[0].rstrip('#')
            price=f[3].split('\\')[0] if len(f)>3 else ''
            try: price=float(price) if price.strip() else None
            except: price=None
            C[code]=dict(cod=code,raw=codes[0],uni=f[1] if len(f)>1 else '',res=f[2] if len(f)>2 else '',pre=price,fec=(f[4].split('\\')[0] if len(f)>4 else ''),tip=(f[5] if len(f)>5 else ''))
        elif t=='D':
            code=f[0].rstrip('#'); items=f[1].split('\\') if len(f)>1 else []
            comp=[]
            for i in range(0,len(items)-2,3):
                if items[i]: 
                    try: q=float(items[i+2] or 0)
                    except: q=None
                    comp.append((items[i],q))
            D[code]=comp
        elif t=='P':
            code=f[0]
            P[code]='|'.join(f[1:])
        elif t=='T':
            T[f[0].rstrip('#')]=f[1] if len(f)>1 else ''
    return C,D,P,T
def men(path):
    out=subprocess.run(['mdb-export',path,'con'],capture_output=True).stdout.decode('utf8',errors='replace')
    C={};ide2={}
    for row in csv.DictReader(io.StringIO(out)):
        code=row['cod']
        C[code]=dict(cod=code,raw=code,uni=row['uni'],res=row['res'],pre=float(row['pre'] or 0),fec=row['fec'],tip=row['tip'],ide=row['ide'],tex=row['tex'])
        ide2[row['ide']]=code
    out=subprocess.run(['mdb-export',path,'conpar'],capture_output=True).stdout.decode('utf8',errors='replace')
    P={}
    for row in csv.DictReader(io.StringIO(out)):
        P[ide2.get(row['ide'],row['ide'])]=row['pro']
    return C,P
