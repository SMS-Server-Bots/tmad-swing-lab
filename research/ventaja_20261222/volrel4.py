import pandas as pd,numpy as np,sys
sys.path.insert(0,'/home/claude/tmad-swing-lab'); from swing_lab.gex_strike_track import nw_t
D=pd.read_pickle('volrel3.pkl'); X=pd.read_pickle('P2.pkl'); etf=set(X[X.etf].ticker); D['etf']=D.t.isin(etf); D['r']=D.ret.clip(upper=6)
D['exw']=D.ex; L=D[(D.oi>=500)&(D.dv>=1e8)&~D.etf].copy(); print('líquidos sin ETF: n',len(L),'por día',round(L.groupby('S').size().mean()),'valores',L.t.nunique(),'vencimientos',L.ex.nunique())
def spread(L,c='zz',n=10,cost=0.,rcol='r'):
    k=L.groupby('S')[c].rank(method='first'); N=L.groupby('S')[c].transform('size'); hi=L[k>N-n]; lo=L[k<=n]; ok=N.groupby(L.S).first()>=4*n; a=hi.groupby('S')[rcol].mean()-cost; b=-lo.groupby('S')[rcol].mean()-cost; return a[ok],b[ok],hi[hi.S.map(ok)],lo[lo.S.map(ok)]
rng=np.random.default_rng(1)
for c in('zz','edge0'):
  for n in(5,10,20):
    a,b,hi,lo=spread(L,c,n); s=a+b; ew=pd.concat([hi.assign(s=hi.r),lo.assign(s=-lo.r)]).groupby('ex').s.mean()*2
    p=[]
    for _ in range(500):
        Z=L.copy(); Z['pp']=rng.random(len(Z)); x,y,_,_=spread(Z,'pp',n); p.append((x+y).mean())
    top=pd.concat([hi.r-hi.r.mean(),-(lo.r-lo.r.mean())]); tt=pd.concat([hi.assign(q=hi.r),lo.assign(q=-lo.r)]); con=tt.groupby('t').q.sum().sort_values(); drop=set(con.index[-3:]); a2,b2,_,_=spread(L[~L.t.isin(drop)],c,n)
    big=ew[pd.concat([hi,lo]).groupby('ex').size()>=20]
    print(f"{c} lista {n:2d}+{n:2d}: comprar {a.mean()*100:+.0f}% vender {b.mean()*100:+.0f}% suma {s.mean()*100:+.1f}% (t {nw_t(s.values,5):+.1f}; p permut {np.mean(np.array(p)>=s.mean()):.3f}) días>0 {(s>0).mean()*100:.0f}% | sin 3 mejores valores {(a2+b2).mean()*100:+.1f}% | mediana hi {hi.r.median()*100:+.0f} lo {lo.r.median()*100:+.0f} | por vencimiento {' '.join(f'{k[5:]}:{v*100:+.0f}' for k,v in big.items())} (t {big.mean()/big.std()*len(big)**.5:.1f}) | con 4% de coste por pata {(s.mean()-.08)*100:+.1f}%")
a,b,hi,lo=spread(L,'zz',10); print('IV media comprados',round(hi.iv1.median(),2),'vendidos',round(lo.iv1.median(),2),'| peor día',round((a+b).min(),2),'| más frecuentes compra',hi.t.value_counts().head(8).to_dict(),'venta',lo.t.value_counts().head(8).to_dict())
# control: ¿es RV reciente que se repite o el retorno a la media de la IV? regresion simple de (realizada/IV) dentro de día
E=D[D.etf]; a,b,_,_=spread(E,'zz',5); print('ETF 5+5',round((a+b).mean()*100,1),len(a))
