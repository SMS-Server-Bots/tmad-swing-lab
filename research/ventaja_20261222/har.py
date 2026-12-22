# Previsión de volatilidad a 5 sesiones entrenada SOLO hasta 30/10/2026 (2 años de precios); prueba nov-dic. Luego previsión / IV de la semana.
import pandas as pd,numpy as np,glob,sys
sys.path.insert(0,'/home/claude/tmad-swing-lab'); from swing_lab.gex_strike_track import nw_t
from sklearn.ensemble import HistGradientBoostingRegressor as G
X=pd.read_pickle('P2.pkl'); uni=set(X[~X.etf].ticker); D=pd.read_pickle('volrel.pkl'); al=uni|set(D.t)|{'SPY'}
P=pd.concat([pd.read_csv(x,usecols=['date','ticker','o','h','l','c','v']) for x in sorted(glob.glob('g/*.csv.gz'))]).drop_duplicates(['date','ticker'],keep='last'); P=P[P.ticker.isin(al)].sort_values(['ticker','date']).reset_index(drop=True); g=P.groupby('ticker')
P['r']=np.log(P.c/g.c.shift(1)); P.loc[P.r.abs()>.6,'r']=np.nan; P['r2']=P.r**2; P['pk']=np.log(P.h/P.l)**2/(4*np.log(2)); P['on']=np.log(P.o/g.c.shift(1))**2; P.loc[P.on>.36,'on']=np.nan
roll=lambda c,n:np.sqrt(g[c].transform(lambda s:s.rolling(n,min_periods=int(n*.8)).mean())*252)
f=[]
for n in(1,5,20,60): 
    for c in('pk','r2') if n>1 else('pk',): P[f'{c}{n}']=np.log(roll(c,n).clip(lower=.02)); f.append(f'{c}{n}')
P['on20']=np.log(roll('on',20).clip(lower=.01)); P['z']=P.r/np.exp(P.r220)*252**.5; P['az']=P.z.abs(); P['vr']=np.log(P.v/g.v.transform(lambda s:s.rolling(20).mean())); P['dv']=np.log((P.c*P.v).groupby(P.ticker).transform(lambda s:s.rolling(20).mean())); f+=['on20','z','az','vr','dv']
sp=P[P.ticker=='SPY'].set_index('date'); P['spk5']=P.date.map(sp.pk5); P['spk20']=P.date.map(sp.pk20); f+=['spk5','spk20']
P['y']=np.log(np.sqrt(g.r2.transform(lambda s:s.shift(-5).rolling(5,min_periods=5).mean())*252).clip(lower=.03))
E=pd.read_csv('edgar.csv.gz',usecols=['ticker','form','filing_date','items']); E=E[(E.form=='8-K')&E['items'].fillna('').str.contains('2.02',regex=False)]
cal=sorted(P.date.unique()); ix={d:i for i,d in enumerate(cal)}; import bisect
bad=set()
for t,d in zip(E.ticker,E.filing_date):
    i=bisect.bisect_left(cal,d)
    for k in range(i-6,i+2):
        if 0<=k<len(cal): bad.add((t,cal[k]))
P['earn']=[(t,d) in bad for t,d in zip(P.ticker,P.date)]
tr=P[(P.date<='2026-10-22')&P.y.notna()&~P.earn&(P.c>=5)&P.pk60.notna()&P.ticker.isin(uni)]; print('entrenamiento',len(tr),tr.date.min(),tr.date.max())
M=G(max_iter=250,learning_rate=.05,max_leaf_nodes=31,min_samples_leaf=400,l2_regularization=5,random_state=0).fit(tr[f],tr.y); P['pred']=np.where(P.pk60.notna(),M.predict(P[f]),np.nan)
T=P[(P.date>'2026-10-30')&P.y.notna()&~P.earn&(P.c>=5)&P.ticker.isin(uni)]
ic=lambda a,b,d:pd.DataFrame({'a':a,'b':b,'d':d}).dropna().groupby('d').apply(lambda z:z.a.corr(z.b,method='spearman'),include_groups=False).mean()
print('fuera de muestra, corr por día con la vol realizada: RV20',round(ic(T.r220,T.y,T.date),3),'modelo',round(ic(T.pred,T.y,T.date),3))
D=D.merge(P[['ticker','date','pred','y']].rename(columns={'ticker':'t','date':'S'}),on=['t','S'],how='left'); D['liv']=np.log(D.iv); D['sesgo']=D.y-D.liv
print('corr por día con vol realizada: IV semana',round(ic(D.liv,D.y,D.S),3),'modelo',round(ic(D.pred,D.y,D.S),3)); D['edge']=D.pred-D.liv; D['edge0']=np.log(D.r20)-D.liv
for c in('edge0','edge'): 
    b=D.dropna(subset=[c,'sesgo']).groupby('S').apply(lambda z:z[c].corr(z.sesgo,method='spearman'),include_groups=False); print(c,'corr con (realizada/IV)',round(b.mean(),3),'t',round(nw_t(b.values,5),1),'n ses',len(b))
D.to_pickle('volrel2.pkl')
def go(D,c,et,k=5):
    D=D.dropna(subset=[c]).copy(); D['q']=D.groupby('S')[c].transform(lambda s:pd.qcut(s.rank(method='first'),k,labels=False)+1 if len(s)>=k*8 else np.nan); D=D.dropna(subset=['q']); D['r']=D.ret.clip(upper=6); m=D.groupby(['S','q']).r.mean().unstack(); ls=m[k]-m[1]; w=ls.groupby(pd.to_datetime(ls.index).strftime('%V')).mean()
    vr=np.exp(D.sesgo).groupby(D.q).median(); print(f"{c:6s} {et:22s} ses {len(ls)} | {' '.join(f'{v*100:+.0f}%' for v in m.mean())} | alto−bajo {ls.mean()*100:+.1f}% (t {nw_t(ls.values,5):+.1f}) días>0 {(ls>0).mean()*100:.0f}% sem {' '.join(f'{v*100:+.0f}' for v in w)} | realizada/IV {' '.join(f'{v:.2f}' for v in vr)}")
for c in('edge0','edge'):
    go(D,c,'todos'); go(D[D.oi>=200],c,'OI≥200'); go(D[(D.oi>=500)&(D.dv>=1e8)],c,'líquidos'); go(D,c,'decil extremo',10)
# ¿aporta el Scanner definitivo a la previsión? residuo del modelo de precios
Z=X[X.liq&~X.etf].merge(P[['ticker','date','pred','y','earn']].rename(columns={'date':'d'}),on=['ticker','d']); Z=Z[~Z.earn]; Z['res']=Z.y-Z.pred; Z['gs']=np.sign(Z.gex)*np.log1p(Z.gex.abs()/Z.dv*100); Z['amom']=Z.mom.abs(); Z['acz']=Z.cz; Z['cs']=Z.u.str.contains('High Call',na=False)*1.; Z['ps']=Z.u.str.contains('High Put',na=False)*1.
Z=Z[Z.d>'2026-10-30']
for c in('gs','amom','mom','ls','cz','pz','ivz','cs','ps','pc','rsi'):
    b=Z.dropna(subset=[c,'res']).groupby('d').apply(lambda z:z[c].corr(z.res,method='spearman') if z[c].nunique()>1 else np.nan,include_groups=False).dropna(); print('residuo ~',c,round(b.mean(),3),'t',round(nw_t(b.values,5),1),end=' | ')
