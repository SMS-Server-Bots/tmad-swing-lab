"""MOVE_TREND_V1 con 2 años de Massive (barras diarias) y marcas candidatas — 10/12/2026.
Réplica de la regla congelada (swing_lab/move_trend.py) en el universo con opciones (valores que alguna vez salen en
el Scanner) y líquidos (≥ 5 $, ≥ 10 M$/día):
  decil superior de ATR10 % (≤ 25 %); lado = SPY sobre/bajo su media de 20; entrada por ruptura del máximo/mínimo de t
  en 2 sesiones (se cancela si antes toca el extremo contrario); stop inicial = extremo contrario; stop dinámico 2×ATR
  desde el mejor precio; salida al stop o al cierre de la 10.ª sesión; coste 0,2 %.
Con barras diarias el orden de los toques dentro del día no se conoce: versión PESIMISTA (si en el mismo día se toca
entrada y extremo contrario, entra y sale con pérdida; el stop se mira antes que el nuevo máximo/mínimo) y NEUTRA
(ese día se cancela). Referencias: «ingenua» (mismos valores y lado, entra en la apertura siguiente y aguanta 10 sesiones)
y el SPY en el mismo lado y ventana. Marcas medidas en el día de señal (sin mirar el futuro)."""
import sys, glob
import numpy as np, pandas as pd, sqlite3

sys.path.insert(0, "/home/claude/tmad-swing-lab")
from swing_lab.gex_strike_track import nw_t

OUT = "/home/claude/tmad-swing-lab/research/lista_eod_20261210/"
m = pd.read_pickle("/home/claude/data/massive/all.pkl")[["date", "ticker", "o", "h", "l", "c", "v"]]
ex = pd.concat(pd.read_csv(f, usecols=["date", "ticker", "o", "h", "l", "c", "v"]) for f in glob.glob("/tmp/labtest2/massive/grouped_daily_2026-1[12].csv.gz"))
m = pd.concat([m, ex]).drop_duplicates(["date", "ticker"], keep="last")
P = {k: m.pivot(index="date", columns="ticker", values=k).sort_index() for k in ("o", "h", "l", "c", "v")}
O, H, L, C, V = (P[k] for k in ("o", "h", "l", "c", "v"))
cal = list(C.index); n = len(cal)
UNI = {r[0] for r in sqlite3.connect("/home/claude/hc/eod.sqlite").execute("select distinct ticker from snap")}
cols = [t for t in C.columns if t in UNI or t == "SPY"]
O, H, L, C, V = (x[cols] for x in (O, H, L, C, V))
dv = (C * V).rolling(20, min_periods=10).mean()
liq = (C >= 5) & (dv >= 10e6)
atr = ((H - L) / C * 100).rolling(10, min_periods=5).mean()
spy = C["SPY"]; sma20 = spy.rolling(20).mean(); sma50 = spy.rolling(50).mean()
r = np.log(spy).diff(); v20 = r.rolling(20).std() * np.sqrt(252); med = v20.rolling(250, min_periods=120).median()
calma = (spy > sma50) & (v20 < med)
mom20 = C / C.shift(20) - 1
day_ret = C / C.shift(1) - 1
dsig = (np.log(C).diff()).rolling(20).std().shift(1)
closeloc = (C - L) / (H - L)
lrC = np.log(C).diff(); rs = lrC["SPY"]
beta = (lrC.rolling(60, min_periods=40).cov(rs)).div(rs.rolling(60, min_periods=40).var(), axis=0)

# JOVEN y dilución
first = C.notna().idxmax(); posd = {d: k for k, d in enumerate(cal)}; fi = {t: posd[first[t]] for t in C.columns}
def joven(t, i):
    if fi[t] >= 25 and i - fi[t] < 135: return True
    return (not bool(liq[t].iloc[i - 135])) if i >= 135 else False
F = pd.read_csv("/home/claude/sec_data/edgar_filings.csv.gz", dtype=str)
EFF = {"424B1", "424B4", "424B5", "424B7"}; REG = {"S-1", "S-1/A", "F-1", "F-1/A", "S-3", "S-3/A", "F-3", "F-3/A"}
pipe = (F.form == "8-K") & F["items"].fillna("").str.contains("3.02", regex=False)
dil = F[F.form.isin(EFF | REG) | pipe].groupby("ticker").filing_date.apply(sorted).to_dict()
earn = F[(F.form == "8-K") & F["items"].fillna("").str.contains("2.02", regex=False)].groupby("ticker").filing_date.apply(sorted).to_dict()
cov = set(F.ticker)
def window_has(lst, lo, hi): return any(lo <= x <= hi for x in lst)

