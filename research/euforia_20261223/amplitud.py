# Agregados del Scanner con dato definitivo -> SPY y sectores. Variables fijadas antes: amplitud call-put surge, %GEX>0, %CORE alcista, momentum medio, call-put z medio, % Call Buying
import pandas as pd,numpy as np,glob,sys
sys.path.insert(0,'/home/claude/tmad-swing-lab'); from swing_lab.gex_strike_track import nw_t
A=pd.read_pickle('P3.pkl'); A=A[A.liq]; S=A[~A.etf].copy(); S['cs']=S.u.isin(['High Call GEX','Very High Call GEX'])*1.; S['ps']=S.u.isin(['High Put GEX','Very High Put GEX'])*1.; S['net']=S.cs-S.ps; S['gp']=(S.gex>0)*1.; S['up']=(S.trend=='↑')*1.; S['cb']=(S.sig=='Call Buying')*1.-(S.sig=='Put Buying')*1.; S['zz']=S.cz-S.pz
v=['net','ps','cs','gp','up','mom','zz','cb']
P=pd.concat([pd.read_csv(f,usecols=['date','ticker','o','c']) for f in sorted(glob.glob('g/*.csv.gz'))[-15:]]).drop_duplicates(['date','ticker'],keep='last'); SEC=['XLK','XLF','XLE','XLV','XLI','XLY','XLP','XLU','XLB','XLRE','XLC','SMH','IBB','KRE','XBI','GDX','ITB','IGV','XRT','JETS']; P=P[P.ticker.isin(set(S.ticker)|set(SEC)|{'SPY'})]; O=P.pivot(index='date',columns='ticker',values='o').sort_index(); C=P.pivot(index='date',columns='ticker',values='c').sort_index()
F={h:C.shift(-h)/O.shift(-1)-1 for h in(1,5,10)}; D=S.groupby('d')[v].mean(); n=S.groupby('d').size(); D=D[n>=300]; ch=D-D.rolling(10,min_periods=5).mean().shift(1)
print('SPY: sesiones',len(D)); w=np.where(D.index<='2026-07-21',0,np.where(D.index<='2026-10-14',1,2))
def beta(x,y,h):
    z=pd.DataFrame({'x':x,'y':y,'w':w}).dropna(); a=(z.x-z.x.mean())/z.x.std(); t=nw_t((a*(z.y-z.y.mean())).values,h); return f"{(a*(z.y-z.y.mean())).mean()/1*100:+.2f} (t {t:+.1f}) [{'/'.join(f'{q.x.corr(q.y,method=chr(115)+chr(112)+chr(101)+chr(97)+chr(114)+chr(109)+chr(97)+chr(110)):+.1f}' for _,q in z.groupby('w'))}]"
for nm,B in(('nivel',D),('cambio',ch)):
    for k in v: print(f'{nm:7s}{k:4s}',' | '.join(f"{h}d {beta(B[k],F[h]['SPY'].reindex(B.index),h)}" for h in(1,5,10)))
# sectores: valor -> ETF con mayor correlación residual hasta el 16/04 (fuera de muestra)
R=np.log(C).diff(); pre=R[R.index<'2026-04-17'].iloc[-120:]; res=pre.sub(pre['SPY'],axis=0); sec=[s for s in SEC if s in C]; cm=pd.DataFrame({s:res.corrwith(res[s]) for s in sec}); cm=cm[cm.max(axis=1)>=.35]; mp=cm.idxmax(axis=1); S['sec']=S.ticker.map(mp); G=S.dropna(subset=['sec']).groupby(['d','sec']).agg(**{k:(k,'mean') for k in v},n=('net','size')).reset_index(); G=G[G.n>=6]; print('sectores',G.sec.nunique(),'valores',S.dropna(subset=['sec']).ticker.nunique())
for h in(5,10,20):
    f=(C.shift(-h)/O.shift(-1)-1); f=f.sub(f['SPY'],axis=0).stack().rename('y'); f.index.names=['d','sec']; Z=G.merge(f.reset_index(),on=['d','sec'],how='left'); o=f'sectores {h}d'
    for k in v:
        ic=Z.dropna(subset=['y']).groupby('d').apply(lambda q:q[k].corr(q.y,method='spearman') if len(q)>=8 else np.nan,include_groups=False).dropna(); ww=ic.groupby(np.where(ic.index<='2026-07-21',0,np.where(ic.index<='2026-10-14',1,2))).mean(); o+=f" | {k} {ic.mean():+.3f} (t {nw_t(ic.values,h):+.1f}) [{'/'.join(f'{a:+.2f}' for a in ww)}]"
    print(o)
