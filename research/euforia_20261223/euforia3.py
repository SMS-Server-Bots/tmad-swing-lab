import pandas as pd,numpy as np,glob
A=pd.read_pickle('P3.pkl'); S=A[A.liq&~A.etf].copy(); cs=['High Call GEX','Very High Call GEX']; g=S.groupby('d'); n=g.size(); x=g.u.apply(lambda s:s.isin(cs).mean())[n>=300]; src=g.fuente.agg(lambda s:s.mode()[0])
P=pd.concat([pd.read_csv(f,usecols=['date','ticker','o','c']) for f in sorted(glob.glob('g/*.csv.gz'))[-15:]]).drop_duplicates(['date','ticker'],keep='last'); P=P[P.ticker.isin(['SPY','QQQ','IWM'])]; O=P.pivot(index='date',columns='ticker',values='o').sort_index(); C=P.pivot(index='date',columns='ticker',values='c').sort_index(); cal=list(C.index); ix={d:i for i,d in enumerate(cal)}
q=x.rolling(61,min_periods=26).apply(lambda a:(a[:-1]<a[-1]).mean(),raw=True); print('lecturas recientes:',[(d,round(x[d]*100,1),round(q[d],2),src[d]) for d in x.index[-8:]])
rng=np.random.default_rng(0)
def epi(sel,h=10):
    e=[];last=-99
    for d in sel:
        i=ix[d]
        if i-last>=h and i+h<len(cal): e.append(d); last=i
    return e
ret=lambda d,h,t='SPY':C[t].iloc[ix[d]+h]/O[t].iloc[ix[d]+1]-1
for th in(.7,.8,.9):
    hi=[d for d in q.index if q[d]>=th]; e=epi(hi); r=np.array([ret(d,10) for d in e]); al=[d for d in q.dropna().index if ix[d]+10<len(cal)]; base=np.array([ret(d,10) for d in al]); 
    # azar: mismo nº de episodios no solapados elegidos al azar
    pm=[]
    for _ in range(4000):
        z=epi(sorted(rng.choice(al,size=len([d for d in hi if ix[d]+10<len(cal)]),replace=False))); pm.append(np.mean([ret(d,10) for d in z]))
    print(f'umbral {th}: episodios no solapados {len(e)} media SPY 10d {r.mean()*100:+.2f}% baja {(r<0).mean()*100:.0f}% | base {base.mean()*100:+.2f}% baja {(base<0).mean()*100:.0f}% | p azar {np.mean(np.array(pm)<=r.mean()):.3f}',[(d[5:],round(v*100,1)) for d,v in zip(e,r)])
hi=[d for d in q.index if q[d]>=.8]
for h in(1,2,3,5,10,15,20): r=[ret(d,h) for d in hi if ix[d]+h<len(cal)]; print(f'{h}d {np.mean(r)*100:+.2f}% baja {np.mean(np.array(r)<0)*100:.0f}%',end=' | ')
print(); 
# sin la caída de noviembre-diciembre, y con etiqueta de otra definición (z>=2 directamente) 
r=[ret(d,10) for d in hi if d<'2026-10-15']; print('solo antes del 15/10:',round(np.mean(r)*100,2),'baja',round(np.mean(np.array(r)<0)*100),'n',len(r)); 
lo=epi([d for d in q.index if q[d]<=.2]); r=np.array([ret(d,10) for d in lo]); print('call surge BAJO, episodios',len(lo),round(r.mean()*100,2),'baja',round((r<0).mean()*100))
x.rename('pct_call_surge').round(5).to_csv('euforia_seed.csv')
