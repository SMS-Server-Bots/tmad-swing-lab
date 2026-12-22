import pandas as pd,numpy as np,sys
sys.path.insert(0,'/home/claude/tmad-swing-lab'); from swing_lab.gex_strike_track import nw_t
X=pd.read_pickle('panel.pkl'); u=X.u.fillna('-')
X['bz']=pd.cut(X.z0,[-99,-2,-1.5,-1,-.5,0,.5,1,1.5,2,99],labels=False)
CS=u.isin(['High Call GEX','Very High Call GEX']); PS=u.isin(['High Put GEX','Very High Put GEX']); VC=u=='Very High Call GEX'; VP=u=='Very High Put GEX'; CF=u.isin(['Low Call GEX','Very Low Call GEX']); PF=u.isin(['Low Put GEX','Very Low Put GEX']); BO=u.isin(['High Both Sides','Very High Both Sides'])
ctl=X[u=='-']; mid=sorted(X.d.unique())[X.d.nunique()//2]; low=X.groupby('d').mom.rank(pct=True)<=.1
def line(m,et,hs=(1,3,5,10,20)):
    s=[f'{et:<38} n {m.sum():>5}']
    for h in hs:
        r=ctl.groupby(['d','bz'])[f'e{h}'].agg(['mean','size']); r=r[r['size']>=5]['mean'].rename('r'); y=X[m].join(r,on=['d','bz']); v=(y[f'e{h}']-y.r).dropna(); by=v.groupby(y.d[v.index]).mean()
        a,b=[v[(y.d[v.index]<mid)==f].mean()*100 for f in(True,False)]
        s.append(f"{h}d {v.mean()*100:+5.2f} (t {nw_t(by.values,max(h-1,1)):+.1f}; {a:+.1f}/{b:+.1f})" if len(v)>20 else f'{h}d -')
    print(' | '.join(s))
print('Exceso vs valores del mismo día, sin etiqueta y mismo movimiento; entrada apertura siguiente; (1ª mitad/2ª mitad)')
for m,e in ((CS,'CALL SURGE'),(VC,'  Very High'),(CS&(X.z0.abs()<.5),'  quieto'),(CS&(X.z0>=1),'  tras subida'),(CS&(X.z0<=-1),'  tras caída'),(PS,'PUT SURGE'),(VP,'  Very High'),(PS&(X.z0.abs()<.5),'  quieto'),(PS&(X.z0<=-1),'  tras caída'),(PS&(X.z0>=1),'  tras subida'),(CF,'CALL FADE'),(PF,'PUT FADE'),(BO,'AMBOS LADOS'),(CS&low,'REBOTE_CALLS (mom 10% bajo+CS)'),(low&(u=='-'),'  mom bajo sin etiqueta')): line(m,e)
