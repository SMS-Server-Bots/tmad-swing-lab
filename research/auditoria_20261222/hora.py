import pandas as pd,numpy as np
S=pd.read_pickle('snap.pkl'); f1=pd.read_pickle('first2.pkl'); P=pd.read_pickle('P.pkl'); cal=sorted(P.date.unique()); nx=dict(zip(cal[:-1],cal[1:]))
for c in('momentum_score','otm_call_volume_z','otm_put_volume_z'):
    S[c]=pd.to_numeric(S[c],errors='coerce'); f1[c]=pd.to_numeric(f1[c],errors='coerce')
A=S.assign(k=S.d.map(nx)).merge(f1[['x','ticker','momentum_score','option_signal','otm_call_volume_z']],left_on=['k','ticker'],right_on=['x','ticker'],suffixes=('','_N'))
B=S.merge(f1[['x','ticker','momentum_score']],left_on=['d','ticker'],right_on=['x','ticker'],suffixes=('','_M'))
A['ok']=(A.momentum_score-A.momentum_score_N).abs()<.011; A['prev']=B.set_index(['d','ticker']).eval('abs(momentum_score-momentum_score_M)<0.011').reindex(pd.MultiIndex.from_frame(A[['d','ticker']])).values
A['h']=np.floor(A.hny*2)/2
q=A[A.momentum_score.notna()&A.momentum_score_N.notna()]
print('momentum: % definitivo del mismo día según hora NY de la captura'); print(q.groupby('h').agg(n=('ok','size'),dias=('d','nunique'),ok=('ok','mean')).round(2).T.to_string())
g=q.groupby('d').agg(h0=('hny','min'),h1=('hny','max'),ok=('ok','mean')); print(g[g.ok.between(.1,.9)].round(2).to_string()); print('días todo definitivo',(g.ok>.9).sum(),'todo viejo',(g.ok<.1).sum()); print(g[g.ok>.9].round(1).head(20).to_string())
# transición: hora en la que cambia dentro de esos días
t=q[q.d.isin(g[g.ok.between(.1,.9)].index)]; print(t.groupby('d').apply(lambda x: pd.Series({'ultimo_viejo':x[~x.ok&(x.momentum_score!=x.momentum_score_N)].hny.quantile(.95),'primer_nuevo':x[x.ok].hny.quantile(.05)})).round(2).to_string())
# validar first pass para otros campos contra def
D=pd.read_pickle('def.pkl'); pr=dict(zip(cal[1:],cal[:-1])); f1['D']=f1.x.map(pr); m=f1.merge(D[['ticker','d','sig','mo','gex']],left_on=['ticker','D'],right_on=['ticker','d']); m['mo']=pd.to_numeric(m.mo,errors='coerce')
for lab,k in(('<=15oct',m.x<='2026-10-15'),('>15oct',m.x>'2026-10-15')): y=m[k]; print('1a pasada D+1 vs def D',lab,'n',len(y),'señal',round((y.option_signal==y.sig)[y.sig.notna()].mean()*100,1),'momentum',round(((y.momentum_score-y.mo).abs()<.06)[y.mo.notna()&y.momentum_score.notna()].mean()*100,1))