recs = []
start = 140   # historia mínima para las marcas (joven 135 sesiones, régimen 120)
for i in range(start, n - 1):
    d = cal[i]
    if not np.isfinite(sma20.iloc[i]): continue
    up = bool(spy.iloc[i] > sma20.iloc[i])
    a = atr.iloc[i]; ok = liq.iloc[i] & a.notna() & (a <= 25) & (H.iloc[i] > L.iloc[i])
    ok["SPY"] = False
    cand = a[ok]
    if len(cand) < 100: continue
    cut = cand.quantile(0.9); sel = cand[cand >= cut].index
    mr = mom20.iloc[i][ok].rank(pct=True)
    for t in sel:
        hi_t, lo_t = H.at[d, t], L.at[d, t]
        trig, stop0 = (hi_t, lo_t) if up else (lo_t, hi_t)
        at = a[t] / 100
        res = {}
        for mode in ("pes", "neu"):
            entry = None; ent_i = None; st = stop0; best = None; ret = None
            for k in range(1, 3):
                j = i + k
                if j >= n: break
                o_, h_, l_, c_ = O.iat[j, O.columns.get_loc(t)], H.iat[j, H.columns.get_loc(t)], L.iat[j, L.columns.get_loc(t)], C.iat[j, C.columns.get_loc(t)]
                if not np.isfinite(o_): continue
                if up:
                    if o_ <= stop0: break                       # abre por debajo del extremo contrario: cancelada
                    if o_ >= trig: entry = o_
                    elif h_ >= trig:
                        if l_ <= stop0 and mode == "neu": break
                        entry = trig
                    else:
                        if l_ <= stop0: break
                        continue
                else:
                    if o_ >= stop0: break
                    if o_ <= trig: entry = o_
                    elif l_ <= trig:
                        if h_ >= stop0 and mode == "neu": break
                        entry = trig
                    else:
                        if h_ >= stop0: break
                        continue
                ent_i = j; best = entry
                # resto del día de entrada (pesimista: el stop antes que el nuevo extremo)
                if up and l_ <= st: ret = st / entry - 1
                elif (not up) and h_ >= st: ret = 1 - st / entry
                else:
                    best = max(best, h_) if up else min(best, l_)
                    st = max(st, best * (1 - 2 * at)) if up else min(st, best * (1 + 2 * at))
                break
            if entry is not None and ret is None:
                for j in range(ent_i + 1, min(ent_i + 10, n)):
                    o_, h_, l_, c_ = (X.iat[j, X.columns.get_loc(t)] for X in (O, H, L, C))
                    if not np.isfinite(o_): continue
                    if up:
                        if o_ <= st: ret = o_ / entry - 1; break
                        if l_ <= st: ret = st / entry - 1; break
                        best = max(best, h_); st = max(st, best * (1 - 2 * at))
                    else:
                        if o_ >= st: ret = 1 - o_ / entry; break
                        if h_ >= st: ret = 1 - st / entry; break
                        best = min(best, l_); st = min(st, best * (1 + 2 * at))
                    last_j = j
                if ret is None and ent_i + 9 > n - 1: ret = np.nan
                elif ret is None:
                    jj = ent_i + 9
                    if jj <= ent_i or not np.isfinite(C.iat[jj, C.columns.get_loc(t)]): ret = np.nan
                    else:
                        cx = C.iat[jj, C.columns.get_loc(t)]
                        ret = cx / entry - 1 if up else 1 - cx / entry
            res[mode] = (ret - 0.002) if (entry is not None and ret is not None and np.isfinite(ret)) else (np.nan if entry is not None else None)
            res[mode + "_in"] = entry is not None
        # ingenua: apertura siguiente → cierre de la 10.ª sesión
        j0, j1 = i + 1, min(i + 10, n - 1)
        o1, c10 = O.at[cal[j0], t], C.at[cal[j1], t]
        nai = ((c10 / o1 - 1) if up else (1 - c10 / o1)) - 0.002 if j1 - j0 == 9 and np.isfinite(o1) and np.isfinite(c10) else np.nan
        sp = spy.iloc[j1] / O["SPY"].iloc[j0] - 1 if j1 - j0 == 9 else np.nan
        hi_i = cal[min(i + 12, n - 1)]
        extra = {}
        for hold in (5, 7):
            j1h = i + hold
            if j1h <= n - 1 and np.isfinite(o1):
                ch = C.at[cal[j1h], t]; sph = spy.iloc[j1h] / O["SPY"].iloc[j0] - 1
                extra[f"ing{hold}"] = ((ch / o1 - 1) if up else (1 - ch / o1)) - 0.002
                extra[f"spy{hold}"] = sph if up else -sph
                # con stop de catástrofe fijo a 3×ATR desde la entrada (pesimista: se mira el extremo del día)
                stp = o1 * (1 - 3 * at) if up else o1 * (1 + 3 * at); rr = None
                for jj in range(j0, j1h + 1):
                    lo_, hi_ = L.at[cal[jj], t], H.at[cal[jj], t]; op_ = O.at[cal[jj], t]
                    if up and lo_ <= stp: rr = (min(op_, stp) / o1 - 1); break
                    if (not up) and hi_ >= stp: rr = (1 - max(op_, stp) / o1); break
                extra[f"cat{hold}"] = (rr if rr is not None else extra[f"ing{hold}"] + 0.002) - 0.002
        extra["beta"] = beta.at[d, t]
        recs.append(dict(
            S=d, ticker=t, side="LONG" if up else "SHORT", atr=a[t],
            pes=res["pes"], neu=res["neu"], entra=res["pes_in"], ing=nai, spy_lado=(sp if up else -sp) if np.isfinite(sp) else np.nan,
            joven=joven(t, i), diluye=window_has(dil.get(t, []), (pd.Timestamp(d) - pd.Timedelta(days=90)).strftime("%Y-%m-%d"), d) if t in cov else np.nan,
            resultados=window_has(earn.get(t, []), d, hi_i) if t in cov else np.nan,
            mom_pct=mr.get(t, np.nan), calma=bool(calma.iloc[i]),
            dia=day_ret.at[d, t], dia_sig=day_ret.at[d, t] / dsig.at[d, t] if dsig.at[d, t] > 0 else np.nan,
            cierre_rango=closeloc.at[d, t], **extra, vol_x=V.at[d, t] / V[t].iloc[i - 20:i].mean() if V[t].iloc[i - 20:i].mean() > 0 else np.nan))
    if i % 50 == 0: print(d, len(recs), flush=True)

T = pd.DataFrame(recs)
T.to_csv(OUT + "senales_2y.csv.gz", index=False)
print("señales", len(T), "días", T.S.nunique(), "| entran", int(T.entra.sum()))
