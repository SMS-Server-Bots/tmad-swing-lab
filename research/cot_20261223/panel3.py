# Panel con etiqueta DEFINITIVA de la app desde el 10/11 (historial capturado 22/12 21:59Z; se descarta el 22/12: aún sin refrescar)

import pandas as pd,numpy as np
H=pd.read_csv('hd/historial_definitivo_20261222.csv.gz').rename(columns=dict(date='d',unusualFlowSignal='u',signal='sig',totalGex='gex',momentumScore='mom',ivZSpread='ivz',otmCallVolumeZ='cz',otmPutVolumeZ='pz')); H['d']=H.d.str[:10]
p=H.pivot(index='d',columns='ticker',values='mom'); same=((p-p.shift()).abs()<1e-9).sum(axis=1)/(p.notna()&p.shift().notna()).sum(axis=1); print('momentum idéntico a la víspera, últimas:',same.tail(4).round(2).to_dict(),'máx resto',round(same[:-1].max(),2),'| sesiones',p.index.min(),p.index.max())
H=H[H.d<'2026-12-22']; H['u']=H.u.where(H.u.notna(),'-').astype(str)
P=pd.read_pickle('P2.pkl'); m=P[['ticker','d','u','sig','mom','cz','pz','gex','trend']].merge(H[['ticker','d','u','sig','mom','cz','pz','gex','trend']],on=['ticker','d'],suffixes=('_a','_h')); l=lambda u:u.isin(['High Call GEX','Very High Call GEX','High Put GEX','Very High Put GEX'])
print('acierto de la aproximación (n',len(m),'): etiqueta',round((m.u_a==m.u_h).mean(),3),'| surge: de los aproximados son reales',round((m.u_a==m.u_h)[l(m.u_a)].mean(),2),'de los reales capturados',round((m.u_a==m.u_h)[l(m.u_h)].mean(),2),'| señal',round((m.sig_a==m.sig_h).mean(),3),'momentum',round(((m.mom_a-m.mom_h).abs()<.05).mean(),3),'tendencia',round((m.trend_a==m.trend_h).mean(),3),'signo GEX',round((np.sign(m.gex_a)==np.sign(m.gex_h)).mean(),3))
# sustituye en P2 y añade 21/12 (y las sesiones que falten): se recalculan todos los retornos con precios hasta el último día
src=open('run/panel2.py').read(); a=src.index("P=P[P.ticker.isin(set(X.ticker)"); b=src.index("X['w']=")
import glob
K=['ticker','d','sig','trend','mom','ivz','gex','u','cz','pz']; B=P[['ticker','d','sig','trend','mom','ivz','gex','u','cz','pz','ls','rsi','pc','etf']].rename(columns={})
X=B.merge(H[K],on=['ticker','d'],how='outer',suffixes=('','_h'),indicator=True); h=X._merge!='left_only'
for k in K[2:]: X[k]=X[f'{k}_h'].where(h,X[k])
et=P.drop_duplicates('ticker').set_index('ticker').etf; X['etf']=X.ticker.map(et).fillna(False).astype(bool); X['fuente']=np.where(h,'historial app',np.where(X.d<='2026-10-15','definitivo','aprox')); X=X[[c for c in X if not c.endswith('_h') and c!='_merge']]
P=pd.concat([pd.read_csv(x,usecols=['date','ticker','o','h','l','c','v']) for x in sorted(glob.glob('g/*.csv.gz'))]).drop_duplicates(['date','ticker'],keep='last')
exec(src[a:b]); X['w']=np.where(X.d<='2026-07-21','1abr-jul',np.where(X.d<='2026-10-14','2jul-oct','3oct-dic')); X=X.drop_duplicates(['d','ticker']); X.to_pickle('P3.pkl'); print(X.groupby(['w','fuente']).d.agg(['size','nunique','min','max'])); pd.DataFrame({'c':C['SPY'],'o':O['SPY']}).to_pickle('spy.pkl')
