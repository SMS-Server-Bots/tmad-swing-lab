import pandas as pd,numpy as np,sys,glob
sys.path.insert(0,'/home/claude/tmad-swing-lab'); from swing_lab.gex_strike_track import nw_t
X=pd.read_pickle('P2.pkl'); X=X[X.liq&~X.etf].sort_values(['ticker','d']).copy()
P=pd.concat([pd.read_csv(x,usecols=['date','ticker','o','c']) for x in sorted(glob.glob('g/*.csv.gz'))]).drop_duplicates(['date','ticker'],keep='last'); P=P[P.ticker.isin(set(X.ticker)|{'SPY'})]; O=P.pivot(index='date',columns='ticker',values='o').sort_index(); Cc=P.pivot(index='date',columns='ticker',values='c').sort_index(); od=list(O.index); oi={d:i for i,d in enumerate(od)}
r1=(O.shift(-1)/O-1); r1=r1.mask(r1.abs()>.6)   # apertura->apertura
liq=X.pivot(index='d',columns='ticker',values='liq').reindex(index=O.index,columns=O.columns).fillna(False).astype(bool); uni=r1.where(liq.shift(1,fill_value=False)).mean(axis=1)
# cartera diaria: evita sesgos de salida/censura. Peso igual cada dia en los valores cuyo estado definitivo de D es favorable; retorno apertura D+1 -> apertura D+2
st={'CORE ↓ y mom<0':(X.trend=='↓')&(X.mom<0),'CORE ↑ y mom>0':(X.trend=='↑')&(X.mom>0),'GEX>0':X.gex>0,'GEX<0':X.gex<0,'CORE ↓ y GEX<0':(X.trend=='↓')&(X.gex<0),'CORE ↑ y GEX>0':(X.trend=='↑')&(X.gex>0),'long_score<=20':X.ls<=20,'long_score>=80':X.ls>=80}
wd=lambda ix:np.where(ix<='2026-07-21','abr-jul',np.where(ix<='2026-10-14','jul-oct','oct-dic'))
print('CARTERA DIARIA (sin sesgo de salida): exceso medio diario sobre el universo, pb')
nxt=r1.shift(-1); un=uni.shift(-1)
for k,m in st.items():
    W=X.assign(m=m).pivot(index='d',columns='ticker',values='m').reindex(columns=O.columns).fillna(False).astype(bool); q=nxt.reindex(W.index).where(W); e=(q.mean(axis=1)-un.reindex(W.index))[W.sum(axis=1)>=10].dropna(); w=wd(e.index)
    print(f"{k:20s} valores/día {W.sum(axis=1).mean():.0f} | {e.mean()*1e4:+.1f} pb/día (t {nw_t(e.values,3):+.1f}) [{'/'.join(f'{a*1e4:+.0f}' for a in e.groupby(w).mean())}]")
# repeticion por operacion, incluyendo censuradas
def sim(fav,et,cens):
    R=[]
    for t,g in X.assign(f=fav).groupby('ticker'):
        f=g.f.values; d=g.d.values; k=1
        while k<len(f):
            if f[k] and not f[k-1]:
                j=k+1
                while j<len(f) and f[j] and j-k<40: j+=1
                fin=j>=len(f)
                if fin and not cens: break
                a=oi[d[k]]+1; b=min(oi[d[min(j,len(f)-1)]]+1,len(od)-1)
                if b>a:
                    p,q=O[t].iloc[a],O[t].iloc[b]
                    if np.isfinite(p) and np.isfinite(q) and abs(np.log(q/p))<1: R.append((d[k],b-a,q/p-1,(1+uni.iloc[a:b]).prod()-1,fin))
                k=j
            else: k+=1
    r=pd.DataFrame(R,columns=['d','n','r','u','c']); r['x']=r.r-r.u; by=r.groupby('d').x.mean(); print(f"{et:26s} censuradas incluidas={cens} n {len(r)} ({r.c.sum()} cens.) ses {r.n.mean():.1f} exceso {r.x.mean()*100:+.2f}% med {r.x.median()*100:+.2f} t {nw_t(by.values,8):+.1f}")
for c in(False,True): sim(st['CORE ↓ y mom<0'],'COMPRAR CORE ↓',c); sim(st['CORE ↑ y mom>0'],'COMPRAR CORE ↑',c)
# 2) hundido + call surge frente a hundido sin surge, mismo dia
cs=X.u.isin(['High Call GEX','Very High Call GEX']); lo=X.groupby('d').mom.rank(pct=True); print('\nHundido (mom 10% bajo) + CALL SURGE frente a hundidos SIN etiqueta el mismo día')
for h in(5,10,20):
    X['v']=X[f'e{h}'].clip(*X[f'e{h}'].quantile([.005,.995])); 
    for th in(.05,.1,.2):
        L=lo<=th; r=X[L&(X.u=='-')].groupby('d').v.mean(); y=X[L&cs].dropna(subset=['v']); x=y.v-y.d.map(r); x=x.dropna(); by=x.groupby(y.d[x.index]).mean(); 
        f=y.loc[x.index].sort_values('d').drop_duplicates('ticker').index
        print(f"{h:2d}d ≤{th:.0%} n {len(x)} valores {y.ticker.nunique()} | {x.mean()*100:+.2f} med {x.median()*100:+.2f} gana {(x>0).mean()*100:.0f}% (t {nw_t(by.values,h-1):+.1f}) [{'/'.join(f'{a*100:+.1f}' for a in x.groupby(X.w[x.index]).mean())}] | una por valor {x[f].mean()*100:+.2f} (n {len(f)})")
L=(lo>.4)&(lo<.6); X['v']=X.e20.clip(*X.e20.quantile([.005,.995])); r=X[L&(X.u=='-')].groupby('d').v.mean(); y=X[L&cs]; x=(y.v-y.d.map(r)).dropna(); print('placebo momentum medio + CALL SURGE 20d',round(x.mean()*100,2),'n',len(x))
