import pandas as pd, numpy as np, sys
sys.path.insert(0,'/home/claude/tmad-swing-lab')
from swing_lab.gex_strike_track import nw_t
c=pd.read_pickle('corto_call.pkl'); p=pd.read_pickle('corto_put.pkl')[['d','t','largo','lx','cx','corto']]
X=c.merge(p,on=['d','t'],suffixes=('','_p'))
P=pd.read_pickle('P.pkl'); D=P[P.ticker.isin(set(X.t)|{'SPY'})]; C=D.pivot_table(index='date',columns='ticker',values='c'); V=D.pivot_table(index='date',columns='ticker',values='v'); cal=list(C.index)
rv=(V/V.rolling(20).mean().shift(1)); X['rvol']=[rv.at[d,t] if d in rv.index else np.nan for d,t in zip(X.d,X.t)]
# grupo de control: mismo día, sin movimiento, sin anomalía larga en ningún lado
A=(X.lx>=3)&(X.largo>=500); B=(X.lx_p>=3)&(X.largo_p>=500); Q=X.z0.abs()<.5
ref=X[Q&~A&~B&X.lx.notna()].groupby('d')[['x1','x3','x5']].mean()
for h in (1,3,5): X[f'e{h}']=X[f'x{h}']-X.d.map(ref[f'x{h}'])
def line(g,et):
    s=[f'{et:<44} n {len(g):>4}']
    for h in (1,3,5):
        x=g[g[f'e{h}'].notna()]
        if len(x)<5: s.append(f'{h}d -'); continue
        by=x.groupby('d')[f'e{h}'].mean(); k=x[f'e{h}']
        s.append(f"{h}d media {k.mean()*100:+5.2f} med {k.median()*100:+5.2f} gana {(k>0).mean()*100:3.0f}% t {nw_t(by.values,max(h-1,1)):+.1f}")
    print(' | '.join(s))
print('Exceso frente a valores del MISMO día, quietos y sin anomalía')
for lab,q in (('todo',X.d>''),('visto <=03/12',X.d<='2026-12-03'),('nuevo >=04/12',X.d>='2026-12-04')):
    print('##',lab,X[q].d.nunique())
    line(X[q&Q&A],'CALLS >20d anómalas, quieto')
    line(X[q&Q&A&~B],'  … y puts normales')
    line(X[q&Q&B],'PUTS >20d anómalas, quieto')
    line(X[q&Q&B&~A],'  … y calls normales')
    line(X[q&Q&A&B],'  ambas')
    line(X[q&Q&A&~B&(X.lx>=5)],'  CALLS >=5x, puts normales')
    line(X[q&Q&A&~B&(X.rvol<1.3)],'  CALLS, puts normales, vol. acción normal')
g=X[Q&A&~B&X.e5.notna()]
print('top aport 5d:',g.nlargest(8,'e5')[['d','t','lx','z0','e5']].round(3).values.tolist())
print('sin los 5 mejores ni 5 peores: media 5d',round(g.e5.sort_values().iloc[5:-5].mean()*100,2))
print(g.groupby('d').e5.agg(['mean','size']).round(3).T.to_string())
print('\n=== COLAS (en σ propias, exceso) ===')
lr=np.log(C).diff(); sg=lr.rolling(20).std().shift(1); beta=(lr.rolling(60,min_periods=40).cov(lr['SPY']).div(lr['SPY'].rolling(60,min_periods=40).var(),axis=0)).clip(0,4)
pos={d:i for i,d in enumerate(cal)}
def ex(d,t,h):
    i=pos[d]
    if i+h>=len(cal): return np.nan
    b=beta.at[d,t]; b=1 if not np.isfinite(b) else b
    return (C[t].iloc[i+h]/C.at[d,t]-1)-b*(C['SPY'].iloc[i+h]/C.at[d,'SPY']-1)
X['s']=[sg.at[d,t] for d,t in zip(X.d,X.t)]
for h in (5,10): X[f'n{h}']=[ex(d,t,h) for d,t in zip(X.d,X.t)]/(X.s*np.sqrt(h))
rng=np.random.default_rng(1)
G={'control quieto':Q&~A&~B&X.lx.notna(),'CALLS largas':Q&A&~B,'CALLS largas >=5x':Q&A&~B&(X.lx>=5),'PUTS largas':Q&B&~A,'ambas':Q&A&B}
for lab,q in (('todo',X.d>''),('visto',X.d<='2026-12-03'),('nuevo',X.d>='2026-12-04')):
    for h in (5,10):
        base=X[q&G['control quieto']&X[f'n{h}'].notna()]
        for k,m in G.items():
            y=X[q&m&X[f'n{h}'].notna()]
            if len(y)<20: continue
            n=y[f'n{h}']; w=y.groupby('d').size()
            # control ponderado por dia
            cu=base.groupby('d')[f'n{h}'].agg(up=lambda s:(s>=1).mean(),dn=lambda s:(s<=-1).mean()).reindex(w.index)
            print(f"{lab:6s} {h:2d}d {k:18s} n {len(y):5d} sube>=1σ {100*(n>=1).mean():4.1f}% (ctrl mismo día {100*(cu.up*w).sum()/w.sum():4.1f}) | cae>=1σ {100*(n<=-1).mean():4.1f}% ({100*(cu.dn*w).sum()/w.sum():4.1f}) | sube>=2σ {100*(n>=2).mean():4.1f}% | σ media {y.s.mean()*100:.1f}%")
X.to_pickle('largos.pkl')
