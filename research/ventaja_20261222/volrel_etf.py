import pandas as pd,numpy as np
D=pd.read_pickle('volrel3.pkl'); X=pd.read_pickle('P2.pkl'); E=D[D.t.isin(set(X[X.etf].ticker))&(D.oi>=200)].copy(); E['r']=E.ret.clip(upper=6); fr=E.groupby('ex').size(); fr=set(fr[fr>=60].index); rng=np.random.default_rng(0)
def f(F,c='zz',n=5):
    k=F.groupby('S')[c].rank(method='first'); N=F.groupby('S')[c].transform('size'); return F[k>N-n],F[k<=n]
vix={'UVXY','UVIX','VXX','SVIX','SVXY'}
for et,F in(('todos',E),('sin VIX',E[~E.t.isin(vix)]),('sin VIX ni EWZ',E[~E.t.isin(vix|{'EWZ'})]),('uno por valor y vencimiento',E.sort_values('S').drop_duplicates(['t','ex']))):
    F=F[F.ex.isin(fr)]; h,l=f(F); s=(h.groupby('S').r.mean()-l.groupby('S').r.mean()); v=h.groupby('ex').r.mean()-l.groupby('ex').r.mean(); p=[]
    for _ in range(500): Z=F.assign(pp=rng.random(len(F))); a,b=f(Z,'pp'); p.append((a.groupby('S').r.mean()-b.groupby('S').r.mean()).mean())
    print(et,'n',len(F),'suma',round(s.mean(),2),'p perm',np.mean(np.array(p)>=s.mean()).round(3),'por vencimiento',v.round(2).to_dict(),'t',round(v.mean()/v.std()*len(v)**.5,1),'mediana compra/venta',round(h.r.median(),2),round(l.r.median(),2))
