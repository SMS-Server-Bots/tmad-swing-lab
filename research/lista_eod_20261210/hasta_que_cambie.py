"""«Válido hasta que cambie la situación» (idea de Raul, 10/12/2026 00:02): sin plazo fijo ni stop ajustado.
Libro de posiciones: un valor entra cuando aparece en la lista y la situación se cumple; mientras está dentro no se
vuelve a abrir. Entrada en la apertura siguiente a la señal; salida en la apertura siguiente al cierre en que la
situación cambia. Tope de 60 sesiones. Coste 0,2 %. Reglas fijadas ANTES de ver resultados:

A) MOVE_TREND (decil de ATR, lado del SPY frente a su media de 20)
   cambio de situación = el SPY cierra al otro lado de su media de 20 (mercado), o el valor cierra al otro lado de
   su media de 10 (el valor); variantes: solo mercado, solo valor, lo primero de los dos.
B) MOMENTUM_REGIMEN (20 % con mejor tendencia de 20 días, volumen 2–3×, SPY sobre media de 50 y volatilidad baja; largos)
   cambio de situación = se apaga el régimen, o el valor cierra bajo su media de 20.
C) Cortos en jóvenes con dilución en 90 días tras una subida que no se sostiene (≥ 1σ, vol ≥ 2×, cierre bajo el 70 % del rango)
   cambio de situación = el valor cierra sobre su media de 20, o sobre el máximo del día de señal.
Medida: resultado por operación, sesiones dentro y exceso sobre beta(60 d) × SPY en la misma ventana; t por mes de
entrada (las operaciones solapan)."""
import sys, glob
import numpy as np, pandas as pd, sqlite3
sys.path.insert(0, "/home/claude/tmad-swing-lab")
from swing_lab.gex_strike_track import nw_t

m = pd.read_pickle("/home/claude/data/massive/all.pkl")[["date", "ticker", "o", "h", "l", "c", "v"]]
ex = pd.concat(pd.read_csv(f, usecols=["date", "ticker", "o", "h", "l", "c", "v"]) for f in glob.glob("/tmp/labtest2/massive/grouped_daily_2026-1[12].csv.gz"))
m = pd.concat([m, ex]).drop_duplicates(["date", "ticker"], keep="last")
UNI = {r[0] for r in sqlite3.connect("/home/claude/hc/eod.sqlite").execute("select distinct ticker from snap")}
m = m[m.ticker.isin(UNI | {"SPY"})]
P = {k: m.pivot(index="date", columns="ticker", values=k).sort_index() for k in ("o", "h", "l", "c", "v")}
O, H, L, C, V = (P[k].values for k in ("o", "h", "l", "c", "v"))
cal = list(P["c"].index); tick = list(P["c"].columns); n, k = C.shape
si = tick.index("SPY")
Cdf = P["c"]
liq = ((Cdf >= 5) & ((Cdf * P["v"]).rolling(20, min_periods=10).mean() >= 10e6)).values
atr = (((P["h"] - P["l"]) / Cdf * 100).rolling(10, min_periods=5).mean()).values
sma10 = Cdf.rolling(10).mean().values; sma20 = Cdf.rolling(20).mean().values
spy = C[:, si]; spy20 = sma20[:, si]; spy50 = pd.Series(spy).rolling(50).mean().values
r = np.diff(np.log(spy), prepend=np.nan); v20 = pd.Series(r).rolling(20).std().values * np.sqrt(252)
med = pd.Series(v20).rolling(250, min_periods=120).median().values
calma = (spy > spy50) & (v20 < med)
mom20 = (Cdf / Cdf.shift(20) - 1).values
vr = (P["v"] / P["v"].rolling(20).mean().shift(1)).values
lr = np.log(Cdf).diff()
beta = (lr.rolling(60, min_periods=40).cov(lr["SPY"]).div(lr["SPY"].rolling(60, min_periods=40).var(), axis=0)).values
dsig = lr.rolling(20).std().shift(1).values
dret = (Cdf / Cdf.shift(1) - 1).values
cloc = ((Cdf - P["l"]) / (P["h"] - P["l"])).values
# jóvenes y dilución
first = np.argmax(~np.isnan(C), axis=0)
F = pd.read_csv("/home/claude/sec_data/edgar_filings.csv.gz", dtype=str)
EFF = {"424B1", "424B4", "424B5", "424B7"}; REG = {"S-1", "S-1/A", "F-1", "F-1/A", "S-3", "S-3/A", "F-3", "F-3/A"}
pipe = (F.form == "8-K") & F["items"].fillna("").str.contains("3.02", regex=False)
dil = F[F.form.isin(EFF | REG) | pipe].groupby("ticker").filing_date.apply(sorted).to_dict()
def joven(j, i):
    if first[j] >= 25 and i - first[j] < 135: return True
    return (not liq[i - 135, j]) if i >= 135 else False
