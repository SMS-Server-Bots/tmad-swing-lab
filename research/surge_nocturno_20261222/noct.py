import pandas as pd,numpy as np,glob,sys
sys.path.insert(0,'/home/claude/tmad-swing-lab'); from swing_lab.gex_strike_track import nw_t
a=pd.concat([pd.read_pickle(f) for f in sorted(glob.glob('pas/*.pkl'))])
for c in ['otm_call_volume_z','otm_put_volume_z','current_price','change_percent']: a[c]=pd.to_numeric(a[c],errors='coerce')
a['t']=pd.to_datetime(a.captured_at_utc,utc=True,format='mixed').dt.tz_convert('America/New_York'); a['d']=a.t.dt.strftime('%Y-%m-%d'); a['mi']=a.t.dt.hour*60+a.t.dt.minute
a=a.sort_values('t'); f=a[(a.mi>=570)&(a.mi<=600)].drop_duplicates(['d','ticker']); s=a[(a.mi>=630)&(a.mi<=690)].drop_duplicates(['d','ticker'])
X=f.merge(s,on=['d','ticker'],suffixes=('','2')); print('sesiones',X.d.nunique(),'filas',len(X),'min 1a pasada',X.mi.quantile([.1,.5,.9]).tolist())
X=X.rename(columns=dict(otm_call_volume_z='cz',otm_put_volume_z='pz',otm_call_volume_z2='cz2',otm_put_volume_z2='pz2'))
P=pd.read_pickle('P.pkl'); D=P[P.ticker.isin(set(X.ticker)|{'SPY'})]; pv=lambda k:D.pivot_table(index='date',columns='ticker',values=k); C,O,V=pv('c'),pv('o'),pv('v'); cal=list(C.index); pos={d:i for i,d in enumerate(cal)}
lr=np.log(C).diff(); sg=lr.rolling(20).std().shift(1); beta=(lr.rolling(60,min_periods=40).cov(lr['SPY']).div(lr['SPY'].rolling(60,min_periods=40).var(),axis=0)).clip(0,4); dv=(C*V).rolling(20,min_periods=10).mean().shift(1)
R=[]
for r in X[['d','ticker']].itertuples():
    if r.d not in pos or r.ticker not in C.columns: R.append([np.nan]*8); continue
    i=pos[r.d]; j=C.columns.get_loc(r.ticker); o=O.iat[i,j]; pc=C.iat[i-1,j]; q=sg.iat[i,j]; b=beta.iat[i-1,j]; b=1 if not np.isfinite(b) else b; so=O['SPY'].iloc[i]
    if not(o>=5 and dv.iat[i,j]>=1e7 and q>0): R.append([np.nan]*8); continue
    e=[(C.iat[i+h,j]/o-1-b*(C['SPY'].iloc[i+h]/so-1)) if i+h<len(cal) else np.nan for h in (0,1,3,5)]
    R.append([o/pc-1,(np.log(pc/C.iat[i-2,j]))/q,q]+e+[1.])
X[['gap','zayer','q','e0','e1','e3','e5','ok']]=R; X=X[X.ok==1].copy(); X.to_pickle('noct.pkl'); print('válidas',len(X))
def line(g,et):
    s=[f'{et:<46} n {len(g):>5}']
    for h in (0,1,3,5):
        x=g[g[f'e{h}'].notna()]; by=x.groupby('d')[f'e{h}'].mean()
        s.append(f"{h}d {x[f'e{h}'].mean()*100:+5.2f} (t {nw_t(by.values,max(h,1)):+.1f})" if len(by)>8 else f'{h}d -')
    y=g[g.e5.notna()]; n=y.e5/(y.q*np.sqrt(5)); s.append(f'5d ±1σ sube {100*(n>=1).mean():.0f}% cae {100*(n<=-1).mean():.0f}%'); print(' | '.join(s))
line(X[(X.pz<2)&(X.cz<2)],'referencia')
for nm,a1,a2 in (('PUT','pz','pz2'),('CALL','cz','cz2')):
    F=X[a1]>=2
    line(X[F],f'{nm} SURGE en 1a pasada'); line(X[F&(X[a2]<1)],f'  NOCTURNO (se borra a las 10:35)'); line(X[F&(X[a2]<1)&(X[a1]>=3)],f'  NOCTURNO z>=3'); line(X[F&(X[a2]<1)&(X.zayer.abs()<.5)],f'  NOCTURNO, ayer quieto'); line(X[F&(X[a2]>=2)],f'  sigue a las 10:35')
    for lab,q in (('jul-sep',X.d<'2026-10-01'),('oct-dic',X.d>='2026-10-01')): line(X[F&(X[a2]<1)&q],f'  NOCTURNO {lab}')
idx=X[X.ticker.isin(['SPY','QQQ','DIA','IWM'])&((X.pz>=2)|(X.cz>=2))]; print(idx[['d','ticker','pz','pz2','cz','cz2','gap','e0','e1','e3']].round(3).to_string(index=False))
