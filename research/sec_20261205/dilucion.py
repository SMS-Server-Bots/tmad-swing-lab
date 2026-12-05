"""¿Las caídas de los valores jóvenes tras subidas que se desinflan van con ampliaciones de capital? (EDGAR, 05/12/2026)
Emisión efectiva: 424B1/424B4/424B5/424B7 (colocaciones, ATM, reventas). Registro: S-1, F-1, S-3, F-3 (y /A).
8-K 3.02: venta de acciones no registradas (PIPE, convertibles). ANTES = 90 días naturales previos (se sabe el día del evento).
DESPUÉS = 30 días naturales siguientes (explica el mecanismo, no es operable)."""
import sys
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *
import json
f = pd.read_csv("/home/claude/sec_data/edgar_filings.csv.gz", dtype=str)
done = set(json.load(open("/home/claude/sec_data/edgar_status.json"))["done"])
f["d"] = pd.to_datetime(f.filing_date)
EFF = {"424B1", "424B4", "424B5", "424B7"}; REG = {"S-1", "S-1/A", "F-1", "F-1/A", "S-3", "S-3/A", "F-3", "F-3/A"}
f["eff"] = f.form.isin(EFF); f["reg"] = f.form.isin(REG)
f["pipe"] = f.form.isin(["8-K", "8-K/A"]) & f["items"].fillna("").str.contains("3.02")
f["any"] = f["eff"] | f["reg"] | f["pipe"]
G = {t: g[g["any"]] for t, g in f.groupby("ticker")}
VW = m.pivot(index="date", columns="ticker", values="vw").sort_index().reindex(index=C.index, columns=C.columns)
X = pd.read_pickle("/home/claude/izz/edad.pkl"); J, VET = X["JOVEN"] & liq, X["VET"] & liq
day = C / C.shift(1) - 1
sob = ((day >= 0.07) & (vr >= 3) & (C < VW) & liq).fillna(False)
fail = ((dz >= 1) & (vr >= 2) & (C < VW)).fillna(False)
prev = fail.shift(1).fillna(False).astype(bool)
for k in range(2, 11): prev |= fail.shift(k).fillna(False).astype(bool)
r20, refm = fwd(20, "open"); refm = refm.reindex(C.index)
def flags(cond, lab, sample=None):
    st = cond.fillna(False).stack(); st = st[st]
    idx = [(d, t) for d, t in st.index if t in done]
    if sample and len(idx) > sample:
        rng = np.random.default_rng(1); idx = [idx[i] for i in rng.choice(len(idx), sample, replace=False)]
    rows = []
    for d, t in idx:
        g = G.get(t); dd = pd.Timestamp(d)
        def has(col, a, b):
            if g is None or not len(g): return False
            w = g[(g.d > dd + pd.Timedelta(days=a)) & (g.d <= dd + pd.Timedelta(days=b))]
            return bool(w[col].any())
        k = key.at[d, t]
        rf = refm.at[d, k] if np.isfinite(k) and k in refm.columns else np.nan
        rows.append(dict(date=d, ticker=t, x20=r20.at[d, t] - rf,
                         pre_eff=has("eff", -90, -1), pre_reg=has("reg", -90, -1), pre_pipe=has("pipe", -90, -1),
                         post_eff=has("eff", -1, 30), post_reg=has("reg", -1, 30), post_pipe=has("pipe", -1, 30)))
    R = pd.DataFrame(rows); R["pre"] = R.pre_eff | R.pre_reg | R.pre_pipe; R["post"] = R.post_eff | R.post_reg | R.post_pipe
    tot = cond.fillna(False).values.sum()
    print(f"\n{lab}: {len(R)} eventos con datos SEC (de {tot}) | exceso 20 ses. medio {R.x20.mean()*100:+.1f} %")
    print(f"   con emisión/registro/PIPE en los 90 días ANTES: {R.pre.mean()*100:.0f} %  (efectiva {R.pre_eff.mean()*100:.0f} %, registro {R.pre_reg.mean()*100:.0f} %, PIPE {R.pre_pipe.mean()*100:.0f} %)")
    print(f"   con emisión/registro/PIPE en los 30 días DESPUÉS: {R.post.mean()*100:.0f} %  (efectiva {R.post_eff.mean()*100:.0f} %)")
    for c in ("pre", "post"):
        a, b = R[R[c]].x20, R[~R[c]].x20
        print(f"   exceso 20 ses. con {c.upper():<4}: {a.mean()*100:+.1f} % (mediana {a.median()*100:+.1f}, n {a.notna().sum()})"
              f" | sin: {b.mean()*100:+.1f} % (mediana {b.median()*100:+.1f}, n {b.notna().sum()})")
    return R
R1 = flags(sob & J, "SOBREEXTENSION en JÓVENES")
R2 = flags(fail & prev & J, "SEGUNDO FALLO en JÓVENES")
R3 = flags(sob & VET, "SOBREEXTENSION en VETERANOS")
R4 = flags(J & (pd.Series(np.arange(len(C.index)) % 10 == 0, index=C.index).values[:, None]), "Control: días cualesquiera de JÓVENES", sample=4000)
R5 = flags(VET & (pd.Series(np.arange(len(C.index)) % 10 == 0, index=C.index).values[:, None]), "Control: días cualesquiera de VETERANOS", sample=4000)
pd.to_pickle({"R1": R1, "R2": R2, "R3": R3, "R4": R4, "R5": R5}, "/home/claude/izz/dilucion.pkl")