def diluye(t, d):
    lo = (pd.Timestamp(d) - pd.Timedelta(days=90)).strftime("%Y-%m-%d")
    return any(lo <= x <= d for x in dil.get(t, []))

START, CAP = 140, 60

def run(entry_fn, exit_fn, name):
    recs = []
    busy = np.full(k, -1)
    for i in range(START, n - 1):
        cand = entry_fn(i)
        for j, side in cand:
            if busy[j] >= i: continue
            e = i + 1
            if not np.isfinite(O[e, j]): continue
            x = None
            for q in range(e, min(e + CAP, n - 1)):
                if not np.isfinite(C[q, j]): continue
                if exit_fn(q, j, side, i):
                    x = q + 1; break
            if x is None:
                if e + CAP < n - 1: x = e + CAP
                else: busy[j] = n; continue          # sigue abierta: fuera de la medida
            px_out = O[x, j] if np.isfinite(O[x, j]) else C[x - 1, j]
            ret = (px_out / O[e, j] - 1) * side - 0.002
            sp = (O[x, si] / O[e, si] - 1) * side
            b = beta[i, j] if np.isfinite(beta[i, j]) else 1.5
            recs.append(dict(S=cal[i], ticker=tick[j], side=side, ret=ret, dias=x - e, spy=sp, exc=ret - min(max(b, 0), 4) * sp))
            busy[j] = x
    R = pd.DataFrame(recs)
    if R.empty: print(name, "sin operaciones"); return R
    R["mes"] = R.S.str[:7]
    g = R.groupby("mes").exc.mean()
    print(f"{name:<62} n {len(R):>5} | media {R.ret.mean()*100:+6.2f} % | mediana {R.ret.median()*100:+6.2f} % | gana {(R.ret>0).mean()*100:3.0f} % | "
          f"sesiones {R.dias.median():.0f} | exceso {R.exc.mean()*100:+6.2f} % (t meses {nw_t(g.values, 1):+.1f}, {(g>0).sum()}/{len(g)} meses +)")
    return R

# A) MOVE_TREND
def ent_mt(i):
    if not np.isfinite(spy20[i]): return []
    side = 1 if spy[i] > spy20[i] else -1
    a = atr[i]; ok = liq[i] & np.isfinite(a) & (a <= 25); ok[si] = False
    if ok.sum() < 100: return []
    cut = np.nanquantile(a[ok], 0.9)
    return [(j, side) for j in np.where(ok & (a >= cut))[0]]
ex_mkt = lambda q, j, s, i: (spy[q] < spy20[q]) if s > 0 else (spy[q] > spy20[q])
ex_val = lambda q, j, s, i: (C[q, j] < sma10[q, j]) if s > 0 else (C[q, j] > sma10[q, j])
ex_any = lambda q, j, s, i: ex_mkt(q, j, s, i) or ex_val(q, j, s, i)
print("A) MOVE_TREND hasta que cambie la situación")
RA = {}
for nm, fx in (("mercado (SPY cruza su media 20)", ex_mkt), ("valor (cruza su media 10)", ex_val), ("lo primero de los dos", ex_any)):
    RA[nm] = run(ent_mt, fx, "  salida: " + nm)
for nm, R in RA.items():
    for s, g in R.groupby("side"):
        gg = g.groupby("mes").exc.mean()
        print(f"     {nm[:28]:<28} {'LARGO' if s > 0 else 'CORTO'}: n {len(g)} media {g.ret.mean()*100:+.2f} % exceso {g.exc.mean()*100:+.2f} % (t {nw_t(gg.values,1):+.1f}) sesiones {g.dias.median():.0f}")
