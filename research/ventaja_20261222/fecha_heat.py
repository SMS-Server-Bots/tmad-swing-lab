import sqlite3,glob,zlib,json,pandas as pd,numpy as np
A={};B={}
for f in sorted(glob.glob('flow/**/flow_*.sqlite',recursive=True)):
    c=sqlite3.connect(f'file:{f}?mode=ro',uri=True)
    for t,sd,s,bl in c.execute("select ticker,session_date,side,contracts_blob from option_heatmap_intraday where slot_et in('15:45','15:00') order by slot_et"): B[(t,sd,s)]=bl
    tk={k[0] for k in B}
    for t,sd,s,bl in c.execute("select ticker,session_date,side,contracts_blob from option_heatmap_snapshots"):
        if t in tk: A[(t,sd,s)]=bl
    c.close()
ses=sorted({k[1] for k in A}|{k[1] for k in B}); ix={d:i for i,d in enumerate(ses)}; print('diarias',len(A),'intradía tarde',len(B),ses[0],ses[-1])
def df(b,sd):
    z=json.loads(zlib.decompress(b)); d=pd.DataFrame({k:z[k] for k in('strike','dte','volume','openInterest','impliedVolatility','gex')}); d['exp']=pd.Timestamp(sd)+pd.to_timedelta(d.dte,'D'); return d
R=[]
for (t,sd,s),bl in A.items():
    a=df(bl,sd)
    for lag in(-1,0,1):
        j=ix[sd]+lag
        if not 0<=j<len(ses) or (t,ses[j],s) not in B: continue
        b=df(B[(t,ses[j],s)],ses[j])
        for et,off in(('exp',0),):
            m=a.merge(b,on=['strike','exp'],suffixes=('','_i')); m=m[(m.volume_i>20)&(m.dte.between(3,45))&(m.impliedVolatility>0)&(m.impliedVolatility_i>0)]
            if len(m)<6: continue
            R.append(dict(lag=lag,S=sd,t=t,vol=np.log1p(m.volume).corr(np.log1p(m.volume_i)),volr=(m.volume.sum()+1)/(m.volume_i.sum()+1),oi=(m.openInterest==m.openInterest_i).mean(),iv=(np.log(m.impliedVolatility/m.impliedVolatility_i)).abs().median(),gex=(np.sign(m.gex)*np.log1p(m.gex.abs())).corr(np.sign(m.gex_i)*np.log1p(m.gex_i.abs()))))
R=pd.DataFrame(R); print('foto diaria S comparada con la intradía (tarde) de la sesión S+lag'); print(R.groupby('lag').agg(n=('t','size'),corr_vol=('vol','median'),ratio_vol=('volr','median'),oi_igual=('oi','median'),dif_iv=('iv','median'),corr_gex=('gex','median')).round(3))
