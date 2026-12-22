import pandas as pd,numpy as np,glob,sqlite3
T=None
P=pd.concat([pd.read_csv(f,usecols=['date','ticker','o','h','l','c','v']) for f in sorted(glob.glob('g/*.csv.gz'))]).drop_duplicates(['date','ticker'],keep='last')
D=pd.read_pickle('defi.pkl')[['ticker','d','u','sig','gex']]
L=pd.read_csv('cold/legacy-0c2098e752e3-ticker_detail_history_2026-06.csv.part0001-of-0001.gz',usecols=['ticker','history_date','momentum_score','is_live']); L['d']=L.history_date.str[:10]; L=L[L.is_live!=1].drop_duplicates(['ticker','d'],keep='last')
W=pd.read_pickle('def.pkl')[['ticker','d','mo']]
D=D.merge(L[['ticker','d','momentum_score']],on=['ticker','d'],how='left').merge(W,on=['ticker','d'],how='left'); D['mom']=pd.to_numeric(D.momentum_score,errors='coerce').fillna(pd.to_numeric(D.mo,errors='coerce')); D['u']=D.u.where(D.u.notna(),'-').astype(str).replace({'nan':'-','None':'-','NaN':'-'})
A=D[D.d<='2026-07-24'][['ticker','d','u','sig','gex','mom']]
f=pd.concat([pd.read_pickle(x) for x in sorted(glob.glob('pas/*.pkl'))]); f['t']=pd.to_datetime(f.captured_at_utc,utc=True,format='mixed').dt.tz_convert('America/New_York'); f['mi']=f.t.dt.hour*60+f.t.dt.minute; f['x']=f.t.dt.strftime('%Y-%m-%d')
f=f[(f.mi>=570)&(f.mi<=600)].sort_values('t').drop_duplicates(['x','ticker']); cal=sorted(P.date.unique()); pr=dict(zip(cal[1:],cal[:-1])); f['d']=f.x.map(pr); f['u']=f.unusual_flow_signal.where(f.unusual_flow_signal.notna(),'-').astype(str).replace({'nan':'-','None':'-','NaN':'-'}); f['mom']=pd.to_numeric(f.momentum_score,errors='coerce')
c=sqlite3.connect('/home/claude/hc/eod.sqlite'); S=pd.read_sql("select trade_date d,ticker,option_signal sig,total_gex gex,category,session_type s from snap",c).sort_values('s').drop_duplicates(['d','ticker'],keep='last')
B=f[f.d>'2026-07-24'][['ticker','d','u','mom']].merge(S[['d','ticker','sig','gex']],on=['d','ticker'],how='left')
X=pd.concat([A,B]).drop_duplicates(['ticker','d']); X['gex']=pd.to_numeric(X.gex,errors='coerce'); X=X.sort_values(['ticker','d']); X['g1']=X.groupby('ticker').gex.shift(1)
cat=S.dropna(subset=['category']).drop_duplicates('ticker',keep='last').set_index('ticker').category; X['cat']=X.ticker.map(cat)
P=P[P.ticker.isin(set(X.ticker)|{'SPY'})]; pv=lambda k:P.pivot(index='date',columns='ticker',values=k).sort_index(); C,O,V,H=pv('c'),pv('o'),pv('v'),pv('h')
lr=np.log(C).diff(); lr=lr.mask(lr.abs()>.6); sg=lr.rolling(20,min_periods=15).std().shift(1); z0=lr/sg; beta=(lr.rolling(60,min_periods=40).cov(lr['SPY']).div(lr['SPY'].rolling(60,min_periods=40).var(),axis=0)).clip(0,4).fillna(1); dv=(C*V).rolling(20,min_periods=10).mean(); eo=O.shift(-1); out={}
for h in (1,3,5,10,20): out[f'e{h}']=(C.shift(-h)/eo-1).sub(beta.mul(C['SPY'].shift(-h)/eo['SPY']-1,axis=0))
out['ec']=(eo/C-1).sub(beta.mul(eo['SPY']/C['SPY']-1,axis=0)); mx=None
for k in range(1,11):
    y=H.shift(-k); mx=y if mx is None else mx.where(mx>=y,y)
out['mx10']=mx/eo-1
Tt=pd.concat([x.stack().rename(k) for k,x in {**out,'z0':z0,'q':sg,'px':C,'dv':dv,'beta':beta}.items()],axis=1).reset_index(); Tt.columns=['d','ticker']+list(Tt.columns[2:])
X=X.merge(Tt,on=['d','ticker']); X=X[(X.px>=5)&(X.dv>=1e7)&X.z0.notna()&(X.ticker!='SPY')&((X.e20.abs()<1.5)|X.e20.isna())]
X['w']=np.where(X.d<='2026-07-24','1 abr-jul',np.where(X.d<='2026-10-14','2 jul-oct','3 oct-dic')); X.to_pickle('full.pkl'); print(X.groupby('w').agg(n=('d','size'),dias=('d','nunique'),surge=('u',lambda x:(x!='-').mean()))); print(X.cat.value_counts(dropna=False).to_dict())
