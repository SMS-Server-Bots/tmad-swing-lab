# COT × ETF. Regla congelada el 22/12 antes de tener los datos: especuladores en extremo (percentil <=10 o >=90 de 3 años) [+ surge en sentido contrario] -> el precio va CONTRA los especuladores a 20 sesiones.
# Informe del martes, publicado el viernes 15:30 NY -> entrada en la primera apertura con fecha >= martes+6 días.
import pandas as pd,numpy as np,glob,zipfile,bisect,sys
sys.path.insert(0,'/home/claude/tmad-swing-lab'); from swing_lab.gex_strike_track import nw_t
MK={'067651':'USO','023651':'UNG','088691':'GLD','084691':'SLV','085692':'CPER','076651':'PPLT','075651':'PALL','002602':'CORN','005602':'SOYB','001602':'WEAT','080732':'CANE','111659':'UGA','06765T':'BNO',
'099741':'FXE','097741':'FXY','096742':'FXB','232741':'FXA','090741':'FXC','092741':'FXF','098662':'UUP','133741':'IBIT','146021':'ETHA','13874A':'SPY','209742':'QQQ','239742':'IWM','124603':'DIA','020601':'TLT','043602':'IEF','042601':'SHY','1170E1':'VXX','244042':'EEM','244041':'EFA'}
L=[]
for f in sorted(glob.glob('cot/*.zip')):
    z=zipfile.ZipFile(f); x=pd.read_csv(z.open(z.namelist()[0]),low_memory=False); x.columns=x.columns.str.strip(); x['k']=x.CFTC_Contract_Market_Code.astype(str).str.strip(); x=x[x.k.isin(MK)]
    a,b=('M_Money_Positions_Long_All','M_Money_Positions_Short_All') if 'disagg' in f else ('Lev_Money_Positions_Long_All','Lev_Money_Positions_Short_All')
    dc=[c for c in x if c.startswith('Report_Date_as')][0]; n=lambda c:pd.to_numeric(x[c],errors='coerce'); L.append(pd.DataFrame({'k':x.k,'rep':pd.to_datetime(x[dc]).dt.strftime('%Y-%m-%d'),'net':(n(a)-n(b))/n('Open_Interest_All')}))
Q=pd.concat(L).dropna().drop_duplicates(['k','rep']).sort_values(['k','rep']); Q['t']=Q.k.map(MK); g=Q.groupby('k').net; Q['pc']=g.transform(lambda s:s.rolling(156,min_periods=104).rank(pct=True)); Q['dpc']=g.diff(4)
P=pd.concat([pd.read_csv(f,usecols=['date','ticker','o','c']) for f in sorted(glob.glob('g/*.csv.gz'))]).drop_duplicates(['date','ticker'],keep='last'); P=P[P.ticker.isin(MK.values())]; O=P.pivot(index='date',columns='ticker',values='o').sort_index(); C=P.pivot(index='date',columns='ticker',values='c').sort_index(); cal=list(C.index)
lr=np.log(C).diff(); sp=np.exp(lr.abs().max()); print('salto diario máximo',sp[sp>1.25].round(2).to_dict()); vol=lr.rolling(20,min_periods=15).std()
R=[]
for r in Q[Q.rep>=cal[0]].itertuples():
    e=(pd.Timestamp(r.rep)+pd.Timedelta(days=6)).strftime('%Y-%m-%d'); i=bisect.bisect_left(cal,e)
    if i>=len(cal): continue
    d=dict(k=r.k,t=r.t,rep=r.rep,e=cal[i],i=i,net=r.net,pc=r.pc,dpc=r.dpc,sig=vol[r.t].iloc[i-1] if i else np.nan)
    for h in(5,20,60):
        j=i+h-1; w=lr[r.t].iloc[i:j+1]; d[f'r{h}']=C[r.t].iloc[j]/O[r.t].iloc[i]-1 if j<len(cal) and w.abs().max()<.5 else np.nan
    R.append(d)