# largos solo en régimen tranquilo
def ent_mt_calma(i):
    return [(j, s) for j, s in ent_mt(i) if s < 0 or calma[i]]
run(ent_mt_calma, ex_any, "  lo primero de los dos, largos solo en mercado tranquilo")

# B) MOMENTUM_REGIMEN
def ent_mom(i):
    if not calma[i]: return []
    ok = liq[i] & np.isfinite(mom20[i]); ok[si] = False
    if ok.sum() < 100: return []
    rk = pd.Series(mom20[i][ok]).rank(pct=True).values
    idx = np.where(ok)[0]
    return [(j, 1) for j, rr in zip(idx, rk) if rr >= 0.8 and 2 <= vr[i, j] < 3]
print("\nB) MOMENTUM_REGIMEN hasta que cambie la situación")
run(ent_mom, lambda q, j, s, i: (not calma[q]) or C[q, j] < sma20[q, j], "  salida: se apaga el régimen o cierra bajo su media 20")
run(ent_mom, lambda q, j, s, i: (not calma[q]), "  salida: solo cuando se apaga el régimen")
run(ent_mom, lambda q, j, s, i: q - i >= 20, "  referencia: plazo fijo 20 sesiones")

# C) jóvenes con dilución tras una subida que falla (cortos)
def ent_jd(i):
    out = []
    ok = liq[i] & np.isfinite(dsig[i]) & (dsig[i] > 0); ok[si] = False
    for j in np.where(ok & (dret[i] / np.where(dsig[i] > 0, dsig[i], np.nan) >= 1) & (vr[i] >= 2) & (cloc[i] < 0.7))[0]:
        if joven(j, i) and diluye(tick[j], cal[i]): out.append((j, -1))
    return out
print("\nC) Cortos en jóvenes con dilución tras una subida que falla")
run(ent_jd, lambda q, j, s, i: C[q, j] > sma20[q, j] or C[q, j] > H[i, j], "  salida: cierra sobre su media 20 o sobre el máximo de la señal")
run(ent_jd, lambda q, j, s, i: q - i >= 20, "  referencia: plazo fijo 20 sesiones")

# D) Robustez de B con salida solo por régimen
print("\nD) Robustez: MOMENTUM_REGIMEN con salida cuando se apaga el régimen")
RB = run(ent_mom, lambda q, j, s, i: (not calma[q]), "  tope 60 sesiones")
CAP = 120
run(ent_mom, lambda q, j, s, i: (not calma[q]), "  tope 120 sesiones")
CAP = 60
RB = RB.sort_values("S")
mid = RB.S.iloc[len(RB) // 2]
for et, g in (("primera mitad", RB[RB.S < mid]), ("segunda mitad", RB[RB.S >= mid])):
    print(f"  {et}: n {len(g)} media {g.ret.mean()*100:+.2f} % mediana {g.ret.median()*100:+.2f} % exceso {g.exc.mean()*100:+.2f} %")
q99 = RB.ret.quantile(0.99)
print(f"  sin el 1 % mejor: media {RB[RB.ret < q99].ret.mean()*100:+.2f} %  | sin el 5 % mejor: {RB[RB.ret < RB.ret.quantile(0.95)].ret.mean()*100:+.2f} %")
print("  episodios de régimen (entradas por mes):", RB.groupby('mes').size().to_dict())
print("  resultado medio por mes de entrada:", (RB.groupby('mes').ret.mean()*100).round(1).to_dict())
top = RB.groupby("ticker").ret.sum().sort_values(ascending=False).head(10)
print("  valores que más aportan (suma):", (top*100).round(0).to_dict())

print("\nE) Plazo fijo 20 sesiones por mitades (referencia)")
RF = run(ent_mom, lambda q, j, s, i: q - i >= 20, "  plazo fijo 20").sort_values("S")
for et, g in (("primera mitad (< " + mid + ")", RF[RF.S < mid]), ("segunda mitad", RF[RF.S >= mid])):
    print(f"  {et}: n {len(g)} media {g.ret.mean()*100:+.2f} % mediana {g.ret.median()*100:+.2f} % exceso {g.exc.mean()*100:+.2f} %")
