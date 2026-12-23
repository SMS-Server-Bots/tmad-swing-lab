# Velas 1 min -> rejilla compacta por valor y sesión: precio a horas fijas (NY)
import sqlite3,glob,zlib,json,pandas as pd,numpy as np
HM=['09:30','10:00','10:30','11:00','12:00','13:00','14:00','14:30','15:00','15:15','15:30','15:45','15:55']
out={}
for f in sorted(glob.glob('flow/**/flow_*.sqlite',recursive=True)):
    c=sqlite3.connect(f'file:{f}?mode=ro',uri=True); k=0
    for i,(t,b) in enumerate(c.execute("select ticker,bars_blob from intraday_bars_1m")):
        z=json.loads(zlib.decompress(b))
        if i==0: print(f,list(z.keys()),{q:(v[0] if isinstance(v,list) and v else v) for q,v in z.items()},flush=True)
        K={q.lower():q for q in z}; ts=z[next(K[x] for x in('ts','t','time','timestamp','datetime') if x in K)]; o=z[next(K[x] for x in('open','o') if x in K)]; cl=z[next(K[x] for x in('close','c') if x in K)]; v=z[next(K[x] for x in('volume','v') if x in K)]
        d=pd.DataFrame({'ts':ts,'o':o,'c':cl,'v':v}); s=d.ts.astype(str).str.replace('T',' '); d['d']=s.str[:10]; d['h']=s.str[11:16]; d=d[(d.h>='09:30')&(d.h<'16:00')]
        for D,g in d.groupby('d'):
            if len(g)<100: continue
            h=g.h.values; ix=np.searchsorted(h,HM); r=[g.o.values[j] if j<len(h) else np.nan for j in ix]; rv=np.sqrt(np.nansum(np.diff(np.log(g.c.values.astype(float)))**2)); out[(t,D)]=r+[g.c.values[-1],h[-1],g.v.sum(),rv]
        k+=1
    c.close(); print(f,k,'valores acumulado',len(out),flush=True)
X=pd.DataFrame.from_dict(out,orient='index',columns=HM+['fin','hfin','vol','rv']); X.index=pd.MultiIndex.from_tuples(X.index,names=['ticker','d']); X.to_pickle('velas.pkl'); print(X.shape); print(X.reset_index().groupby('d').agg(n=('ticker','size'),h=('hfin','max')).T.to_string())
