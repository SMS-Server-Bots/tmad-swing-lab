import pandas as pd,numpy as np,sys
sys.path.insert(0,'/home/claude/tmad-swing-lab'); from swing_lab.gex_strike_track import nw_t
X=pd.read_pickle('noct2.pkl'); X=X[~X.ticker.isin(['SPY'])].copy()
X['bz']=pd.cut(X.zayer,[-99,-2,-1.5,-1,-.5,0,.5,1,1.5,2,99],labels=False); X['bg']=pd.cut(X.gap/X.q,[-99,-.5,-.15,.15,.5,99],labels=False)
def run(M,z,et,q=slice(None),keys=['d','bz']):
    Y=X if isinstance(q,slice) else X[q]; m=M.reindex(Y.index); ctl=Y[~Y.PN&~Y.CN&(Y.pz<2)&(Y.cz<2)]
    s=[]
    for h in (0,1,3,5):
        r=ctl.groupby(keys)[f'e{h}'].agg(['mean','size']); r=r[r['size']>=3]['mean'].rename('r')
        y=Y[m].join(r,on=keys); v=(y[f'e{h}']-y.r); k=v.notna(); by=v[k].groupby(y.d[k]).mean(); s.append(f"{h}d {v[k].mean()*100:+5.2f} med {v[k].median()*100:+5.2f} (t {nw_t(by.values,max(h,1)):+.1f})"); n=k.sum()
    print(f'{et:<40} n {n:>5} | '+' | '.join(s))
print('Frente a valores del mismo día con el MISMO movimiento ayer')
P=X.PN&~X.CN; K=X.CN&~X.PN
run(P,'pz','PUT nocturno'); run(P&(X.zayer<=-1),'pz','PUT nocturno, ayer cayó'); run(P&(X.zayer.abs()<.5),'pz','PUT nocturno, ayer quieto'); run(P&(X.pz>=3),'pz','PUT nocturno z>=3')
run(P,'pz','PUT nocturno, + mismo hueco',keys=['d','bz','bg'])
run(P,'pz','  estático',X.est); run(P,'pz','  restos',~X.est)
for m in ['2026-07','2026-08','2026-09','2026-10','2026-11','2026-12']: run(P,'pz','  '+m,X.d.str[:7]==m)
run(K,'cz','CALL nocturno'); run(K&(X.zayer>=1),'cz','CALL nocturno, ayer subió')
