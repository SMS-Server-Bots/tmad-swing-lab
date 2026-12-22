# Posicionamiento antes de resultados con el dato DEFINITIVO (último cierre anterior al anuncio)
import pandas as pd,numpy as np,sys
sys.path.insert(0,'/home/claude/tmad-swing-lab')
X=pd.read_pickle('P2.pkl'); X=X[X.liq&~X.etf].sort_values(['ticker','d']); cal=sorted(X.d.unique())
import glob
P=pd.concat([pd.read_csv(x,usecols=['date','ticker','o','c']) for x in sorted(glob.glob('g/*2026-*.csv.gz'))]).drop_duplicates(['date','ticker'],keep='last'); O=P.pivot(index='date',columns='ticker',values='o').sort_index(); C=P.pivot(index='date',columns='ticker',values='c').sort_index(); od=list(C.index); spy=C['SPY']
E=pd.read_csv('edgar.csv.gz'); E=E[E.form.eq('8-K')&E['items'].fillna('').str.contains('2.02',regex=False)&(E.filing_date>='2026-04-20')].copy()
t=pd.to_datetime(E.acceptance).dt.tz_convert('America/New_York') if pd.to_datetime(E.acceptance).dt.tz is not None else pd.to_datetime(E.acceptance)
E['nd']=t.dt.strftime('%Y-%m-%d'); E['h']=t.dt.hour+t.dt.minute/60
import bisect
R=[]
D=X.set_index(['ticker','d'])
sm={'Call Buying':2,'Put Selling':1,'Neutral':0,'Call Selling':-1,'Put Buying':-2}; um={'Very High Call GEX':3,'High Call GEX':2,'Low Put GEX':1,'Very Low Put GEX':1,'-':0,'Low Call GEX':-1,'Very Low Call GEX':-1,'High Put GEX':-2,'Very High Put GEX':-3}
for r in E.itertuples():
    if r.ticker not in C.columns or 9.5<=r.h<16: continue
    pos=bisect.bisect_left(od,r.nd); rx=pos if r.h<9.5 else bisect.bisect_right(od,r.nd)   # sesión de reacción
    if rx<2 or rx+1>=len(od): continue
    prev=od[rx-1]
    if (r.ticker,prev) not in D.index: continue
    a=D.loc[(r.ticker,prev)]; c0=C[r.ticker].iloc[rx-1]; c1=C[r.ticker].iloc[rx]; o2=O[r.ticker].iloc[rx+1]
    c21=C[r.ticker].iloc[rx+20] if rx+20<len(od) else np.nan
    R.append(dict(t=r.ticker,d=prev,re=(c1/c0-1)-(spy.iloc[rx]/spy.iloc[rx-1]-1),de=(c21/o2-1)-(spy.iloc[rx+20]/O['SPY'].iloc[rx+1]-1) if c21==c21 else np.nan,U=um.get(a.u,0),S=sm.get(a.sig,0),mom=a.mom,cz=a.cz,pz=a.pz,cp=a.cz-a.pz,gex=np.sign(a.gex)*np.log1p(abs(a.gex)/a.dv*100),oU=um.get(a.o_u,0) if isinstance(a.o_u,str) else np.nan,atr=a.atr))
R=pd.DataFrame(R).drop_duplicates(['t','d']); R=R[(R.re.abs()<.6)&(R.de.isna()|(R.de.abs()<1))]
R['s']=np.where(R.d<'2026-07-01','abr-jun',np.where(R.d<'2026-10-01','jul-sep','oct-dic')); print(len(R),R.s.value_counts().to_dict())
for y in('re','de'):
    for v in('U','S','cp','mom','gex','oU'):
        z=R[[v,y,'s']].dropna(); print(y,v,'n',len(z),'corr rango',round(z[v].corr(z[y],method='spearman'),3),'ee',round(1/np.sqrt(len(z)),3),{k:round(g[v].corr(g[y],method='spearman'),3) for k,g in z.groupby('s') if len(g)>30})
R['re']=R.re.clip(-.3,.3); g=R.assign(k=np.where(R.U>=2,'CALL SURGE',np.where(R.U<=-2,'PUT SURGE','resto'))); print(g.groupby('k').agg(n=('re','size'),reac=('re',lambda s:round(s.mean()*100,2)),med=('re',lambda s:round(s.median()*100,2)),sube=('re',lambda s:round((s>0).mean()*100)),ee=('re',lambda s:round(s.sem()*100,2)),deriva=('de',lambda s:round(s.mean()*100,2)),abs=('re',lambda s:round(s.abs().mean()*100,1))))
print(g.groupby(['k','s']).re.agg(['size',lambda s:round(s.mean()*100,2)]).unstack())
