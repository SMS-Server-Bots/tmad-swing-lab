import pandas as pd,numpy as np,sys
sys.path.insert(0,'/home/claude/tmad-swing-lab'); from swing_lab.gex_strike_track import nw_t
X=pd.read_pickle('P2ic.pkl'); X['ap']=X.w
# 1) call-put robustez
X['bz']=pd.cut(X.z0,[-99,-2,-1.5,-1,-.5,0,.5,1,1.5,2,99],labels=False)
print('CALL−PUT acciones, apertura siguiente')
for h in(1,3,5,10,20):
    y=X[['d','w','bz','u','surge','q',f'e{h}']].dropna(subset=[f'e{h}']).copy(); y['s']=(y[f'e{h}']/(y.q*np.sqrt(h)))
    for nm,v in(('media',y[f'e{h}']),('sin 1% extremos',y[f'e{h}'].clip(y[f'e{h}'].quantile(.01),y[f'e{h}'].quantile(.99))),('en σ propias',y.s.clip(-4,4)),('mediana diaria',y[f'e{h}'])):
        y['v']=v; r=y[y.u=='-'].groupby(['d','bz']).v.mean().rename('r'); k=y.join(r,on=['d','bz']); k['x']=k.v-k.r; ag='median' if 'mediana' in nm else 'mean'
        a=k[k.surge==1].groupby('d').x.agg([ag,'size']); b=k[k.surge==-1].groupby('d').x.agg([ag,'size']); d=(a[ag]-b[ag])[(a['size']>=10)&(b['size']>=10)].dropna(); w=X.drop_duplicates('d').set_index('d').w.reindex(d.index); f=100 if nm!='en σ propias' else 1
        print(f"{h:2d}d {nm:16s} {d.mean()*f:+.2f} t {nw_t(d.values,max(h-1,1)):+.1f} [{'/'.join(f'{q*f:+.2f}' for q in d.groupby(w).mean())}] días+ {(d>0).mean()*100:.0f}%")
# 2) variables definitivas con retraso 0,1,2
X=X.sort_values(['ticker','d']); cal=sorted(X.d.unique()); ix={d:i for i,d in enumerate(cal)}; X['i']=X.d.map(ix)
def ic(v,h):
    y=X[[v,f'e{h}','d','w']].dropna(); r=y.groupby('d').apply(lambda g:g[v].corr(g[f'e{h}'],method='spearman') if len(g)>50 and g[v].nunique()>1 else np.nan,include_groups=False).dropna(); return r,X.drop_duplicates('d').set_index('d').w.reindex(r.index)
print('\nIC x100 a 1 y 5 sesiones de la variable definitiva con retraso L (sesiones)')
for v in('sigN','surge','ivz','mom'):
    for L in(0,1,2,3):
        g=X.groupby('ticker'); X['t']=g[v].shift(L); X.loc[(X.i-g.i.shift(L))!=L,'t']=np.nan
        print(f'{v:6s} L{L}',' | '.join(f"{h}d {r.mean()*100:+.2f} (t {nw_t(r.values,max(h-1,1)):+.1f}) [{'/'.join(f'{a*100:+.1f}' for a in r.groupby(w).mean())}]" for h in(1,5) for r,w in [ic('t',h)]))
