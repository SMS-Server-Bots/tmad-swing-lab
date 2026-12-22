# Combinaciones con MECANISMO y dato definitivo, fijadas antes de mirar. Descubrir: abr-jul + jul-oct; confirmar: signo en las tres ventanas y t>=2,5. Exceso frente a mismo día, mismo movimiento (z0) y volatilidad, sin etiqueta.
import pandas as pd,numpy as np,sys
sys.path.insert(0,'/home/claude/tmad-swing-lab'); from swing_lab.gex_strike_track import nw_t
A=pd.read_pickle('P2.pkl').sort_values(['ticker','d']); g=A.groupby('ticker')
A['cs']=A.u.isin(['High Call GEX','Very High Call GEX']); A['ps']=A.u.isin(['High Put GEX','Very High Put GEX'])
A['cs3']=g.cs.transform(lambda s:s.astype(float).rolling(5,min_periods=3).sum()); A['ps3']=g.ps.transform(lambda s:s.astype(float).rolling(5,min_periods=3).sum()); A['dg']=g.gex.diff(); A['gex_up']=(A.gex>0)&(g.gex.shift(1)<=0); A['gex_dn']=(A.gex<0)&(g.gex.shift(1)>=0); A['flip_up']=(A.trend=='↑')&(g.trend.shift(1)!='↑'); A['flip_dn']=(A.trend=='↓')&(g.trend.shift(1)!='↓'); A['dm']=A.mom-g.mom.shift(5); A['dls']=A.ls-g.ls.shift(5)
r=A[A.ticker=='SPY'].set_index('d').p20; A['mk']=A.d.map(r)>0
X=A[A.liq&~A.etf].copy(); qm=X.groupby('d').mom.rank(pct=True); X['bz']=pd.cut(X.z0,[-99,-2,-1,-.4,.4,1,2,99],labels=False); X['bv']=X.groupby('d').atr.transform(lambda s:pd.qcut(s,3,labels=False,duplicates='drop'))
H={'ACUMULACIÓN: ≥2 call surges en 5 ses., precio plano (|p5|<3%)':(X.cs3>=2)&X.cs&(X.p5.abs()<.03),
'DISTRIBUCIÓN: ≥2 put surges en 5 ses., precio plano':(X.ps3>=2)&X.ps&(X.p5.abs()<.03),
'CALL SURGE con precio cayendo (z0<-1)':X.cs&(X.z0<-1),'PUT SURGE con precio subiendo (z0>1)':X.ps&(X.z0>1),
'CALL SURGE + tendencia pasa a ↑ hoy':X.cs&X.flip_up,'PUT SURGE + tendencia pasa a ↓ hoy':X.ps&X.flip_dn,
'CALL SURGE + GEX pasa a positivo':X.cs&X.gex_up,'PUT SURGE + GEX pasa a negativo':X.ps&X.gex_dn,
'PUT SURGE en fuertes (mom 10% alto)':X.ps&(qm>=.9),'CALL SURGE en fuertes':X.cs&(qm>=.9),'PUT SURGE en hundidos':X.ps&(qm<=.1),'CALL SURGE en hundidos':X.cs&(qm<=.1),
'CALL SURGE contra mercado bajista':X.cs&~X.mk,'PUT SURGE en mercado alcista':X.ps&X.mk,
'Momentum mejora ≥40 en 5 ses. desde negativo':(X.dm>=40)&(X.mom-X.dm<0),'Momentum empeora ≥40 desde positivo':(X.dm<=-40)&(X.mom-X.dm>0),
'long_score sube ≥40 en 5 ses.':X.dls>=40,'long_score baja ≥40':X.dls<=-40,
'Todo alineado ↑ (CORE↑, GEX>0, Call Buying, CALL SURGE)':(X.trend=='↑')&(X.gex>0)&(X.sig=='Call Buying')&X.cs,'Todo alineado ↓ (CORE↓, GEX<0, Put Buying, PUT SURGE)':(X.trend=='↓')&(X.gex<0)&(X.sig=='Put Buying')&X.ps}
base=X.u=='-'
for h in(5,10,20):
    X[f'v{h}']=X[f'e{h}'].clip(*X[f'e{h}'].quantile([.005,.995])); 
for k,m in H.items():
    s=f'{k[:58]:58s} n {int(m.sum()):4d}'
    for h in(5,10,20):
        ref=X[base&~m].groupby(['d','bz','bv'])[f'v{h}'].mean().rename('ref'); y=X[m].join(ref,on=['d','bz','bv']); x=(y[f'v{h}']-y.ref).dropna()
        if len(x)<25: s+=f' | {h}d n<25'; continue
        by=x.groupby(y.d[x.index]).mean(); w=x.groupby(y.w[x.index]).mean(); s+=f" | {h}d {x.mean()*100:+.2f} (t {nw_t(by.values,h-1):+.1f}) [{'/'.join(f'{a*100:+.1f}' for a in w)}]"
    print(s)
