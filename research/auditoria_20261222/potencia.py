import pandas as pd,numpy as np,sys
sys.path.insert(0,'/home/claude/tmad-swing-lab'); from swing_lab.gex_strike_track import nw_t
A=pd.read_pickle('P2.pkl'); A=A[A.liq]
def se(m,h,X):
    v=X[f'e{h}'].clip(*X[f'e{h}'].quantile([.005,.995])); b=v[m].groupby(X.d[m]).mean()-v[~m].groupby(X.d[~m]).mean(); b=b.dropna(); t=nw_t(b.values,h-1); return b.mean(),abs(b.mean()/t),len(b)
X=A[~A.etf]; q=X.groupby('d').mom.rank(pct=True); cs=X.u.isin(['High Call GEX','Very High Call GEX']); ps=X.u.isin(['High Put GEX','Very High Put GEX'])
for n,m in {'CALL SURGE':cs,'PUT SURGE':ps,'CALL FADE':X.u.isin(['Low Call GEX','Very Low Call GEX']),'REBOTE_CALLS':cs&(q<=.1),'CORE ↑':X.trend=='↑','CORE ↓':X.trend=='↓','GEX<0':X.gex<0,'Call Buying':X.sig=='Call Buying'}.items():
    print(f'{n:14s}',' | '.join(f'{h}d efecto {a*100:+.2f} mínimo detectable ±{2.8*s*100:.2f}' for h in(5,20) for a,s,k in[se(m,h,X)]))
E=A[A.ticker.isin(['SPY','QQQ','IWM','DIA'])]; print('ETF principales put surge días',E[E.u.isin(['High Put GEX','Very High Put GEX'])].d.nunique(),'desv 5d',round(E.r5.std()*100,2) if 'r5' in E else '')
