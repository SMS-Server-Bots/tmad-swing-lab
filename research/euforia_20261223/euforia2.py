import pandas as pd,numpy as np,glob,sys
sys.path.insert(0,'/home/claude/tmad-swing-lab'); from swing_lab.gex_strike_track import nw_t
B=pd.read_pickle('euforia.pkl'); print('sesiones sin dato',list(B.index[B.n_mom.isna()]))
A=pd.read_pickle('P3.pkl'); uni=set(A[~A.etf].ticker)
P=pd.concat([pd.read_csv(f,usecols=['date','ticker','o','c','v']) for f in sorted(glob.glob('g/*.csv.gz'))]).drop_duplicates(['date','ticker'],keep='last'); P=P[P.ticker.isin(uni|{'SPY','QQQ','IWM'})]; O=P.pivot(index='date',columns='ticker',values='o').sort_index(); C=P.pivot(index='date',columns='ticker',values='c').sort_index(); V=P.pivot(index='date',columns='ticker',values='v').sort_index()
lr=np.log(C).diff(); lr=lr.mask(lr.abs()>.6); u=[t for t in C if t in uni]; liq=((C>=5)&((C*V).rolling(20).mean()>=1e7))[u]; f={h:C.shift(-h)/O.shift(-1)-1 for h in(5,10)}
# 1) uso realista con percentil bien calculado (solo días con dato; ventana 60 anteriores)
def pct(s,n=60,m=25):
    s=s.dropna(); return s.rolling(n,min_periods=m).apply(lambda a:(a[:-1]<a[-1]).mean(),raw=True)
def tabla(x,et,n=60,m=25):
    q=pct(x,n,m)
    for e,k in(('alta >=80%',q>=.8),('media',(q>.2)&(q<.8)),('baja <=20%',q<=.2)):
        d=k.index[k]; o=f'{et:9s}{e:11s} días {len(d):3d}'
        for h in(5,10):
            for t in('SPY','QQQ','IWM'): y=f[h][t].reindex(d).dropna(); o+=f' | {t}{h}d {y.mean()*100:+.2f} baja {(y<0).mean()*100:.0f}%'
        print(o)
tabla(B.n_cs,'call sg'); tabla(B.c_mom,'c_mom'); base={h:f[h].SPY.reindex(B.index) for h in f}; print('cualquier día: SPY 5d',round(base[5].mean()*100,2),'baja',round((base[5].dropna()<0).mean()*100),'% | 10d',round(base[10].mean()*100,2),'baja',round((base[10].dropna()<0).mean()*100),'%')
# 2) sustitutos con precio para c_mom y mirar 2 años
sg=lr[u].rolling(20,min_periods=15).std(); cand={}
r5=(np.log(C[u]/C[u].shift(5))/(sg*5**.5)).where(liq); r10=(np.log(C[u]/C[u].shift(10))/(sg*10**.5)).where(liq); r20=(np.log(C[u]/C[u].shift(20))/(sg*20**.5)).where(liq)
up=C[u].diff().clip(lower=0).ewm(alpha=1/14,min_periods=14).mean(); dn=(-C[u].diff().clip(upper=0)).ewm(alpha=1/14,min_periods=14).mean(); rsi=(100-100/(1+up/dn)).where(liq); ma=(C[u]>C[u].rolling(20).mean()).where(liq&C[u].rolling(20).mean().notna()).astype(float)
for k,x in(('r5',r5),('r10',r10),('r20',r20),('rsi',rsi),('ma20',ma)): cand[k]=x.mean(axis=1); cand['c_'+k]=cand[k]-cand[k].rolling(10,min_periods=5).mean().shift(1)
K=pd.DataFrame(cand); z=K.reindex(B.index); print('correlación con c_mom:',{k:round(z[k].corr(B.c_mom,method='spearman'),2) for k in K}); print('correlación con n_cs:',{k:round(z[k].corr(B.n_cs,method='spearman'),2) for k in K})
def T(x,y,h):
    q=pd.DataFrame({'x':x,'y':y}).dropna(); a=q.x.rank(); a=(a-a.mean())/a.std(); s=a*(q.y-q.y.mean()); return f'{s.mean()*100:+.2f} (t {nw_t(s.values,h):+.1f}, n {len(q)})'
old=K.index<'2026-04-17'
for k in('c_rsi','c_r5','c_r10','c_ma20'):
    print(k,'| ANTES (dic24–abr26)',{h:T(K[k][old],f[h].SPY[old],h) for h in f},'| DENTRO (abr–dic26)',{h:T(K[k][~old],f[h].SPY[~old],h) for h in f}); 
    s=[]; 
    for y,g in K[k].groupby(pd.PeriodIndex(K.index,freq='Q')): q=pd.DataFrame({'x':g,'y':f[5].SPY.reindex(g.index)}).dropna(); s.append(f'{y}:{q.x.corr(q.y,method="spearman"):+.2f}') if len(q)>25 else 0
    print('    corr por trimestre 5d',' '.join(s))
# 3) ¿aporta c_mom más que su sustituto de precio?
best='c_rsi'
for k in('n_cs','c_mom'):
    for h in(5,10):
        q=pd.concat([B[k].rename('x'),z[['c_rsi','c_r5','c_r10','r20']],f[h].SPY.reindex(B.index).rename('y')],axis=1).dropna(); M=np.column_stack([np.ones(len(q))]+[q[c].rank()/len(q) for c in('c_rsi','c_r5','c_r10','r20')]); rx=q.x.rank()/len(q); rx=rx-M@np.linalg.lstsq(M,rx,rcond=None)[0]; ry=q.y-M@np.linalg.lstsq(M,q.y,rcond=None)[0]; s=rx/rx.std()*ry; w=np.where(q.index<='2026-07-21',0,np.where(q.index<='2026-10-14',1,2)); print(f'{k} {h}d descontando los sustitutos de precio: {s.mean()*100:+.2f} (t {nw_t(s.values,h):+.1f})',(s.groupby(w).mean()*100).round(2).tolist())
# episodios de call surge alto
q=pct(B.n_cs); d=[x for x in q.index if q[x]>=.8]; print('días de call surge alto:',[(x[5:],round(B.n_cs[x]*100,1),round(f[10].SPY[x]*100,1)) for x in d])
