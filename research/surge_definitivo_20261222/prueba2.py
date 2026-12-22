import pandas as pd,numpy as np,sys
sys.path.insert(0,'/home/claude/tmad-swing-lab'); from swing_lab.gex_strike_track import nw_t
X=pd.read_pickle('full.pkl'); u=X.u; X['bz']=pd.cut(X.z0,[-99,-2,-1.5,-1,-.5,0,.5,1,1.5,2,99],labels=False); X['etf']=X.cat.eq('ETFs')
CS=u.isin(['High Call GEX','Very High Call GEX']); PS=u.isin(['High Put GEX','Very High Put GEX']); CF=u.isin(['Low Call GEX','Very Low Call GEX']); PF=u.isin(['Low Put GEX','Very Low Put GEX']); BO=u.isin(['High Both Sides','Very High Both Sides']); low=X.groupby('d').mom.rank(pct=True)<=.1
flip=(X.g1<0)&(X.gex>0); jump=(X.gex-X.g1)>1.0*X.g1.abs()
K=['d','bz','etf']; R={}
for h in (1,3,5,10,20): r=X[u=='-'].groupby(K)[f'e{h}'].agg(['mean','size']); R[h]=r[r['size']>=4]['mean']; X[f'x{h}']=X[f'e{h}']-pd.Series(R[h].reindex(pd.MultiIndex.from_frame(X[K])).values,index=X.index)
def line(m,et,hs=(1,5,10,20)):
    s=[f'{et:<30} n {m.sum():>5}']
    for h in hs:
        v=X[m][f'x{h}'].dropna(); by=v.groupby(X.d[v.index]).mean(); w=[v[X.w[v.index]==k].mean()*100 for k in sorted(X.w.unique())]
        s.append(f"{h}d {v.mean()*100:+5.2f} med {v.median()*100:+5.2f} t {nw_t(by.values,max(h-1,1)):+.1f} [{'/'.join(f'{a:+.1f}' for a in w)}]" if len(v)>20 else f'{h}d -')
    print(' | '.join(s))
print('Exceso vs mismo día, mismo movimiento y tipo (ETF/acción), desde apertura; [abr-jul/jul-oct/oct-dic]')
q=X.z0.abs()<.5
for m,e in ((CS,'CALL SURGE'),(u=='Very High Call GEX','  Very High'),(CS&q,'  quieto'),(CS&(X.z0>=1),'  tras subida'),(CS&X.etf,'  ETF'),(CS&~X.etf,'  acciones'),(CS&(X.sig=='Call Buying'),'  + Call Buying'),(CS&(X.sig=='Call Selling'),'  + Call Selling'),(CS&flip,'  + GEX pasa a positivo'),(CS&jump,'  + GEX sube >100%'),(PS,'PUT SURGE'),(u=='Very High Put GEX','  Very High'),(PS&q,'  quieto'),(PS&(X.z0<=-1),'  tras caída'),(PS&X.etf,'  ETF'),(PS&(X.sig=='Put Buying'),'  + Put Buying'),(CF,'CALL FADE'),(PF,'PUT FADE'),(BO,'AMBOS LADOS'),(CS&low,'REBOTE_CALLS')): line(m,e)
X.to_pickle('full2.pkl')
