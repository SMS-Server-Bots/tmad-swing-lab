import pandas as pd,numpy as np,sys
sys.path.insert(0,'/home/claude/tmad-swing-lab'); from swing_lab.gex_strike_track import nw_t
X=pd.read_pickle('P2.pkl'); X=X[X.liq&~X.etf].sort_values(['ticker','d']).copy(); cal=sorted(X.d.unique()); ix={d:i for i,d in enumerate(cal)}; X['i']=X.d.map(ix)
# CORE+GEX: entrada apertura siguiente a señal definitiva; salida apertura siguiente a dejar de ser favorable
import glob
P=pd.concat([pd.read_csv(x,usecols=['date','ticker','o']) for x in sorted(glob.glob('g/*.csv.gz'))]).drop_duplicates(['date','ticker'],keep='last'); P=P[P.ticker.isin(set(X.ticker)|{'SPY'})]; O=P.pivot(index='date',columns='ticker',values='o').sort_index(); od=list(O.index); oi={d:i for i,d in enumerate(od)}
uni=np.log(O).diff().shift(-1).mask(lambda x:x.abs()>.6)[[t for t in O.columns if t!='SPY']].mean(axis=1).cumsum()
def sim(fav,side,et):
    R=[]
    for t,g in X.assign(f=fav).groupby('ticker'):
        f=g.f.values; d=g.d.values; k=1
        while k<len(f):
            if f[k] and not f[k-1]:
                j=k+1
                while j<len(f) and f[j] and j-k<40: j+=1
                if j>=len(f): break
                a,b=oi[d[k]]+1,oi[d[j]]+1
                if b<len(od):
                    p,q=O[t].iloc[a],O[t].iloc[b]
                    if np.isfinite(p) and np.isfinite(q) and abs(np.log(q/p))<1: R.append((d[k],b-a,side*(q/p-1),side*(uni.iloc[b-1]-uni.iloc[a-1])))
                k=j
            else: k+=1
    r=pd.DataFrame(R,columns=['d','n','ret','u']); r['x']=r.ret-r.u; w=np.where(r.d<='2026-07-21','abr-jul',np.where(r.d<='2026-10-14','jul-oct','oct-dic')); by=r.groupby('d').x.mean()
    print(f"{et:34s} n {len(r):5d} ses {r.n.mean():4.1f} neto {r.ret.mean()*100-.2:+.2f}% exceso {r.x.mean()*100:+.2f}% med {r.x.median()*100:+.2f} (t {nw_t(by.values,5):+.1f}) [{'/'.join(f'{a*100:+.1f}' for a in r.groupby(w).x.mean())}]")
up=X.trend=='↑'; dn=X.trend=='↓'; cs=X.u.isin(['High Call GEX','Very High Call GEX']); 
print('Sistema «mantener mientras sea favorable», fechas corregidas, entrada/salida en apertura siguiente')
sim(up&(X.mom>0)&(X.gex>0),1,'LARGO CORE+GEX'); sim(dn&(X.mom<0)&(X.gex<0),-1,'CORTO CORE+GEX'); sim(up&(X.mom>0),1,'LARGO CORE'); sim(dn&(X.mom<0),-1,'CORTO CORE'); sim((X.gex>0),1,'LARGO GEX>0'); sim((X.gex<0),-1,'CORTO GEX<0')
# eventos: cambio de tendencia, call buying nuevo, long score, combinaciones
g=X.groupby('ticker'); X['tr1']=g.trend.shift(1); X['s1']=g.sig.shift(1); X['g1']=g.gex.shift(1); X['bz']=pd.cut(X.z0,[-99,-2,-1.5,-1,-.5,0,.5,1,1.5,2,99],labels=False); ps=X.u.isin(['High Put GEX','Very High Put GEX']); lo=X.groupby('d').mom.rank(pct=True)
ev={'CORE pasa a ↑':up&(X.tr1!='↑')&X.tr1.notna(),'CORE pasa a ↓':dn&(X.tr1!='↓')&X.tr1.notna(),'CORE ↑ nuevo + GEX sube a >0':up&(X.tr1!='↑')&(X.g1<0)&(X.gex>0),'GEX pasa a >0':(X.g1<0)&(X.gex>0),'GEX pasa a <0':(X.g1>0)&(X.gex<0),'Call Buying nuevo':(X.sig=='Call Buying')&(X.s1!='Call Buying'),'Put Buying nuevo':(X.sig=='Put Buying')&(X.s1!='Put Buying'),'Call Buying + CALL SURGE':(X.sig=='Call Buying')&cs,'Put Buying + PUT SURGE':(X.sig=='Put Buying')&ps,'CORE ↑ + CALL SURGE':up&cs,'CORE ↓ + PUT SURGE':dn&ps,'CORE ↑ + PUT SURGE':up&ps,'CORE ↓ + CALL SURGE':dn&cs,'momentum 10% alto + CALL SURGE':(lo>.9)&cs,'momentum 10% bajo + CALL SURGE':(lo<=.1)&cs,'long_score >=90':X.ls>=90,'long_score <=10':X.ls<=10,'quieto + CALL SURGE + GEX>0 nuevo':(X.z0.abs()<.5)&cs&(X.g1<0)&(X.gex>0)}
print('\nEventos con fechas corregidas: exceso vs mismo día y mismo movimiento')
for h in(5,20):
    lo_,hi_=X[f'e{h}'].quantile([.005,.995]); X[f'c{h}']=X[f'e{h}'].clip(lo_,hi_); r=X[X.u=='-'].groupby(['d','bz'])[f'c{h}'].mean().rename('r'); X[f'x{h}']=X[f'c{h}']-X.join(r,on=['d','bz']).r
for k,m in ev.items():
    s=[]
    for h in(5,20):
        v=X[m][f'x{h}'].dropna(); by=v.groupby(X.d[v.index]).mean(); s.append(f"{h}d {v.mean()*100:+.2f} (t {nw_t(by.values,h-1):+.1f}) [{'/'.join(f'{a*100:+.1f}' for a in v.groupby(X.w[v.index]).mean())}]" if len(v)>30 else f'{h}d n<30')
    print(f'{k:34s} n {m.sum():5d} | '+' | '.join(s))
