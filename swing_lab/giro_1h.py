"""GIRO_1H_V1 (papel, congelada el 10/12/2026): girar la primera hora de los valores que más se mueven.

Estudio (research/lista_eod_20261210, secciones 4–6): en el decil alto de ATR10 % del universo con opciones, cuando la
foto del Scanner de las ~10:37 ET va A FAVOR de la tendencia del SPY (cierre sobre/bajo su media 20 el día anterior),
operar EN CONTRA desde ese precio 5 sesiones dio +2,1 % de exceso sobre beta × SPY con costes (81 sesiones jul–dic 2026,
t 2,4). Con 18 meses de barras diarias el giro cambia de signo por trimestre (2025 los movimientos continuaban): es una
hipótesis de la etapa actual, no una regla demostrada. Marcador separado por régimen (alcista tranquilo o no).
Fotos fuera del rango del día de Massive se descartan. Coste 0,2 %."""
from __future__ import annotations

import glob
import os
import sqlite3

import numpy as np
import pandas as pd

VERSION = "GIRO_1H_V1"
FREEZE = "2026-12-09"
H = 5
LEDGER = os.path.join("ledger", "giro_1h.csv")


def _massive(mdir: str) -> pd.DataFrame:
    files = sorted(glob.glob(os.path.join(mdir, "grouped_daily_*.csv.gz")))[-17:]
    m = pd.concat([pd.read_csv(f, dtype={"ticker": str}, usecols=["date", "ticker", "o", "h", "l", "c", "v"]) for f in files])
    return m.drop_duplicates(["date", "ticker"], keep="last")


def _primera_hora(cache_dir: str) -> pd.DataFrame:
    con = sqlite3.connect(os.path.join(cache_dir, "intra.sqlite"))
    try:
        I = pd.read_sql("select ticker, captured_at_utc, current_price from px", con)
    finally:
        con.close()
    I["ts"] = pd.to_datetime(I.captured_at_utc, utc=True, errors="coerce").dt.tz_convert("America/New_York")
    I = I[I.ts.notna()]
    I["date"] = I.ts.dt.date.astype(str); I["mm"] = I.ts.dt.hour * 60 + I.ts.dt.minute
    I = I[(I.mm >= 620) & (I.mm <= 660) & (I.current_price > 0)].sort_values("mm")
    return I.drop_duplicates(["ticker", "date"], keep="first").pivot(index="date", columns="ticker", values="current_price")


def _universo(cache_dir: str) -> set:
    con = sqlite3.connect(os.path.join(cache_dir, "eod.sqlite"))
    try:
        return {r[0] for r in con.execute("select distinct ticker from snap")}
    finally:
        con.close()


def compute(cache_dir: str, mdir: str) -> pd.DataFrame:
    UNI = _universo(cache_dir)
    m = _massive(mdir); m = m[m.ticker.isin(UNI | {"SPY"})]
    P = {k: m.pivot(index="date", columns="ticker", values=k).sort_index() for k in ("o", "h", "l", "c", "v")}
    C = P["c"]; cal = list(C.index); pos = {d: i for i, d in enumerate(cal)}
    liq = (C >= 5) & ((C * P["v"]).rolling(20, min_periods=10).mean() >= 10e6)
    atr = ((P["h"] - P["l"]) / C * 100).rolling(10, min_periods=5).mean()
    lr = np.log(C).diff()
    beta = lr.rolling(60, min_periods=40).cov(lr["SPY"]).div(lr["SPY"].rolling(60, min_periods=40).var(), axis=0)
    spy = C["SPY"]; s20 = spy.rolling(20).mean(); s50 = spy.rolling(50).mean()
    v20 = np.log(spy).diff().rolling(20).std(); calma = (spy > s50) & (v20 < v20.rolling(250, min_periods=120).median())
    p1 = _primera_hora(cache_dir)
    rows = []
    for d1 in p1.index:
        if d1 not in pos or pos[d1] < 60 or "SPY" not in p1.columns or not np.isfinite(p1.at[d1, "SPY"]):
            continue
        i1 = pos[d1]; t0 = cal[i1 - 1]
        a = atr.loc[t0]; ok = liq.loc[t0] & a.notna() & (a <= 25); ok["SPY"] = False
        if ok.sum() < 100:
            continue
        cut = a[ok].quantile(0.9)
        trend = 1 if spy.loc[t0] > s20.loc[t0] else -1
        sp1 = p1.at[d1, "SPY"]
        for t in a[ok][a[ok] >= cut].index:
            if t not in p1.columns:
                continue
            o, x1, hh, ll = P["o"].at[d1, t], p1.at[d1, t], P["h"].at[d1, t], P["l"].at[d1, t]
            if not all(np.isfinite([o, x1, hh, ll])) or o <= 0 or x1 == o or not (ll * 0.995 <= x1 <= hh * 1.005):
                continue
            dr = 1 if x1 > o else -1
            if dr != trend:
                continue                                   # la regla solo actúa si la 1ª hora va con la tendencia
            pos_ = -dr
            b = float(np.clip(beta.at[t0, t], 0, 4)) if np.isfinite(beta.at[t0, t]) else 1.5
            r = dict(version=VERSION, date=d1, ticker=t, primera_hora=x1 / o - 1, lado="LARGO" if pos_ > 0 else "CORTO",
                     entrada=x1, atr=a[t], calma=bool(calma.loc[t0]), mode="PROSPECTIVE" if d1 > FREEZE else "HISTORICAL",
                     status="ABIERTO", ret5=np.nan, exc5=np.nan, ret_now=np.nan)
            j = i1 + H - 1
            if j < len(cal):
                cx, sx = C.at[cal[j], t], spy.iloc[j]
                if np.isfinite(cx):
                    rr = pos_ * (cx / x1 - 1) - 0.002
                    r.update(status="CERRADO", ret5=rr, exc5=rr - b * pos_ * (sx / sp1 - 1))
            else:
                cx = C[t].iloc[-1]
                r["ret_now"] = pos_ * (cx / x1 - 1) if np.isfinite(cx) else np.nan
            rows.append(r)
    return pd.DataFrame(rows)


