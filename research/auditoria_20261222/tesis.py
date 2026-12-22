import pandas as pd,numpy as np,sys
sys.path.insert(0,'/home/claude/tmad-swing-lab'); from swing_lab.gex_strike_track import nw_t
X=pd.read_pickle('P2.pkl'); import glob
P=pd.concat([pd.read_csv(x,usecols=['date','ticker','o','h','l','c']) for x in sorted(glob.glob('g/*.csv.gz'))]).drop_duplicates(['date','ticker'],keep='last'); P=P[P.ticker.isin(set(X[X.etf].ticker)|{'SPY'})].sort_values(['ticker','date']); g=P.groupby('ticker')
P['on']=g.o.shift(-1)/P.c-1; P['oc']=g.c.shift(-1)/g.o.shift(-1)-1; P['cc']=g.c.shift(-1)/P.c-1; P['o3']=g.c.shift(-3)/g.o.shift(-1)-1; P['o5']=g.c.shift(-5)/g.o.shift(-1)-1; P['hoy']=P.c/g.c.shift(1)-1; P['p5']=P.c/g.c.shift(5)-1
E=X[X.etf][['ticker','d','u','trend','w']].merge(P[['ticker','date','on','oc','cc','o3','o5','hoy','p5']],left_on=['ticker','d'],right_on=['ticker','date'])
main=['SPY','QQQ','IWM','DIA']; ps=E.u.isin(['High Put GEX','Very High Put GEX','High Both Sides','Very High Both Sides']); cs=E.u.isin(['High Call GEX','Very High Call GEX'])
print('sesiones',E.d.nunique(),'disponibilidad principales',E[E.ticker.isin(main)].groupby('ticker').size().to_dict())
def rep(m,et):
    y=E[m]; print(f"{et:52s} n {len(y):4d} días {y.d.nunique():3d} | "+' | '.join(f"{k} {y[k].mean()*100:+.2f}% baja {(y[k].dropna()<0).mean()*100:.0f}%" for k in('on','oc','cc','o3','o5')))
M=E.ticker.isin(main); up=(E.trend=='↑'); cont=up&(E.p5>0)
print('on=noche, oc=apertura→cierre día sig., cc=cierre→cierre, o3/o5=desde apertura')
rep(M,'PRINCIPALES todos'); rep(M&up,'  CORE ↑'); rep(M&up&ps,'  CORE ↑ + PUT SURGE'); rep(M&up&~ps,'  CORE ↑ sin PUT SURGE'); rep(M&cont&ps,'  CORE ↑ y sube 5 ses. + PUT SURGE (tesis)'); rep(M&cont&~ps,'  CORE ↑ y sube 5 ses. sin PUT SURGE')
rep(M&ps,'  PUT SURGE cualquiera'); rep(M&ps&(E.hoy>0),'  PUT SURGE en día alcista'); rep(M&~ps&(E.hoy>0),'  día alcista sin surge'); rep(M&cs,'  CALL SURGE')
print(E[M&cont&ps][['d','ticker','u','hoy','on','oc','o3','o5']].round(4).to_string(index=False))
def dif(m,b,et):
    r=E[b].groupby('d')[['on','oc','cc','o3','o5']].mean(); y=E[m].join(r,on='d',rsuffix='_b'); s=[]
    for k,h in(('oc',1),('cc',1),('o3',3),('o5',5)):
        v=(y[k]-y[k+'_b']).dropna(); by=v.groupby(y.d[v.index]).mean(); s.append(f"{k} {v.mean()*100:+.2f} (t {nw_t(by.values,h):+.1f})")
    print(f'{et:45s} n {m.sum()} | '+' | '.join(s))
A=E.ticker.notna(); print('\nTodos los ETF, frente a ETF del mismo día y mismo estado sin surge'); dif(cont&ps,cont&~ps&~cs,'CORE ↑ + sube 5 ses. + PUT SURGE'); dif(ps,~ps&~cs,'PUT SURGE'); dif(cs,~ps&~cs,'CALL SURGE'); dif(cont&cs,cont&~ps&~cs,'CORE ↑ + CALL SURGE')
# amplitud nocturna de ETF
b=E.assign(ps=ps,cs=cs).groupby('d').agg(p=('ps','mean'),c=('cs','mean')); s=P[P.ticker=='SPY'].set_index('date'); 
for k in('on','oc','cc','o3','o5'): print('amplitud put−call ETF → SPY',k,round((b.p-b.c).corr(s[k].reindex(b.index),method='spearman'),3))
