import pandas as pd,numpy as np,sys
sys.path.insert(0,'/home/claude/tmad-swing-lab'); from swing_lab.gex_strike_track import nw_t
X=pd.read_pickle('noct.pkl')
g=X.assign(eq=(X.pz==X.pz2)&(X.cz==X.cz2)).groupby('d').eq.mean(); print('cambio de régimen:',{k:round(v,2) for k,v in g['2026-10-07':'2026-10-23'].items()},'| días estáticos',(g>.9).sum(),'de',len(g))
est=X.d.map(g)>.9; X['PN']=(X.pz>=2)&(est|(X.pz2<1)); X['CN']=(X.cz>=2)&(est|(X.cz2<1)); X['est']=est
ref=X[~X.PN&~X.CN&(X.pz<2)&(X.cz<2)].groupby('d')[['e0','e1','e3','e5']].mean()
for h in (0,1,3,5): X[f'f{h}']=X[f'e{h}']-X.d.map(ref[f'e{h}'])
def line(g,et):
    s=[f'{et:<44} n {len(g):>5} ses {g.d.nunique():>3}']
    for h in (0,1,3,5):
        x=g[g[f'f{h}'].notna()]; by=x.groupby('d')[f'f{h}'].mean()
        s.append(f"{h}d {x[f'f{h}'].mean()*100:+5.2f} med {x[f'f{h}'].median()*100:+5.2f} (t {nw_t(by.values,max(h,1)):+.1f})" if len(by)>8 else f'{h}d -')
    print(' | '.join(s))
print('Exceso frente a los valores sin surge del MISMO día, desde la APERTURA')
for nm,m,z in (('PUT',X.PN&~X.CN,'pz'),('CALL',X.CN&~X.PN,'cz')):
    print('##',nm,'SURGE NOCTURNO')
    line(X[m],'todos'); line(X[m&(X[z]>=3)],'z>=3'); line(X[m&(X[z]>=4)],'z>=4')
    line(X[m&(X.zayer.abs()<.5)],'ayer quieto'); line(X[m&(X.zayer.abs()<.5)&(X[z]>=3)],'ayer quieto, z>=3')
    line(X[m&(X.zayer<=-1)],'ayer cayó >=1σ'); line(X[m&(X.zayer>=1)],'ayer subió >=1σ')
    line(X[m&est],'  estático (jul–15 oct)'); line(X[m&~est],'  restos (desde 16 oct)')
    line(X[m&est&(X[z]>=3)],'  estático z>=3'); line(X[m&~est&(X[z]>=3)],'  restos z>=3')
I=X[X.ticker.isin(['SPY','QQQ','DIA','IWM'])]
P=pd.read_pickle('P.pkl'); 
for t in ['SPY','QQQ','DIA','IWM']:
    p=P[P.ticker==t].set_index('date').sort_index(); 
    for h in (0,1,3,5): X.loc[X.ticker==t,f'b{h}']=X[X.ticker==t].d.map(p.c.shift(-h)/p.o-1)
I=X[X.ticker.isin(['SPY','QQQ','DIA','IWM'])]
print('## ÍNDICES, retorno bruto desde la apertura')
for et,m in (('PUT nocturno',I.PN),('CALL nocturno',I.CN),('nada',~I.PN&~I.CN)):
    by=I[m]; print(et,'casos',len(by),'días',by.d.nunique(),{h:f"{by[f'b{h}'].mean()*100:+.2f}% (sube {(by[f'b{h}'].dropna()>0).mean()*100:.0f}%)" for h in (0,1,3,5)})
X.to_pickle('noct2.pkl')
