import pandas as pd,numpy as np,sys
sys.path.insert(0,'/home/claude/tmad-swing-lab'); from swing_lab.gex_strike_track import nw_t
X=pd.read_pickle('P2.pkl'); X=X[X.liq&~X.etf&(X.ticker!='SPY')].copy()
sm={'Call Buying':1,'Put Selling':.5,'Neutral':0,'Call Selling':-.5,'Put Buying':-1}; tm={'↑':1,'→':0,'↓':-1}
um=lambda u:np.select([u.isin(['High Call GEX','Very High Call GEX']),u.isin(['High Put GEX','Very High Put GEX'])],[1,-1],0)
for p in('','o_'): X[p+'sigN']=X[p+'sig'].map(sm); X[p+'trN']=X[p+'trend'].map(tm); X[p+'surge']=um(X[p+'u'])
X=X.sort_values(['ticker','d']); X['dgex']=X.gex-X.groupby('ticker').gex.shift(1); X['gexsgn']=np.sign(X.gex); X['czpz']=X.cz-X.pz; X['o_czpz']=X.o_cz-X.o_pz
for p in('','o_'): X[p+'dmom']=X[p+'mom']-X.groupby('ticker')[p+'mom'].shift(1)
def ic(v,h):
    y=X[[v,f'e{h}','d','w']].dropna(); r=y.groupby('d').apply(lambda g:g[v].corr(g[f'e{h}'],method='spearman') if len(g)>50 and g[v].nunique()>1 else np.nan,include_groups=False).dropna()
    w=X.drop_duplicates('d').set_index('d').w.reindex(r.index); return r,w
print(f"{'variable':10s} IC medio x100 (t) [abr-jul/jul-oct/oct-dic]   — corregido y, debajo, como lo hicimos (foto)")
for v in ('surge','sigN','trN','mom','dmom','ivz','cz','pz','czpz','ls','rsi','pc','gexsgn','dgex','p5','p20','vr','clv','z0'):
    for p in(['','o_'] if 'o_'+v in X else ['']):
        s=[]
        for h in(1,5,10,20):
            r,w=ic(p+v,h); s.append(f"{h}d {r.mean()*100:+5.2f} (t {nw_t(r.values,max(h-1,1)):+.1f}) [{'/'.join(f'{a*100:+.1f}' for a in r.groupby(w).mean())}]" if len(r)>20 else '-')
        print(f'{"" if p=="" else "   foto "}{v:8s}',' | '.join(s))
X.to_pickle('P2ic.pkl')
