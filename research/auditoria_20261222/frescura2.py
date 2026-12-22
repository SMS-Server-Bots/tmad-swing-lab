import pandas as pd,numpy as np,glob
S=pd.read_pickle('snap.pkl'); P=pd.read_pickle('P.pkl'); cal=sorted(P.date.unique()); nx=dict(zip(cal[:-1],cal[1:]))
f=pd.concat([pd.read_pickle(x) for x in sorted(glob.glob('pas2/*.pkl'))]); f['t']=pd.to_datetime(f.captured_at_utc,utc=True,format='mixed').dt.tz_convert('America/New_York'); f['mi']=f.t.dt.hour*60+f.t.dt.minute; f['x']=f.t.dt.strftime('%Y-%m-%d'); f=f.sort_values('t')
f1=f[(f.mi>=570)&(f.mi<=600)].drop_duplicates(['x','ticker']); f1.to_pickle('first2.pkl')
num=['momentum_score','otm_call_volume_z','otm_put_volume_z','iv_z_spread','iv_change','long_score','rsi14','pc_ratio','rvol','total_gex','gex_change']; txt=['option_signal','trend','unusual_flow_signal']
for c in num:
    for q in(S,f1): q[c]=pd.to_numeric(q[c],errors='coerce')
S['mes']=S.d.str[:7].where(S.d.str[:7]!='2026-10',np.where(S.d<'2026-10-16','2026-10a','2026-10b'))
A=S.assign(k=S.d.map(nx)).merge(f1[['x','ticker']+num+txt],left_on=['k','ticker'],right_on=['x','ticker'],suffixes=('','_N'))   # foto D vs 1a pasada D+1 (= definitivo D)
B=S.merge(f1[['x','ticker']+num+txt],left_on=['d','ticker'],right_on=['x','ticker'],suffixes=('','_M'))                       # foto D vs 1a pasada D (= definitivo D-1)
def eq(q,c,s):
    a,b=q[c],q[c+s]
    if c in txt: k=~(a.isna()&b.isna()); return (a.fillna('-').astype(str)==b.fillna('-').astype(str))[k]
    k=a.notna()&b.notna(); return pd.Series(np.isclose(a[k],b[k],rtol=5e-3,atol=.011),index=a[k].index)
R={}
for c in num+txt:
    x=eq(A,c,'_N'); y=eq(B,c,'_M'); 
    for m in sorted(S.mes.unique()): R[(c,m)]=f"{x[A.mes[x.index]==m].mean()*100:.0f}/{y[B.mes[y.index]==m].mean()*100:.0f}"
print('% de fotos iguales a: definitivo del MISMO día / definitivo del día ANTERIOR'); print(pd.Series(R).unstack().to_string())
for c in ['momentum_score','otm_call_volume_z','otm_put_volume_z','iv_z_spread','long_score','rsi14','rvol','total_gex']: print(c,'spearman foto-def mismo día',round(A[c].corr(A[c+'_N'],method='spearman'),2),'| anterior',round(B[c].corr(B[c+'_M'],method='spearman'),2))