def _nw_t(x, lag=4):
    x = np.asarray(x, float); x = x[np.isfinite(x)]; n = len(x)
    if n < 8:
        return np.nan
    e = x - x.mean(); v = e @ e / n
    for k in range(1, min(lag, n - 1) + 1):
        v += 2 * (1 - k / (lag + 1)) * (e[k:] @ e[:-k]) / n
    return x.mean() / np.sqrt(v / n) if v > 0 else np.nan


def markdown(R: pd.DataFrame) -> tuple[str, str]:
    last = R.date.max()
    hoy = R[R.date == last]
    md = [f"# {VERSION} — primera hora del {last} (PAPEL, hipótesis de la etapa actual, 5 sesiones)", "",
          "Decil alto de ATR; si la foto de las ~10:37 ET va a favor de la tendencia del SPY, se opera en contra desde ese "
          "precio. En 81 sesiones (jul–dic 2026) +2,1 % de exceso a 5 sesiones; con 18 meses el giro cambia de signo según "
          "la etapa. Sin ventaja demostrada.", ""]
    if len(hoy):
        md += ["| Ticker | 1ª hora | Posición | Entrada (10:37 ET) | ATR | Ahora |", "|---|---:|---|---:|---:|---:|"]
        for r in hoy.sort_values("primera_hora", key=abs, ascending=False).head(25).itertuples():
            v = r.ret5 if np.isfinite(r.ret5) else r.ret_now
            now = "—" if not np.isfinite(v) else f"{v*100:+.1f} %" + (" (cerrada)" if np.isfinite(r.ret5) else "")
            md.append(f"| {r.ticker} | {r.primera_hora*100:+.1f} % | {r.lado} | {r.entrada:.2f} | {r.atr:.1f} % | {now} |")
        md.append(f"\n{len(hoy)} señales ese día (las 25 de mayor arranque). Lista completa en ledger/giro_1h.csv.")
    else:
        md.append("Ese día la primera hora no fue a favor de la tendencia en ningún valor del decil.")
    sb = [f"## Marcador {VERSION} (papel; exceso a 5 sesiones sobre beta × SPY, con costes)", "",
          "| Modo | Régimen | Cerradas | Días | Media | Exceso | t (por día) | Aciertos |", "|---|---|---:|---:|---:|---:|---:|---:|"]
    c = R[R.status == "CERRADO"]
    for (mode, cm), g in c.groupby(["mode", "calma"]):
        by = g.groupby("date").exc5.mean()
        sb.append(f"| {mode} | {'tranquilo' if cm else 'no tranquilo'} | {len(g)} | {len(by)} | {g.ret5.mean()*100:+.2f} % | "
                  f"{g.exc5.mean()*100:+.2f} % | {_nw_t(by.values):+.1f} | {(g.ret5 > 0).mean()*100:.0f} % |")
    for mode, g in c.groupby("mode"):
        by = g.groupby("date").exc5.mean()
        sb.append(f"| **{mode}** | todos | {len(g)} | {len(by)} | {g.ret5.mean()*100:+.2f} % | {g.exc5.mean()*100:+.2f} % | "
                  f"{_nw_t(by.values):+.1f} | {(g.ret5 > 0).mean()*100:.0f} % |")
    return "\n".join(md), "\n".join(sb)


def run(cache_dir: str, mdir: str, out_dir: str = "out") -> str:
    R = compute(cache_dir, mdir)
    if R.empty:
        return f"{VERSION}: sin datos"
    os.makedirs("ledger", exist_ok=True)
    R.to_csv(LEDGER, index=False)
    md, sb = markdown(R)
    for fn, txt in (("rebote_calls.md", md), ("rebote_calls_scoreboard.md", sb)):
        with open(os.path.join(out_dir, fn), "a", encoding="utf-8") as fh:
            fh.write("\n\n" + txt)
    return f"{VERSION}: {len(R)} señales en {R.date.nunique()} sesiones (última {R.date.max()})"
