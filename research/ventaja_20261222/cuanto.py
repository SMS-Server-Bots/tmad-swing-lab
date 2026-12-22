# ¿El surge DEFINITIVO anticipa CUÁNTO se mueve (no hacia dónde)? 147 sesiones. Control: mismo día, mismo |z0|, misma volatilidad, mismo volumen relativo
import pandas as pd,numpy as np,sys
sys.path.insert(0,'/home/claude/tmad-swing-lab'); from swing_lab.gex_strike_track import nw_t
X=pd.read_pickle('P2.pkl'); X=X[X.liq&~X.etf].copy(); X['az']=X.z0.abs()
for h in(1,3,5,10): X[f'm{h}']=(X[f'e{h}'].abs()/(X.atr*np.sqrt(h))).clip(upper=8)
print('atr med',X.atr.median(),'vr med',X.vr.median())
X['b1']=pd.cut(X.az,[-1,.25,.5,1,1.5,2,3,99],labels=False); X['b2']=X.groupby('d').atr.transform(lambda s:pd.qcut(s,4,labels=False,duplicates='drop')); X['b3']=pd.cut(X.vr,[-1,.7,1,1.5,2.5,1e9],labels=False)
C=X[X.u=='-']; ref={h:C.groupby(['d','b1','b2','b3'])[f'm{h}'].agg(['mean','size']) for h in(1,3,5,10)}
G={'CALL SURGE':X.u.isin(['High Call GEX','Very High Call GEX']),'PUT SURGE':X.u.isin(['High Put GEX','Very High Put GEX']),'Very High (call o put)':X.u.isin(['Very High Call GEX','Very High Put GEX']),'Divergent':X.u=='Divergent Flow','CALL SURGE quieto |z0|<.5':X.u.isin(['High Call GEX','Very High Call GEX'])&(X.az<.5),'PUT SURGE quieto':X.u.isin(['High Put GEX','Very High Put GEX'])&(X.az<.5),'FADE call':X.u.isin(['Low Call GEX','Very Low Call GEX']),'FADE put':X.u.isin(['Low Put GEX','Very Low Put GEX']),'GEX<0':X.gex<0}
for k,m in G.items():
    s=f'{k:27s}'
    for h in(1,3,5,10):
        y=X[m].join(ref[h],on=['d','b1','b2','b3']); y=y[y['size']>=5].dropna(subset=[f'm{h}']); x=y[f'm{h}']-y['mean']; by=x.groupby(y.d).mean(); w=x.groupby(y.w).mean()
        s+=f" | {h}d {x.mean()/y['mean'].mean()*100:+.1f}% (t {nw_t(by.values,h):+.1f}) [{'/'.join(f'{a/y['mean'].mean()*100:+.0f}' for a in w)}]"
    print(s,'n',len(y))
