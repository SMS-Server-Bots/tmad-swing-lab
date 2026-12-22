import pandas as pd,numpy as np,sqlite3,glob
c=sqlite3.connect('/home/claude/hc/eod.sqlite'); S=pd.read_sql("select * from snap",c); S['s']=S.session_type; S=S.sort_values(['trade_date','captured_at_madrid']).drop_duplicates(['trade_date','ticker'],keep='last').rename(columns={'trade_date':'d'})
print('columnas',len(S.columns)); 
t=pd.to_datetime(S.captured_at_utc,utc=True,format='mixed').dt.tz_convert('America/New_York') if 'captured_at_utc' in S else pd.to_datetime(S.captured_at_madrid,utc=True,format='mixed').dt.tz_convert('America/New_York')
S['hny']=t.dt.hour+t.dt.minute/60+24*(t.dt.strftime('%Y-%m-%d')>S.d); print('hora NY de la foto por mes'); print(S.groupby(S.d.str[:7]).hny.describe(percentiles=[.05,.5,.95]).round(1).to_string())
# historial definitivo
H=pd.concat([pd.read_pickle(f) for f in sorted(glob.glob('hist/*.pkl'))]); 
import json
L=pd.read_csv('cold/legacy-0c2098e752e3-ticker_detail_history_2026-06.csv.part0001-of-0001.gz',nrows=3); print(L.T.to_string())
H=H[H.live!=True]; H=H[pd.to_datetime(H.cap,utc=True,format='mixed').dt.tz_convert('America/New_York').dt.strftime('%Y-%m-%d')>H.d].sort_values('cap').drop_duplicates(['ticker','d'],keep='last')
for k in('gex','mo','c'): H[k]=pd.to_numeric(H[k],errors='coerce')
cal=sorted(pd.read_pickle('P.pkl').date.unique()); nx=dict(zip(cal[:-1],cal[1:])); pr=dict(zip(cal[1:],cal[:-1]))
for k in('momentum_score','total_gex','current_price'): S[k]=pd.to_numeric(S[k],errors='coerce')
for lab,a,b in (('22jul-15oct','2026-07-22','2026-10-15'),('16oct-18dic','2026-10-16','2026-12-18')):
    Y=S[(S.d>=a)&(S.d<=b)]
    for sh,mp in (('def misma sesión',lambda d:d),('def sesión ANTERIOR',pr.get)):
        m=Y.assign(k=Y.d.map(mp)).merge(H[['ticker','d','sig','gex','mo','c']].rename(columns={'d':'k'}),on=['k','ticker'])
        r=lambda x,y:round((np.isclose(x,y,rtol=1e-3,atol=.051))[x.notna()&y.notna()].mean()*100,1)
        print(lab,sh,'n',len(m),'| momentum',r(m.momentum_score,m.mo),'| GEX total',r(m.total_gex/1e6,m.gex/1e6),'spearman',round(m.total_gex.corr(m.gex,method='spearman'),2),'| precio',round(((m.current_price/m.c-1).abs()<.002).mean()*100,1),'| señal',round((m.option_signal==m.sig)[m.sig.notna()].mean()*100,1),'%')
S.to_pickle('snap.pkl')
