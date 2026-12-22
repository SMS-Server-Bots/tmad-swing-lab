import pandas as pd,numpy as np
X=pd.read_pickle('largos.pkl'); P=pd.read_pickle('P.pkl'); D=P[P.ticker.isin(set(X.t)|{'SPY'})]
C=D.pivot_table(index='date',columns='ticker',values='c'); O=D.pivot_table(index='date',columns='ticker',values='o'); H=D.pivot_table(index='date',columns='ticker',values='h'); cal=list(C.index); pos={d:i for i,d in enumerate(cal)}
lr=np.log(C).diff(); beta=(lr.rolling(60,min_periods=40).cov(lr['SPY']).div(lr['SPY'].rolling(60,min_periods=40).var(),axis=0)).clip(0,4)
X=X[(X.z0.abs()<.5)&X.lx.notna()].copy()
def f(d,t,h):
    i=pos[d]
    if i+h>=len(cal): return np.nan,np.nan,np.nan
    b=beta.at[d,t]; b=1 if not np.isfinite(b) else b; o=O[t].iloc[i+1]; so=O['SPY'].iloc[i+1]
    r=C[t].iloc[i+h]/o-1; return r-b*(C['SPY'].iloc[i+h]/so-1), H[t].iloc[i+1:i+h+1].max()/o-1, r
for h in (5,10): X[[f'o{h}',f'mx{h}',f'r{h}o']]=[f(d,t,h) for d,t in zip(X.d,X.t)]
A=(X.lx>=5)&(X.largo>=500); B=(X.lx_p>=3)&(X.largo_p>=500); c=~((X.lx>=3)&(X.largo>=500))&~B; g=A&~B
rng=np.random.default_rng(3)
def perm(col,m,ctrl,fn,R=4000):
    y=X[m&X[col].notna()]; z=X[ctrl&X[col].notna()]; k=y.groupby('d').size(); G={d:v for d,v in z.groupby('d')[col]}; k=k[[d in G for d in k.index]]
    vals={d:fn(G[d].values) for d in k.index}; yy=y[y.d.isin(k.index)]; obs=fn(yy[col].values).mean()
    s=sum(np.array([rng.choice(vals[d],min(n,len(vals[d])),replace=False).sum() for _ in range(R)]) for d,n in k.items())/k.sum()
    return obs,s.mean(),(s>=obs).mean(),len(yy)
for h in (5,10):
    X[f'no{h}']=X[f'o{h}']/(X.s*np.sqrt(h)); X[f'mo{h}']=X[f'mx{h}']/(X.s*np.sqrt(h))
    for nm,col,fn in (('cierra >=1σ (exceso)',f'no{h}',lambda v:(v>=1)*1.),('cae >=1σ',f'no{h}',lambda v:(v<=-1)*1.),('toca +1σ (bruto)',f'mo{h}',lambda v:(v>=1)*1.),('media exceso',f'o{h}',lambda v:v*1.)):
        o,s,p,n=perm(col,g,c,fn); print(f'{h:2d}d desde apertura | {nm:22s} n {n:3d} señal {100*o:5.2f} % control {100*s:5.2f} % p {p:.4f}')
    print('   mediana exceso señal',round(X[g][f'o{h}'].median()*100,2),'control',round(X[c][f'o{h}'].median()*100,2))
for lab,q in (('visto',X.d<='2026-12-03'),('nuevo',X.d>='2026-12-04')):
    o,s,p,n=perm('no5',g&q,c&q,lambda v:(v>=1)*1.); print(lab,n,round(100*o,1),round(100*s,1),p)
print(X[g].groupby('d').size().describe()[['mean','min','max']].round(1).to_dict())
last=X[g&(X.d>='2026-12-15')][['d','t','lx','largo','z0']].copy()
last['desde_apertura']=[C[t].iloc[-1]/O[t].iloc[pos[d]+1]-1 if pos[d]+1<len(cal) else np.nan for d,t in zip(last.d,last.t)]
print(last.sort_values(['d','lx'],ascending=[True,False]).round(3).to_string(index=False))
