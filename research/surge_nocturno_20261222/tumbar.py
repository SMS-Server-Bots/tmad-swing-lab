import pandas as pd,numpy as np
X=pd.read_pickle('largos.pkl'); rng=np.random.default_rng(7)
F=pd.read_csv('edgar.csv.gz',dtype=str); F=F[(F.form=='8-K')&F['items'].fillna('').str.contains('2.02',regex=False)][['ticker','filing_date']]
r=pd.read_csv('resultados_iv.csv',dtype=str); dc=[c for c in r.columns if 'fecha' in c.lower() or 'date' in c.lower() or c in('d','anuncio')]; print('cols',r.columns.tolist()[:12],'edgar hasta',F.filing_date.max())
tk='ticker' if 'ticker' in r.columns else r.columns[0]
ev=set(zip(F.ticker,F.filing_date))
for c in dc: ev|=set(zip(r[tk],r[c].astype(str).str[:10]))
E={}
for t,d in ev: E.setdefault(t,[]).append(d)
def cerca(t,d): 
    a=pd.Timestamp(d); return any(-1<=(pd.Timestamp(x)-a).days<=8 for x in E.get(t,[]) if len(str(x))==10)
q=X.z0.abs()<.5; X=X[q&X.lx.notna()&X.n5.notna()].copy()
X['A']=(X.lx>=3)&(X.largo>=500); X['B']=(X.lx_p>=3)&(X.largo_p>=500); X['up']=X.n5>=1; X['res']=[cerca(t,d) for t,d in zip(X.t,X.d)]
def test(m,ctrl,lab,R=4000):
    y=X[m]; g={d:v.values for d,v in X[ctrl].groupby('d').up}; w=y.groupby('d').size(); w=w[[d in g for d in w.index]]
    obs=y[y.d.isin(w.index)].up.sum(); s=np.zeros(R)
    for d,k in w.items(): s+=rng.binomial(1,1,1)*0+np.array([rng.choice(g[d],min(k,len(g[d])),replace=False).sum() for _ in range(R)])
    n=w.sum(); print(f'{lab:44s} n {n:4d} valores {y.t.nunique():4d} sube>=1σ {100*obs/n:4.1f}% azar {100*s.mean()/n:4.1f}% p {(s>=obs).mean():.4f}')
c=~X.A&~X.B
for lo,hi in ((3,5),(5,10),(10,1e9)): test(X.A&~X.B&(X.lx>=lo)&(X.lx<hi),c,f'CALLS largas {lo}-{hi:g}x')
g=X.A&~X.B&(X.lx>=5); test(g,c,'CALLS >=5x'); test(g&~X.res,c&~X.res,'  sin resultados en la ventana'); test(g&X.res,c&X.res,'  con resultados')
first=X[g].sort_values('d').drop_duplicates('t').index; test(X.index.isin(first),c,'  una vez por valor')
test(g&(X.s<=.045),c&(X.s<=.045),'  volatilidad <=4,5%'); test(g&(X.largo>=2000),c,'  >=2000 contratos')
test(X.B&~X.A&(X.lx_p>=5),c,'PUTS >=5x (espejo)')
# mismo control por volatilidad similar
print(X[g&X.up][['d','t','lx','largo','n5','x5','res']].round(2).to_string(index=False))
