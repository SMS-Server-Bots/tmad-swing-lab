import pandas as pd,numpy as np,glob
a=pd.concat([pd.read_pickle(f) for f in sorted(glob.glob('pas/*.pkl'))]); a['t']=pd.to_datetime(a.captured_at_utc,utc=True,format='mixed').dt.tz_convert('America/New_York'); a['d']=a.t.dt.strftime('%Y-%m-%d'); a['mi']=a.t.dt.hour*60+a.t.dt.minute
D=pd.read_pickle('defi.pkl'); P=pd.read_pickle('P.pkl'); cal=sorted(P.date.unique()); pr=dict(zip(cal[1:],cal[:-1]))
def cat(u): return u.where(u.notna(),'-').replace({'NaN':'-','None':'-','nan':'-'}).astype(str)
f=a[(a.mi>=570)&(a.mi<=600)].sort_values('t').drop_duplicates(['d','ticker']); f['D']=f.d.map(pr); f['U1']=cat(f.unusual_flow_signal)
for lab,x,y in (('22jul-15oct','2026-07-22','2026-10-15'),('16oct-','2026-10-16','2026-12-31')):
    for k,key in (('def D-1','D'),('def D','d')):
        m=f[(f.d>=x)&(f.d<=y)].merge(D[['ticker','d','u']].rename(columns={'d':'q'}),left_on=['ticker',key],right_on=['ticker','q']); m['U']=cat(m.u); s=m.U!='-'
        print(lab,k,'n',len(m),'coincide',round((m.U==m.U1).mean()*100,1),'% | con etiqueta def',s.sum(),'coincide',round((m.U==m.U1)[s].mean()*100,1),'%')
f[['ticker','d','D','U1','category' if 'category' in f else 'mi']].to_pickle('first.pkl')
