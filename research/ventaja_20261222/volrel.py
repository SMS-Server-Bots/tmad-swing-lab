# Volatilidad relativa: straddle ATM semanal COMPRADO en Q5 de RV20/IV y VENDIDO en Q1, misma prima, mismo día. Reglas fijadas antes de mirar:
# foto de la sesión D (conocida 06:10 NY de D+1) -> entrada en la APERTURA de D+1, strike más cercano a la apertura, IV de la foto; vencimiento 5-11 días tras D; liquida a vencimiento.
import sqlite3,glob,zlib,json,math,sys,bisect
import pandas as pd,numpy as np
from math import erf
sys.path.insert(0,'/home/claude/tmad-swing-lab'); from swing_lab.gex_strike_track import nw_t
P=pd.concat([pd.read_csv(x,usecols=['date','ticker','o','c','v']) for x in sorted(glob.glob('g/*2026-*.csv.gz'))]).drop_duplicates(['date','ticker'],keep='last')
C=P.pivot(index='date',columns='ticker',values='c').sort_index(); O=P.pivot(index='date',columns='ticker',values='o').sort_index(); V=P.pivot(index='date',columns='ticker',values='v').sort_index(); cal=list(C.index); pos={d:i for i,d in enumerate(cal)}; last=cal[-1]
rv=np.log(C).diff().rolling(20).std()*252**.5; dv=(C*V).rolling(20).mean()
E=pd.read_csv('edgar.csv.gz',usecols=['ticker','form','filing_date','items']); E=E[(E.form=='8-K')&E['items'].fillna('').str.contains('2.02',regex=False)]; ed={}
for t,d in zip(E.ticker,E.filing_date): ed.setdefault(t,set()).update({d,(pd.Timestamp(d)+pd.Timedelta(days=364)).strftime('%Y-%m-%d')})
N=lambda x:.5*(1+erf(x/2**.5))
def bs(S,K,T,s,call):
    a=(math.log(S/K)+.5*s*s*T)/(s*T**.5); b=a-s*T**.5; return S*N(a)-K*N(b) if call else K*N(-b)-S*N(-a)
R=[]; seen=set()
for f in sorted(glob.glob('flow/**/flow_*.sqlite',recursive=True)):
    con=sqlite3.connect(f'file:{f}?mode=ro',uri=True); S={}
    for t,sd,side,bl in con.execute("select ticker,side,session_date,contracts_blob from option_heatmap_snapshots").fetchall() and con.execute("select ticker,session_date,side,contracts_blob from option_heatmap_snapshots"): S[(t,sd,side)]=bl
    con.close()
    for (t,sd,side),bl in S.items():
        if side!='call' or (t,sd,'put') not in S or (t,sd) in seen or t not in C or sd not in pos or pos[sd]+1>=len(cal): continue
        seen.add((t,sd)); i=pos[sd]; d1=cal[i+1]; s0,c0,r20,liq=O.at[d1,t],C.at[sd,t],rv.at[sd,t],dv.at[sd,t]
        if not(np.isfinite(s0) and np.isfinite(r20) and c0>=5 and abs(s0/c0-1)<.4): continue
        a=json.loads(zlib.decompress(bl)); b=json.loads(zlib.decompress(S[(t,sd,'put')])); q=[]
        for z in(a,b): q.append({(x,k):(iv/100 if iv and iv>5 else iv,oi or 0) for x,k,iv,oi in zip(z['dte'],z['strike'],z['impliedVolatility'],z['openInterest']) if iv and iv>.03})
        com=set(q[0])&set(q[1]); dt=sorted({x for x,_ in com if 5<=x<=11})
        iv30=[np.mean([q[j][(x,k)][0] for j in(0,1)]) for x,k in com if 20<=x<=45 and abs(k/c0-1)<.04]
        if not dt or not iv30: continue
        x=dt[0]; k=min((k for y,k in com if y==x),key=lambda k:abs(k/s0-1)); 
        if abs(k/s0-1)>.03: continue
        ex=(pd.Timestamp(sd)+pd.Timedelta(days=int(x))).strftime('%Y-%m-%d')
        if ex>last or any(sd<=e<=ex for e in ed.get(t,())): continue
        T=(pd.Timestamp(ex)-pd.Timestamp(d1)).days+.7; T/=365; ic,ip=q[0][(x,k)][0],q[1][(x,k)][0]
        if max(ic,ip)>4: continue
        pr=bs(s0,k,T,ic,True)+bs(s0,k,T,ip,False); j=bisect.bisect_right(cal,ex)-1; se=C[t].iloc[j]
        if not np.isfinite(se) or pr<=0: continue
        R.append(dict(t=t,S=sd,ex=ex,iv30=np.median(iv30),iv=(ic+ip)/2,r20=r20,pr=pr/s0,oi=q[0][(x,k)][1]+q[1][(x,k)][1],dv=liq,ret=abs(se-k)/pr-1,mv=se/s0-1))
D=pd.DataFrame(R); D=D[D.iv30.between(.08,3)]; D['ratio']=D.r20/D.iv30; D.to_pickle('volrel.pkl'); print('straddles',len(D),'sesiones',D.S.nunique(),D.S.min(),D.S.max(),'valores',D.t.nunique())
def go(D,et,mi=20):
    D=D.copy(); D['q']=D.groupby('S').ratio.transform(lambda s:pd.qcut(s.rank(method='first'),5,labels=False)+1 if len(s)>=mi*5 else np.nan); D=D.dropna(subset=['q']); D['r']=D.ret.clip(upper=6)
    m=D.groupby(['S','q']).r.mean().unstack(); ls=m[5]-m[1]; w=ls.groupby(pd.to_datetime(ls.index).strftime('%V')).mean()
    print(f"{et:34s} ses {len(ls)} | por quintil {' '.join(f'{v*100:+.0f}%' for v in m.mean())} | Q5−Q1 {ls.mean()*100:+.1f}% (t {nw_t(ls.values,5):+.1f}) días>0 {(ls>0).mean()*100:.0f}% | semanas {' '.join(f'{v*100:+.0f}' for v in w)}"); return m
m=go(D,'todos'); go(D[D.oi>=200],'OI≥200'); go(D[(D.oi>=500)&(D.dv>=1e8)],'OI≥500 y ≥100 M$/día',8); go(D[D.iv30>=.4],'IV≥40%'); go(D[D.iv30<.4],'IV<40%')
print(m.round(2).to_string())
