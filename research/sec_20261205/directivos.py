"""Compras de directivos (formulario 4, datos estructurados de la SEC) como señal ALCISTA — definidas antes de mirar (05/12/2026).
Compra = código P (compra en mercado), adquisición, precio > 0, formulario 4 original. Directivo = Director u Officer.
Señal en la fecha de PRESENTACIÓN (pública); entrada en la apertura de la sesión siguiente. Exceso frente a pares.
I1 compra ≥ 10.000 $ · I2 racha: ≥ 2 directivos distintos comprando en 30 días (señal el día del 2.º)
I3 compra ≥ 100.000 $ · I4 compra del CEO o CFO · contraste: ventas (código S) de ≥ 3 directivos en 30 días."""
import sys, glob, os
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *
B = "/home/claude/sec_data/insider"
S, Rw, N = [], [], []
for q in sorted(glob.glob(f"{B}/20*")):
    S.append(pd.read_csv(f"{q}/SUBMISSION.tsv", sep="\t", dtype=str, usecols=["ACCESSION_NUMBER", "FILING_DATE", "DOCUMENT_TYPE", "ISSUERTRADINGSYMBOL"]))
    Rw.append(pd.read_csv(f"{q}/REPORTINGOWNER.tsv", sep="\t", dtype=str, usecols=["ACCESSION_NUMBER", "RPTOWNERCIK", "RPTOWNER_RELATIONSHIP", "RPTOWNER_TITLE"]))
    N.append(pd.read_csv(f"{q}/NONDERIV_TRANS.tsv", sep="\t", dtype=str, usecols=["ACCESSION_NUMBER", "TRANS_CODE", "TRANS_SHARES", "TRANS_PRICEPERSHARE", "TRANS_ACQUIRED_DISP_CD"]))
S, Rw, N = pd.concat(S), pd.concat(Rw), pd.concat(N)
S = S[S.DOCUMENT_TYPE == "4"].copy(); S["fd"] = pd.to_datetime(S.FILING_DATE, format="%d-%b-%Y")
S["ticker"] = S.ISSUERTRADINGSYMBOL.str.upper().str.strip()
own = Rw.groupby("ACCESSION_NUMBER").agg(owner=("RPTOWNERCIK", "first"), rel=("RPTOWNER_RELATIONSHIP", lambda x: ",".join(x.fillna(""))),
                                         title=("RPTOWNER_TITLE", lambda x: ",".join(x.fillna(""))))
for c in ("TRANS_SHARES", "TRANS_PRICEPERSHARE"): N[c] = pd.to_numeric(N[c], errors="coerce")
N["val"] = N.TRANS_SHARES * N.TRANS_PRICEPERSHARE
def side(code, ad):
    x = N[(N.TRANS_CODE == code) & (N.TRANS_ACQUIRED_DISP_CD == ad) & (N.TRANS_PRICEPERSHARE > 0)]
    x = x.groupby("ACCESSION_NUMBER").val.sum().rename("val").reset_index()
    x = x.merge(S[["ACCESSION_NUMBER", "fd", "ticker"]], on="ACCESSION_NUMBER").merge(own, left_on="ACCESSION_NUMBER", right_index=True)
    x["ins"] = x.rel.str.contains("Director|Officer", regex=True)
    x["ceo"] = x.title.str.contains(r"CEO|Chief Executive|CFO|Chief Financial", case=False, regex=True)
    return x[x.ins & x.ticker.isin(C.columns)]
P, Sl = side("P", "A"), side("S", "D")
print("compras de directivos:", len(P), "valores:", P.ticker.nunique(), P.fd.min().date(), "→", P.fd.max().date())
cal = pd.to_datetime(pd.Series(C.index)); 
def to_cond(df):
    cond = pd.DataFrame(False, index=C.index, columns=C.columns)
    pos = np.searchsorted(cal.values, df.fd.values.astype("datetime64[ns]"))
    for p_, t in zip(pos, df.ticker):
        if p_ < len(C.index): cond.iat[p_, C.columns.get_loc(t)] = True
    return cond
def cluster(df, k):
    out = []
    for t, g in df.sort_values("fd").groupby("ticker"):
        for i, r in enumerate(g.itertuples()):
            w = g[(g.fd > r.fd - pd.Timedelta(days=30)) & (g.fd <= r.fd)]
            if w.owner.nunique() >= k and (i == 0 or g.iloc[:i][(g.iloc[:i].fd > r.fd - pd.Timedelta(days=30))].owner.nunique() < k):
                out.append(r._asdict())
    return pd.DataFrame(out)
X = pd.read_pickle("/home/claude/izz/edad.pkl"); J, VET = X["JOVEN"], X["VET"]
sets = {"I1 compra ≥ 10.000 $": P[P.val >= 1e4], "I2 racha ≥ 2 directivos en 30 días": cluster(P[P.val >= 1e4], 2),
        "I3 compra ≥ 100.000 $": P[P.val >= 1e5], "I4 compra del CEO/CFO (≥ 10.000 $)": P[(P.val >= 1e4) & P.ceo],
        "contraste: ventas de ≥ 3 directivos en 30 días": cluster(Sl[Sl.val >= 1e4], 3)}
for lab, df in sets.items():
    c = to_cond(df) & liq
    study(lab, c)
    study("   · pequeños (10–30 M$/día)", c & (dv < 30e6))
    study("   · grandes (> 150 M$/día)", c & (dv >= 150e6))
    study("   · jóvenes", c & J)
    study("   · veteranos", c & VET)
