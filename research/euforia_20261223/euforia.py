# ¿Euforia del Scanner -> SPY cae? Pruebas: desplazamiento circular con corrección por el máximo de 48 pruebas, control por el propio SPY, uso realista por umbral, otros índices
import pandas as pd,numpy as np,glob,sys
sys.path.insert(0,'/home/claude/tmad-swing-lab'); from swing_lab.gex_strike_track import nw_t
A=pd.read_pickle('P3.pkl'); A=A[A.liq]; S=A[~A.etf].copy(); S['cs']=S.u.isin(['High Call GEX','Very High Call GEX'])*1.; S['ps']=S.u.isin(['High Put GEX','Very High Put GEX'])*1.; S['net']=S.cs-S.ps; S['gp']=(S.gex>0)*1.; S['up']=(S.trend=='↑')*1.; S['cb']=(S.sig=='Call Buying')*1.-(S.sig=='Put Buying')*1.; S['zz']=S.cz-S.pz; v=['net','ps','cs','gp','up','mom','zz','cb']
D=S.groupby('d')[v].mean(); D=D[S.groupby('d').size()>=300]; ch=D-D.rolling(10,min_periods=5).mean().shift(1); B=pd.concat([D.add_prefix('n_'),ch.add_prefix('c_')],axis=1)
P=pd.concat([pd.read_csv(f,usecols=['date','ticker','o','c']) for f in sorted(glob.glob('g/*.csv.gz'))[-15:]]).drop_duplicates(['date','ticker'],keep='last'); IX=['SPY','QQQ','IWM','DIA','RSP']; P=P[P.ticker.isin(IX)]; O=P.pivot(index='date',columns='ticker',values='o').sort_index(); C=P.pivot(index='date',columns='ticker',values='c').sort_index(); ses=[d for d in C.index if D.index.min()<=d<=D.index.max()]; B=B.reindex(ses); print('sesiones',len(ses),'huecos',B.n_mom.isna().sum())
f={h:(C.shift(-h)/O.shift(-1)-1).reindex(ses) for h in(1,5,10)}
def T(x,y,h):
    z=pd.DataFrame({'x':x,'y':y}).dropna(); a=z.x.rank(); a=(a-a.mean())/a.std(); s=a*(z.y-z.y.mean()); return s.mean()*100,nw_t(s.values,h)
obs={(k,h):T(B[k],f[h].SPY,h) for k in B for h in(1,5,10)}; t0=pd.Series({k:v[1] for k,v in obs.items()}); print(t0.sort_values().head(8).round(2).to_dict())
mx=[]; ind={k:[] for k in[('n_cs',5),('n_cs',10),('c_mom',5),('c_mom',10)]}
for s in range(12,len(ses)-12):
    R=pd.DataFrame(np.roll(B.values,s,axis=0),index=B.index,columns=B.columns); tt={(k,h):T(R[k],f[h].SPY,h)[1] for k in B for h in(1,5,10)}; mx.append(max(abs(q) for q in tt.values())); [ind[k].append(tt[k]) for k in ind]
print('desplazamiento circular (n',len(mx),'): p corregida por 48 pruebas',{k:round(np.mean(np.array(mx)>=abs(t0[k])),3) for k in ind},'| p individual (una cola)',{k:round(np.mean(np.array(ind[k])<=t0[k]),3) for k in ind})
sp=C.SPY; past={q:sp.pct_change(q).reindex(ses) for q in(1,3,5,10,20)}
print('SPY pasado -> SPY futuro (sin Scanner):',{f'{q}->{h}':round(T(past[q],f[h].SPY,h)[1],1) for q in past for h in(5,10)})
print('corr con SPY pasado 5d:',{k:round(B[k].corr(past[5],method='spearman'),2) for k in('n_cs','c_cs','c_mom','n_mom')})
for k in('n_cs','c_cs','c_mom'):
    for h in(5,10):
        z=pd.concat([B[k].rename('x'),past[5].rename('p5'),past[10].rename('p10'),past[20].rename('p20'),past[1].rename('p1'),f[h].SPY.rename('y')],axis=1).dropna(); M=np.column_stack([np.ones(len(z))]+[z[c].rank()/len(z) for c in('p1','p5','p10','p20')]); rx=z.x.rank()/len(z); rx=rx-M@np.linalg.lstsq(M,rx,rcond=None)[0]; ry=z.y-M@np.linalg.lstsq(M,z.y,rcond=None)[0]; s=rx/rx.std()*ry; w=np.where(z.index<='2026-07-21',0,np.where(z.index<='2026-10-14',1,2)); print(f'{k} {h}d controlando SPY pasado: {s.mean()*100:+.2f}% por sigma (t {nw_t(s.values,h):+.1f}) por ventana',(s.groupby(w).mean()*100).round(2).tolist())
print('USO REALISTA: percentil de la variable sobre las 60 sesiones anteriores; señal >=80% / <=20%, entrada apertura siguiente')
for k in('n_cs','c_cs','c_mom','n_net'):
    q=B[k].rolling(60,min_periods=25).apply(lambda s:(s[:-1]<s[-1]).mean(),raw=True)
    for et,m in(('alta',q>=.8),('media',(q>.2)&(q<.8)),('baja',q<=.2)):
        o=f'{k:6s}{et:6s} días {int(m.sum()):3d}'
        for h in(5,10):
            for t in('SPY','QQQ','IWM'): y=f[h][t][m].dropna(); o+=f' | {t}{h}d {y.mean()*100:+.2f} baja {(y<0).mean()*100:.0f}%'
        print(o)
B.assign(**{f'f{h}':f[h].SPY for h in f}).to_pickle('euforia.pkl')
