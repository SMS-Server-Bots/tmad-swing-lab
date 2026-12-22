import pandas as pd,numpy as np,sys,warnings; warnings.filterwarnings('ignore')
sys.path.insert(0,'/home/claude/tmad-swing-lab'); from swing_lab.gex_strike_track import nw_t
from sklearn.ensemble import HistGradientBoostingRegressor as G
X=pd.read_pickle('P2.pkl'); X=X[X.liq&~X.etf].sort_values(['ticker','d']).copy(); g=X.groupby('ticker')
sm={'Call Buying':2,'Put Selling':1,'Neutral':0,'Call Selling':-1,'Put Buying':-2}; tm={'↑':1,'→':0,'↓':-1}
um=lambda u:u.map({'Very High Call GEX':3,'High Call GEX':2,'Low Put GEX':1,'Very Low Put GEX':1,'-':0,'Low Call GEX':-1,'Very Low Call GEX':-1,'High Put GEX':-2,'Very High Put GEX':-3}).fillna(0)
for p in('','o_'): X[p+'S']=X[p+'sig'].map(sm); X[p+'T']=X[p+'trend'].map(tm); X[p+'U']=um(X[p+'u']); X[p+'U1']=X.groupby('ticker')[p+'U'].shift(1); X[p+'dm']=X[p+'mom']-X.groupby('ticker')[p+'mom'].shift(1); X[p+'mr']=X.groupby('d')[p+'mom'].rank(pct=True)
X['gs']=np.sign(X.gex)*np.log1p(X.gex.abs()/X.dv*100); X['dg']=X.gs-X.groupby('ticker').gs.shift(1); m=X.drop_duplicates('d').set_index('d'); spy=pd.read_pickle('spy.pkl'); X['m5']=X.d.map(spy.c.pct_change(5)); X['m20']=X.d.map(spy.c.pct_change(20))
px=['z0','q','p5','p20','vr','clv','atr']; sc=['S','T','U','U1','mom','dm','mr']; fs={'solo precio':px,'precio+escáner CORREGIDO':px+sc+['gs','dg'],'precio+escáner FOTO':px+['o_'+c for c in sc]+['gs','dg'],'corregido+mercado':px+sc+['gs','dg','m5','m20']}
cal=sorted(X.d.unique())
for H in(5,10):
    X['y']=X.groupby('d')[f'e{H}'].rank(pct=True)-.5; e=X[f'e{H}']
    for ini,lab in((40,'desde jun (todo)'),(cal.index('2026-07-22')+25,'desde sep')):
        for k,f in fs.items():
            if 'FOTO' in k and ini==40: continue
            tr0=0 if 'FOTO' not in k else cal.index('2026-07-22'); out=[]
            for s in range(ini,len(cal),5):
                a=X[X.d.isin(cal[tr0:s-H-1])&X.y.notna()]; b=X[X.d.isin(cal[s:s+5])]
                if len(b)==0 or len(a)<5000: continue
                M=G(max_iter=150,learning_rate=.05,max_leaf_nodes=15,min_samples_leaf=300,l2_regularization=5,random_state=0).fit(a[f],a.y); out.append(b.assign(p=M.predict(b[f]))[['d','p',f'e{H}']])
            o=pd.concat(out).dropna(); o['e']=o[f'e{H}'].clip(*o[f'e{H}'].quantile([.005,.995])); ic=o.groupby('d').apply(lambda z:z.p.corr(z.e,method='spearman'),include_groups=False); o['r']=o.groupby('d').p.rank(pct=True); sp=o[o.r>.9].groupby('d').e.mean()-o[o.r<=.1].groupby('d').e.mean()
            print(f"{H:2d}d {lab:17s} {k:26s} días {len(ic)} IC {ic.mean():+.3f} (t {nw_t(ic.values,H-1):+.1f}) | decil alto−bajo {sp.mean()*100:+.2f}% (t {nw_t(sp.values,H-1):+.1f}) mitades {sp.iloc[:len(sp)//2].mean()*100:+.2f}/{sp.iloc[len(sp)//2:].mean()*100:+.2f}",flush=True)
