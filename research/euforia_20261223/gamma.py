# HIPÓTESIS fijada antes de mirar (Baltussen y otros, 2021): con gamma negativa (GEX total definitivo de la VÍSPERA < 0) el movimiento del día continúa de 15:30 a 16:00; con gamma positiva no, o se revierte.
# señal = signo(cierre víspera -> 15:30). Resultado = signo × retorno 15:30->15:59. Principal: |movimiento| >= 1 sigma diaria. Estadística por sesión. Se excluye la media sesión 27/11.
import pandas as pd,numpy as np,sys
sys.path.insert(0,'/home/claude/tmad-swing-lab'); from swing_lab.gex_strike_track import nw_t
V=pd.read_pickle('velas.pkl').reset_index().rename(columns={'level_0':'ticker','level_1':'d'}); V=V[(V.d!='2026-11-27')&(V.hfin>='15:55')]
P=pd.read_pickle('P3.pkl').sort_values(['ticker','d']); cal=sorted(P.d.unique()); nx=dict(zip(cal[:-1],cal[1:])); K=P[['ticker','d','gex','dv','px','q','liq','etf','u','atr']].copy(); K['dd']=K.d; K['d']=K.d.map(nx)
X=V.merge(K.drop(columns='dd'),on=['ticker','d']); X=X[(X.px>=5)&(X.dv>=1e7)]
X['r']=X['15:30']/X.px-1; X=X[X.r.abs()<.6]; X['ult']=X['fin']/X['15:30']-1; X['s']=X.r/X.q; X['gd']=X.gex/X.dv   # GEX en $ por 1% / volumen $ medio
sp=X[X.ticker=='SPY'].set_index('d'); X['mk_ult']=X.d.map(sp.ult); X['mk_r']=X.d.map(sp.r); print('valor-sesiones',len(X),'sesiones',X.d.nunique(),X.d.min(),X.d.max(),'GEX<0',round((X.gex<0).mean(),2)); X.to_pickle('gamma.pkl')
ses=sorted(X.d.unique()); mid=ses[len(ses)//2]
def show(et,D,y):
    by=y.groupby(D.d).mean(); a=by.index<mid; print(f"{et:52s} n {len(y):5d} ses {len(by)} | {y.mean()*1e4:+.1f} pb (por sesión {by.mean()*1e4:+.1f}, t {nw_t(by.values,2):+.1f}) acierta {(y>0).mean()*100:.0f}% [{by[a].mean()*1e4:+.1f}/{by[~a].mean()*1e4:+.1f}]"); return by
for nm,F in(('ACCIONES',X[~X.etf]),('ETF',X[X.etf])):
    print('==',nm)
    for u in(1,2):
        M=F[F.s.abs()>=u]; g={}
        for et,m in((f'|mov|>={u}s GEX<0',M.gex<0),(f'|mov|>={u}s GEX>0',M.gex>0)):
            D=M[m]; g[et]=show(et+' (a favor del día)',D,np.sign(D.r)*D.ult); show('   descontando SPY',D,np.sign(D.r)*(D.ult-D.mk_ult))
        a,b=g.values(); z=(a-b).dropna(); print(f"   DIFERENCIA GEX<0 − GEX>0: {z.mean()*1e4:+.1f} pb t {nw_t(z.values,2):+.1f}")
# intensidad: quintil de GEX relativo al volumen
F=X[~X.etf&(X.s.abs()>=1)&X.gd.notna()].copy(); F['q5']=F.groupby('d').gd.transform(lambda s:pd.qcut(s.rank(method='first'),5,labels=False) if len(s)>=25 else pd.Series(np.nan,index=s.index)); y=np.sign(F.r)*(F.ult-F.mk_ult); print('por quintil de GEX/volumen (1=más negativo):',{int(k)+1:round(v*1e4,1) for k,v in y.groupby(F.q5).mean().items()})
# índices, todos los días
I=X[X.ticker.isin(['SPY','QQQ','IWM','DIA'])]; show('ÍNDICES GEX<0',I[I.gex<0],(np.sign(I.r)*I.ult)[I.gex<0]); show('ÍNDICES GEX>0',I[I.gex>0],(np.sign(I.r)*I.ult)[I.gex>0])
# segunda hipótesis (misma lógica): primera media hora -> 10:00 a 15:30
X['r0']=X['10:00']/X.px-1; X['res']=X['15:30']/X['10:00']-1; X['s0']=X.r0/X.q; X['mres']=X.d.map(X[X.ticker=='SPY'].set_index('d').res)
for u in(1,2):
    for et,m in((f'1ª media hora >={u}s, GEX<0 (descontando SPY)',X.gex<0),(f'1ª media hora >={u}s, GEX>0 (descontando SPY)',X.gex>0)):
        D=X[m&~X.etf&(X.s0.abs()>=u)]; show(et,D,np.sign(D.r0)*(D.res-D.mres))
