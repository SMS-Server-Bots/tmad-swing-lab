import subprocess,zipfile,sqlite3,os,sys,json,zlib,gzip,pandas as pd
L=[l.split() for l in open('otros.txt')]+[l.split() for l in open('nov.txt')]+[l.split() for l in open('dic.txt')]
W={}
for a in L:
    n=a[1].split('__')[-1]
    if n.startswith('2026-W') : W[n]=a[0]
k=int(sys.argv[1]); os.makedirs('hist',exist_ok=True); R='SMS-Server-Bots/tmad-dual-bot'
def dec(j,b):
    if j: return json.loads(j)
    for f in (zlib.decompress,gzip.decompress):
        try: return json.loads(f(b))
        except Exception: pass
for n in sorted(W)[k::2]:
    o=f'hist/{n[:-4]}.pkl'
    if os.path.exists(o): continue
    z=f'w/{n}' if os.path.exists(f'w/{n}') else f'/tmp/w{k}.zip'
    try:
        if z.startswith('/tmp'): subprocess.run(f'gh api -H "Accept: application/octet-stream" repos/{R}/releases/assets/{W[n]} > {z}',shell=True,check=True)
        Z=zipfile.ZipFile(z); m=[x for x in Z.namelist() if '/raw_' in x and x.endswith('.sqlite')]
        if not m: print(n,'sin raw',Z.namelist()[:5]); continue
        f=f'/tmp/r{k}.db'; open(f,'wb').write(Z.read(m[0])); c=sqlite3.connect(f); out=[]
        for t,cap,j,b in c.execute("select ticker,captured_at_utc,payload_json,payload_blob from raw_api_payloads where endpoint_type='detail'"):
            d=dec(j,b)
            for h in ((d or {}).get('data') or {}).get('history') or []:
                out.append(dict(ticker=t,cap=cap,d=str(h.get('date'))[:10],live=h.get('isLive'),cz=h.get('otmCallVolumeZ'),pz=h.get('otmPutVolumeZ'),u=h.get('unusualFlowSignal'),sig=h.get('signal'),gex=h.get('totalGex'),mo=h.get('momentumScore'),c=h.get('closePrice')))
        pd.DataFrame(out).to_pickle(o); x=pd.DataFrame(out); print(n,len(x),x.ticker.nunique() if len(x) else 0,(x.d.min(),x.d.max()) if len(x) else '',flush=True); c.close()
    except Exception as e: print(n,type(e).__name__,e,flush=True)
