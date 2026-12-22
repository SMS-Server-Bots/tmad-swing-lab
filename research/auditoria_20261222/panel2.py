import pandas as pd,numpy as np,glob,sqlite3,zipfile,json,zlib,gzip
def dec(b):
    for f in (zlib.decompress,gzip.decompress):
        try: return json.loads(f(b))
        except Exception: pass
Z=zipfile.ZipFile('w/2026-W30.zip'); n=[x for x in Z.namelist() if '/raw_' in x][0]; open('/tmp/r30.db','wb').write(Z.read(n)); c=sqlite3.connect('/tmp/r30.db'); o=[]
for t,cap,b in c.execute("select ticker,captured_at_utc,payload_blob from raw_api_payloads where endpoint_type='detail'"):
    for h in ((dec(b) or {}).get('data') or {}).get('history') or []:
        if not h.get('isLive'): o.append((t,cap,str(h['date'])[:10],h.get('signal'),h.get('trend'),h.get('momentumScore'),h.get('ivZSpread'),h.get('totalGex'),h.get('unusualFlowSignal')))
W=pd.DataFrame(o,columns=['ticker','cap','d','sig','trend','mom','ivz','gex','u'])
L=pd.read_csv('cold/legacy-0c2098e752e3-ticker_detail_history_2026-06.csv.part0001-of-0001.gz',usecols=['ticker','captured_at_utc','history_date','signal','trend','momentum_score','iv_z_spread','total_gex','unusual_flow_signal','is_live']); L=L[L.is_live!=1]; L=L.assign(d=L.history_date.str[:10]).rename(columns=dict(captured_at_utc='cap',signal='sig',momentum_score='mom',iv_z_spread='ivz',total_gex='gex',unusual_flow_signal='u'))
A=pd.concat([L[W.columns],W]); A=A[pd.to_datetime(A.cap,utc=True,format='mixed').dt.tz_convert('America/New_York').dt.strftime('%Y-%m-%d')>A.d].sort_values('cap').drop_duplicates(['ticker','d'],keep='last'); A=A[A.d<='2026-07-21']
f=pd.read_pickle('first2.pkl'); P=pd.concat([pd.read_csv(x,usecols=['date','ticker','o','h','l','c','v']) for x in sorted(glob.glob('g/*.csv.gz'))]).drop_duplicates(['date','ticker'],keep='last'); cal=sorted(P.date.unique()); pr=dict(zip(cal[1:],cal[:-1])); f['d']=f.x.map(pr)
S=pd.read_pickle('snap.pkl')
B=f.rename(columns=dict(option_signal='sig',momentum_score='mom',iv_z_spread='ivz',unusual_flow_signal='u',otm_call_volume_z='cz',otm_put_volume_z='pz',long_score='ls',rsi14='rsi',pc_ratio='pc'))[['ticker','d','sig','trend','mom','ivz','u','cz','pz','ls','rsi','pc']]
B=B.merge(S[['d','ticker','total_gex']].rename(columns={'total_gex':'gex'}),on=['d','ticker'],how='left'); B=B[(B.d>='2026-07-22')]
old=S[['d','ticker','option_signal','trend','momentum_score','iv_z_spread','unusual_flow_signal','otm_call_volume_z','otm_put_volume_z','long_score','rsi14','pc_ratio']].copy(); old.columns=['d','ticker','o_sig','o_trend','o_mom','o_ivz','o_u','o_cz','o_pz','o_ls','o_rsi','o_pc']
X=pd.concat([A.drop(columns='cap'),B]).merge(old,on=['d','ticker'],how='left')
for k in('mom','ivz','gex','cz','pz','ls','rsi','pc','o_mom','o_ivz','o_cz','o_pz','o_ls','o_rsi','o_pc'): X[k]=pd.to_numeric(X[k],errors='coerce')
for k in('u','o_u'): X[k]=X[k].where(X[k].notna(),'-').astype(str).replace({'nan':'-','None':'-','NaN':'-'})
cat=S.dropna(subset=['category']).drop_duplicates('ticker',keep='last').set_index('ticker').category; X['etf']=X.ticker.map(cat).eq('ETFs')
P=P[P.ticker.isin(set(X.ticker)|{'SPY'})]; pv=lambda k:P.pivot(index='date',columns='ticker',values=k).sort_index(); C,O,V,H,Lw=pv('c'),pv('o'),pv('v'),pv('h'),pv('l')
lr=np.log(C).diff(); lr=lr.mask(lr.abs()>.6); sg=lr.rolling(20,min_periods=15).std(); z0=lr/sg.shift(1); beta=(lr.rolling(60,min_periods=40).cov(lr['SPY']).div(lr['SPY'].rolling(60,min_periods=40).var(),axis=0)).clip(0,4).fillna(1); dv=(C*V).rolling(20,min_periods=10).mean(); eo=O.shift(-1); out={}
for h in (1,2,3,5,10,20): out[f'e{h}']=(C.shift(-h)/eo-1).sub(beta.mul(C['SPY'].shift(-h)/eo['SPY']-1,axis=0)); out[f'r{h}']=C.shift(-h)/eo-1
for h in(5,20): out[f'e{h}']=out[f'e{h}'].mask(out[f'e{h}'].abs()>1.5)
out['p5']=C/C.shift(5)-1; out['p20']=C/C.shift(20)-1; out['vr']=V/V.rolling(20,min_periods=10).mean().shift(1); out['clv']=((C-Lw)/(H-Lw)).clip(0,1); out['atr']=((H-Lw)/C).rolling(10,min_periods=8).mean()
T=pd.concat([x.stack().rename(k) for k,x in {**out,'z0':z0,'q':sg,'px':C,'dv':dv}.items()],axis=1).reset_index(); T.columns=['d','ticker']+list(T.columns[2:])
X=X.merge(T,on=['d','ticker']); X['liq']=(X.px>=5)&(X.dv>=1e7)&X.z0.notna()
X['w']=np.where(X.d<='2026-07-21','1abr-jul',np.where(X.d<='2026-10-14','2jul-oct','3oct-dic')); X=X.drop_duplicates(['d','ticker']); X.to_pickle('P2.pkl'); print(X.groupby('w').agg(n=('d','size'),dias=('d','nunique'),liq=('liq','sum'),sig=('sig',lambda x:x.notna().mean()),mom=('mom',lambda x:x.notna().mean()),cz=('cz',lambda x:x.notna().mean())).round(2))
spy=pd.DataFrame({'c':C['SPY'],'o':O['SPY']}); spy.to_pickle('spy.pkl')