D=pd.DataFrame(R).dropna(subset=['pc','sig']); 
for h in(5,20,60): D[f'z{h}']=D[f'r{h}']/(D.sig*h**.5); D[f'x{h}']=D[f'z{h}']-D.groupby('t')[f'z{h}'].transform('mean')
D['ext']=np.where(D.pc>=.9,1,np.where(D.pc<=.1,-1,0)); D.to_pickle('cot.pkl'); print('mercados',D.t.nunique(),'semanas',D.rep.nunique(),D.rep.min(),D.rep.max(),'extremos',(D.ext!=0).sum())
half=sorted(D.rep.unique())[D.rep.nunique()//2]
def show(m,et,s):
    o=f'{et:44s} n {int(m.sum()):4d} mercados {D[m].t.nunique()}'
    for h in(5,20,60):
        y=D[m]; v=(y[f'r{h}']*s[m]).dropna(); z=(y[f'x{h}']*s[m]).dropna(); 
        if len(v)<8: o+=f' | {h}d n<8'; continue
        by=z.groupby(y.rep[z.index]).mean(); a=y.rep[v.index]<half
        # episodios: una por mercado hasta que sale del extremo
        o+=f" | {h}d {v.mean()*100:+.2f}% acierta {(v>0).mean()*100:.0f}% σ {z.mean():+.2f} (t {nw_t(by.values,max(1,h//5)):+.1f}) [{v[a].mean()*100:+.1f}/{v[~a].mean()*100:+.1f}]"
    print(o)
S=-D.ext
show(D.ext!=0,'CONTRA el extremo (regla)',S); show(D.ext==1,'  multitud larga → bajista',S); show(D.ext==-1,'  multitud corta → alcista (caso USO)',S)
fin=D.t.isin(['SPY','QQQ','IWM','DIA','TLT','IEF','SHY','VXX','EEM','EFA']); fx=D.t.str.startswith('FX')|D.t.eq('UUP'); show((D.ext!=0)&~fin&~fx,'  materias primas y cripto',S); show((D.ext!=0)&fx,'  divisas',S); show((D.ext!=0)&fin,'  índices, bonos y VIX',S)
ep=D.sort_values(['k','rep']); ep['new']=(ep.ext!=0)&(ep.ext!=ep.groupby('k').ext.shift(1)); D['new']=ep.new; show(D.new,'  solo al ENTRAR en extremo (episodios)',S)
for h in(5,20): print('corr de rango neto(percentil)→retorno',h,'d:',round(D.groupby('rep').apply(lambda z:z.pc.corr(z[f'z{h}'],method='spearman'),include_groups=False).mean(),3),end=' ')
print()
X=pd.read_pickle('P3.pkl'); X=X[X.ticker.isin(MK.values())]; X['cs']=X.u.isin(['High Call GEX','Very High Call GEX']); X['ps']=X.u.isin(['High Put GEX','Very High Put GEX']); print('ETF con datos del Scanner',sorted(X.ticker.unique()))
# surge en los días en que ese informe está vigente
ev=[]
for t,G in D.groupby('t'):
    G=G.sort_values('i'); ii=G.i.values
    for r in X[X.ticker==t].itertuples():
        p=cal.index(r.d)+1; q=bisect.bisect_right(ii,p)-1
        if p>=len(cal) or q<0 or p-ii[q]>6: continue
        s=1 if r.cs else -1 if r.ps else 0; ev.append(dict(t=t,d=r.d,s=s,ext=G.ext.iloc[q],pc=G.pc.iloc[q],**{f'r{h}':(C[t].iloc[p+h-1]/O[t].iloc[p]-1) if p+h-1<len(cal) else np.nan for h in(5,20)}))
V=pd.DataFrame(ev); V.to_pickle('cot_ev.pkl')
for et,m,s in(('extremo + surge CONTRARIO (regla)',(V.ext!=0)&(V.s==-V.ext),V.s),('  multitud corta + CALL SURGE (caso USO)',(V.ext==-1)&(V.s==1),V.s),('  multitud larga + PUT SURGE',(V.ext==1)&(V.s==-1),V.s),('extremo + surge a favor de la multitud',(V.ext!=0)&(V.s==V.ext),-V.s),('extremo sin surge (contra)',(V.ext!=0)&(V.s==0),-V.ext),('surge sin extremo (a favor del surge)',(V.ext==0)&(V.s!=0),V.s)):
    y=V[m]; print(f'{et:42s} n {len(y)} ETF {y.t.nunique()} | '+' | '.join(f"{h}d {(y[f'r{h}']*s[m]).mean()*100:+.2f}% acierta {((y[f'r{h}']*s[m]).dropna()>0).mean()*100:.0f}%" for h in(5,20)))
print(V[(V.ext!=0)&(V.s==-V.ext)].round(3).sort_values('d').to_string())
print(D[D.t=='USO'].sort_values('rep')[['rep','e','net','pc','r5','r20']].tail(8).round(3).to_string())
