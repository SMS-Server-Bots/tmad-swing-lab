# Prueba limpia: señal con la foto D; ENTRADA al cierre de D+1 con la IV de la foto D+1 y el cierre D+1 (errores de medida independientes). Liquida a vencimiento.
import sqlite3,glob,zlib,json,math,sys,bisect,pickle,os
import pandas as pd,numpy as np
from math import erf
sys.path.insert(0,'/home/claude/tmad-swing-lab'); from swing_lab.gex_strike_track import nw_t
N=lambda x:.5*(1+erf(x/2**.5))
def bs(S,K,T,s,call):
    a=(math.log(S/K)+.5*s*s*T)/(s*T**.5); b=a-s*T**.5; return S*N(a)-K*N(b) if call else K*N(-b)-S*N(-a)
P=pd.concat([pd.read_csv(x,usecols=['date','ticker','o','c','v']) for x in sorted(glob.glob('g/*2026-*.csv.gz'))]).drop_duplicates(['date','ticker'],keep='last'); C=P.pivot(index='date',columns='ticker',values='c').sort_index(); cal=list(C.index); pos={d:i for i,d in enumerate(cal)}
E=pd.read_csv('edgar.csv.gz',usecols=['ticker','form','filing_date','items']); E=E[(E.form=='8-K')&E['items'].fillna('').str.contains('2.02',regex=False)]; ed={}
for t,d in zip(E.ticker,E.filing_date): ed.setdefault(t,set()).add(d)
if not os.path.exists('ivs.pkl'):
    Q={}
    for f in sorted(glob.glob('flow/**/flow_*.sqlite',recursive=True)):
        con=sqlite3.connect(f'file:{f}?mode=ro',uri=True)
        for t,sd,side,sp,bl in con.execute("select ticker,session_date,side,spot,contracts_blob from option_heatmap_snapshots"):
            z=json.loads(zlib.decompress(bl)); Q[(t,sd,side)]=(sp,{(x,k):((iv/100 if iv>5 else iv),oi or 0,v or 0) for x,k,iv,oi,v in zip(z['dte'],z['strike'],z['impliedVolatility'],z['openInterest'],z['volume']) if iv and iv>.03 and x<=14})
        con.close()
    pickle.dump(Q,open('ivs.pkl','wb'))
Q=pickle.load(open('ivs.pkl','rb')); V=pd.read_pickle('volrel2.pkl').set_index(['t','S'])
R=[]
for (t,S),v in V.iterrows():
    if S not in pos or pos[S]+1>=len(cal): continue
    d1=cal[pos[S]+1]
    if (t,d1,'call') not in Q or (t,d1,'put') not in Q: continue
    sp,a=Q[(t,d1,'call')]; _,b=Q[(t,d1,'put')]; c=C.at[d1,t]
    if not np.isfinite(c): continue
    com=set(a)&set(b); dt=sorted({x for x,_ in com if 4<=x<=11})
    for x in dt[:1]:
        k=min((k for y,k in com if y==x),key=lambda k:abs(k/c-1))
        if abs(k/c-1)>.03: continue
        ex=(pd.Timestamp(d1)+pd.Timedelta(days=int(x))).strftime('%Y-%m-%d')
        if ex>cal[-1] or any(S<=e<=ex for e in ed.get(t,())): continue
        T=x/365; ic,ip=a[(x,k)][0],b[(x,k)][0]
        if max(ic,ip)>4: continue
        pr=bs(c,k,T,ic,True)+bs(c,k,T,ip,False); se=C[t].iloc[bisect.bisect_right(cal,ex)-1]
        if np.isfinite(se) and pr>0: R.append(dict(t=t,S=S,d1=d1,ex=ex,x=x,iv1=(ic+ip)/2,dcp=ic-ip,oi=a[(x,k)][1]+b[(x,k)][1],vol=a[(x,k)][2]+b[(x,k)][2],pr=pr/c,spok=abs((sp or c)/c-1),ret=abs(se-k)/pr-1,edge0=v.edge0,edge=v.edge,iv0=v.iv,iv30=v.iv30,r20=v.r20,dv=v.dv))
D=pd.DataFrame(R); D['zz']=(np.log(D.r20)-np.log(D.iv30)); D['comb']=D.groupby('S').edge0.rank(pct=True)+D.groupby('S').edge.rank(pct=True); D.to_pickle('volrel3.pkl')
print('operaciones',len(D),'sesiones',D.S.nunique(),D.d1.min(),D.ex.max(),'| spot foto vs cierre, dif mediana',round(D.spok.median()*100,2),'%')
print('error de medida: corr(IV D, IV D+1)',round(np.log(D.iv0).corr(np.log(D.iv1)),3),'| IV D+1/IV D en decil alto de edge0',round((D.iv1/D.iv0)[D.groupby('S').edge0.rank(pct=True)>.9].median(),3),'bajo',round((D.iv1/D.iv0)[D.groupby('S').edge0.rank(pct=True)<=.1].median(),3))
def go(D,c,et,k):
    D=D.dropna(subset=[c]).copy(); D['q']=D.groupby('S')[c].transform(lambda s:pd.qcut(s.rank(method='first'),k,labels=False)+1 if len(s)>=k*6 else np.nan); D=D.dropna(subset=['q']); D['r']=D.ret.clip(upper=6); m=D.groupby(['S','q']).r.mean().unstack(); ls=m[k]-m[1]; w=ls.groupby(pd.to_datetime(ls.index).strftime('%V')).mean()
    print(f"{c:5s} {et:18s} k{k:<2d} ses {len(ls)} | {' '.join(f'{v*100:+.0f}' for v in m.mean())} | alto−bajo {ls.mean()*100:+.1f}% (t {nw_t(ls.values,5):+.1f}) días>0 {(ls>0).mean()*100:.0f}% | sem {' '.join(f'{v*100:+.0f}' for v in w)}")
for c in('edge0','edge','zz','comb'):
    for k in(5,10): go(D,c,'todos',k)
    go(D[D.oi>=200],c,'OI≥200',5); go(D[(D.oi>=500)&(D.dv>=1e8)],c,'líquidos',5)
