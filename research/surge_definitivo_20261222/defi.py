import pandas as pd,sqlite3,numpy as np
F=pd.read_pickle('def.pkl')[['ticker','d','cap','u','sig','gex','c','live']]
L=pd.read_csv('cold/legacy-0c2098e752e3-ticker_detail_history_2026-06.csv.part0001-of-0001.gz',usecols=['ticker','history_date','captured_at_utc','signal','total_gex','close_price','unusual_flow_signal','is_live','change_percent'])
L['d']=L.history_date.str[:10]; L=L[L.is_live!=1].rename(columns=dict(captured_at_utc='cap',signal='sig',total_gex='gex',close_price='c',unusual_flow_signal='u'))
A=pd.concat([F.assign(src='W'),L[['ticker','d','cap','u','sig','gex','c']].assign(src='L')])
# estable: capturada al menos 1 dia despues
A=A[pd.to_datetime(A.cap,utc=True,format='mixed').dt.tz_convert('America/New_York').dt.strftime('%Y-%m-%d')>A.d].sort_values('cap')
print('discrepan entre capturas:',A.groupby(['ticker','d']).u.nunique(dropna=False).gt(1).mean().round(4))
D=A.drop_duplicates(['ticker','d'],keep='last'); D.to_pickle('defi.pkl')
print(D.groupby(D.d.str[:7]).agg(n=('ticker','size'),t=('ticker','nunique'),dias=('d','nunique'),u=('u',lambda x:x.notna().mean())).to_string())
E=pd.read_sql("select trade_date d,ticker,otm_call_volume_z ec,otm_put_volume_z ep,unusual_flow_signal eu,captured_at_madrid m,session_type s from snap",sqlite3.connect('/home/claude/hc/eod.sqlite')).sort_values('s').drop_duplicates(['d','ticker'],keep='last')
E['eu']=E.eu.replace({'NaN':None,'None':None}); cal=sorted(E.d.unique()); nx=dict(zip(cal[:-1],cal[1:])); pr=dict(zip(cal[1:],cal[:-1]))
def cat(u): return u.fillna('-').replace({'Very High Call GEX':'CALL','High Call GEX':'CALL','Very High Put GEX':'PUT','High Put GEX':'PUT'}).where(lambda x:x.isin(['CALL','PUT','-']),'otro')
D=D.assign(U=cat(D.u)); E['EU']=cat(E.eu)
for lab,a,b in (('jul-15oct','2026-07-22','2026-10-14'),('16oct-','2026-10-16','2026-12-18')):
    for shift,mp in (('misma sesión',lambda d:d),('foto sesión siguiente',nx.get),('foto sesión anterior',pr.get)):
        m=D[(D.d>=a)&(D.d<=b)].assign(k=lambda x:x.d.map(mp)).merge(E[['d','ticker','EU']].rename(columns={'d':'k'}),on=['k','ticker'])
        s=m.U.isin(['CALL','PUT']); e=m.EU.isin(['CALL','PUT'])
        print(lab,shift,'n',len(m),'| surges def',s.sum(),'captados',f"{(m.U==m.EU)[s].mean()*100:.0f}%",'| surges foto',e.sum(),'eran def',f"{(m.U==m.EU)[e].mean()*100:.0f}%")
