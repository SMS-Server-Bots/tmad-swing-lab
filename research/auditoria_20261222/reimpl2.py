# Reimplementación independiente (sin leer spike_fade.py): SOBREEXT joven, SPIKE, segundo fallo, con guardas de split
import pandas as pd,numpy as np,glob,sys
sys.path.insert(0,'/home/claude/tmad-swing-lab'); from swing_lab.gex_strike_track import nw_t
P=pd.concat([pd.read_csv(x) for x in sorted(glob.glob('g/*.csv.gz'))]).drop_duplicates(['date','ticker'],keep='last'); P=P[P.ticker.str.fullmatch(r'[A-Z]{1,5}')&~P.ticker.str.startswith('ZWZ')&~P.ticker.str.startswith('ZX')].sort_values(['ticker','date']).reset_index(drop=True); g=P.groupby('ticker')
cal=sorted(P.date.unique()); ix={d:i for i,d in enumerate(cal)}; P['i']=P.date.map(ix); print('sesiones',len(cal),cal[0],cal[-1],'valores',P.ticker.nunique())
P['pc']=g.c.shift(1); P['r']=P.c/P.pc-1; lr=np.log(P.c/P.pc); P['sd']=lr.groupby(P.ticker).transform(lambda s:s.rolling(20,min_periods=20).std().shift(1)); P['v20']=g.v.transform(lambda s:s.rolling(20,min_periods=20).mean().shift(1)); P['dvd']=P.c*P.v; P['dv']=P.groupby('ticker').dvd.transform(lambda s:s.rolling(20,min_periods=20).mean().shift(1)); P['i0']=g.i.transform('min'); P['p135']=g.c.shift(135); P['dv135']=P.groupby('ticker').dv.shift(135)
P['liq']=(P.pc>=5)&(P.dv>=1e7); P['joven']=(P.i0>=25)|~((P.p135>=5)&(P.dv135>=1e7)); P['vr']=P.v/P.v20
P['j']=(P.o/P.pc); k=P.j.where(P.j>1,1/P.j); P['split']=((k>1.9)&((k-k.round()).abs()/k<.03)&(P.vr<3))|(k>8)  # posible split sin ajustar
P['cs']=P.split.groupby(P.ticker).cumsum()
P['o1']=g.o.shift(-1)
for h in(5,20,60): P[f'c{h}']=g.c.shift(-h); P[f'sp{h}']=g.cs.shift(-h)-P.cs; P[f'ii{h}']=g.i.shift(-h)-P.i; P[f'e{h}']=(P[f'c{h}']/P.o1-1).where((P[f'sp{h}']==0)&(P[f'ii{h}']<=h+3))
Q=P[P.liq&P.sd.notna()].copy(); Q['vb']=Q.groupby('date').sd.transform(lambda s:pd.qcut(s,10,labels=False,duplicates='drop')); Q['sb']=Q.groupby('date').dv.transform(lambda s:pd.qcut(s,3,labels=False,duplicates='drop'))
for h in(5,20,60): lo,hi=Q[f'e{h}'].quantile([.001,.999]); Q[f'e{h}']=Q[f'e{h}'].clip(lo,min(hi,3)); Q[f'x{h}']=Q[f'e{h}']-Q.groupby(['date','vb','sb'])[f'e{h}'].transform('mean')
so=(Q.r>=.07)&(Q.vr>=3)&(Q.c<Q.vw); sf=(np.log(Q.c/Q.pc)/Q.sd>=3)&(Q.vr>=3)&((Q.c-Q.l)/(Q.h-Q.l)<.7); fa=(Q.r>=Q.sd)&(Q.vr>=2)&(Q.c<Q.vw); Q['fa']=fa; Q['f10']=Q.groupby('ticker').fa.transform(lambda s:s.shift(1).rolling(10,min_periods=1).sum())
uni=set(pd.read_pickle('P2.pkl').ticker); T=Q.ticker.isin(uni); mid=cal[len(cal)//2]
def line(m,et):
    s=[]
    for h in(5,20,60):
        v=Q[m][f'x{h}'].dropna(); wk=pd.to_datetime(Q.date[v.index]).dt.strftime('%G%V'); by=v.groupby(wk).mean(); a=Q.date[v.index]<mid
        s.append(f"{h}d {v.mean()*100:+.1f} med {v.median()*100:+.1f} cae {(v<0).mean()*100:.0f}% (t {nw_t(by.values,4):+.1f}; {v[a].mean()*100:+.1f}/{v[~a].mean()*100:+.1f})" if len(v)>=20 else f'{h}d n<20')
    print(f'{et:34s} n {m.sum():5d} | '+' | '.join(s))
P['faA']=(P.r>=P.sd)&(P.vr>=2)&(P.c<P.vw); P['fA']=P.groupby('ticker').faA.transform(lambda s:s.shift(1).rolling(10,min_periods=1).sum()); Q['fA']=P.fA.reindex(Q.index)
P['dz']=np.log(P.c/P.pc)/P.sd; P['faL']=(P.dz>=1)&(P.vr>=2)&(P.c<P.vw); P['fL']=P.groupby('ticker').faL.transform(lambda s:s.shift(1).rolling(10,min_periods=1).sum()); Q['fL']=P.fL.reindex(Q.index); Q['faL']=P.faL.reindex(Q.index)
J=Q.joven; ipo=Q.i0>=25
line(fa&(Q.f10>=1)&J,'previo solo dias liquidos'); line(fa&(Q.fA>=1)&J,'previo cualquier dia'); line(Q.faL&(Q.fL>=1)&J,'log + previo cualquier dia')
m=Q.faL&(Q.fL>=1)&J
line(m&(Q.f10<1),'  previo en dia NO liquido'); line(m&(Q.f10>=1),'  previo en dia liquido')
line(m&ipo,'  salida a bolsa'); line(m&~ipo,'  recien liquido')
line(m&T,'  con opciones'); line(Q.faL&(Q.fL<1)&J,'primer fallo')
x=Q[m]; print('por trimestre 20d',(x.groupby(pd.PeriodIndex(x.date,freq='Q')).x20.mean()*100).round(1).to_dict())
f=x.drop_duplicates('ticker'); print('una por valor',round(f.x20.mean()*100,1),len(f)); print('sin retorno 20d (excluidos/censurados)',x.x20.isna().sum(),'de',len(x),'| por split',((x.sp20!=0)&x.sp20.notna()).sum(),'| hueco/baja',(x.ii20>23).sum(),'| desaparecidos',(x.c20.isna()&(x.i<len(cal)-22)).sum())
y=Q[so&J]; print('SOBREEXT joven sin retorno',y.x20.isna().sum(),'de',len(y),'split',((y.sp20!=0)&y.sp20.notna()).sum(),'desaparecidos',(y.c20.isna()&(y.i<len(cal)-22)).sum()); print('SOBREEXT joven por trimestre',(y.groupby(pd.PeriodIndex(y.date,freq='Q')).x20.mean()*100).round(1).to_dict()); f=y.drop_duplicates('ticker'); print('una por valor',round(f.x20.mean()*100,1),len(f),'px>=10',round(y[y.pc>=10].x20.mean()*100,1),(y.pc>=10).sum())
