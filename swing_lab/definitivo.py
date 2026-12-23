"""Señales del Scanner con el dato DEFINITIVO de la sesión (congelado 22/12/2026; research/auditoria_20261222).

La foto de cierre del bot lleva momentum, señal de opciones y surge de la sesión anterior. Desde la 6.2.80 el Data Bot guarda a las
22:30 ET los valores definitivos en la base de flujo (tabla ``scanner_definitive``). Este módulo los lee en solo lectura, los
acumula en ``ledger/definitivo.csv.gz`` (no se sube a GitHub: el repositorio es público) y mide tres hipótesis en papel. Las V1 que
leen la foto (REBOTE_CALLS_V1, CALL_FADE_V1, TOP10) no se tocan.

Reglas (no se cambian; un cambio = versión nueva). Entrada en la APERTURA de la sesión siguiente a la señal:
  REBOTE_CALLS_DEF_V2  acción líquida, momentum en el 10 % más bajo y CALL SURGE (High/Very High Call GEX). Exceso a 20 sesiones
                       frente a los hundidos SIN etiqueta del mismo día. Éxito: ≥ 40 cerradas, media > 0, t por semana ≥ 2.
  SURGE_DEF_LS_V1      acciones líquidas: media CALL SURGE − media PUT SURGE del día a 5 sesiones. Éxito: ≥ 40 sesiones, t ≥ 2.
  PUT_SURGE_INDICES_V1 (tesis de Raul) SPY/QQQ/IWM/DIA con PUT SURGE, CORE ↑ y 5 sesiones de subida: retorno a 3 y 5 sesiones.
                       Éxito: ≥ 20 casos en ≥ 15 días distintos, media a 5 < 0 y baja ≥ 60 %.
  EUFORIA_CALLS_V1     (23/12/2026, research/euforia_20261223) porcentaje de acciones líquidas con CALL SURGE en el 20 % más alto de
                       las 60 lecturas anteriores: SPY a 10 sesiones. Episodios separados ≥ 10 sesiones, solo lecturas desde el 24/12.
                       Éxito: ≥ 10 episodios, media < 0 y por debajo de la de cualquier día, baja ≥ 65 %.
Líquida: precio ≥ 5 $ y ≥ 10 M$/día de media en 20 sesiones.
"""
from __future__ import annotations

import os
import sqlite3

import numpy as np
import pandas as pd

from .spike_fade import load as load_massive, nw_t

VERSION = "DEFINITIVO_V1"
STORE = os.path.join("ledger", "definitivo.csv.gz")
COLS = ["session_date", "ticker", "category", "trend", "option_signal", "unusual_flow_signal", "momentum_score", "long_score",
        "total_gex", "otm_call_volume_z", "otm_put_volume_z", "pc_ratio"]
CALL = {"High Call GEX", "Very High Call GEX"}
PUT = {"High Put GEX", "Very High Put GEX"}
INDICES = ("SPY", "QQQ", "IWM", "DIA")
SEED_AMP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "seed", "amplitud_call_surge.csv")
EUFORIA_DESDE = "2026-12-24"


def read_live(db: str) -> pd.DataFrame:
    """Filas de la tabla nueva; vacío si el Data Bot aún no la tiene (versión < 6.2.80)."""
    if not os.path.exists(db):
        return pd.DataFrame(columns=COLS)
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        if not con.execute("select 1 from sqlite_master where name='scanner_definitive'").fetchone():
            return pd.DataFrame(columns=COLS)
        return pd.read_sql(f"select {','.join(COLS)} from scanner_definitive", con)
    finally:
        con.close()


def _forward(m: pd.DataFrame, tickers: set) -> dict:
    m = m[m.ticker.isin(tickers)]
    O, C, V = (m.pivot(index="date", columns="ticker", values=k).sort_index() for k in ("o", "c", "v"))
    en = O.shift(-1)
    F = {f"e{h}": (C.shift(-h) / en - 1).where(lambda x: x.abs() < 1) for h in (3, 5, 20)}
    F["liq"] = (C >= 5) & ((C * V).rolling(20, min_periods=15).mean() >= 10e6)
    F["up5"] = C / C.shift(5) - 1
    return F


def evaluate(S: pd.DataFrame, m: pd.DataFrame) -> dict:
    F = _forward(m, set(S.ticker))
    X = S.copy()
    for k, W in F.items():
        s = W.stack().rename(k); s.index.names = ["session_date", "ticker"]
        X = X.merge(s.reset_index(), on=["session_date", "ticker"], how="left")
    X["liq"] = X.liq.fillna(False).astype(bool)
    A = X[X.liq & X.category.fillna("Stocks").eq("Stocks")].copy()
    A["q"] = A.groupby("session_date").momentum_score.rank(pct=True)
    low = A[A.q <= 0.10]
    plain = low[low.unusual_flow_signal.isna() | low.unusual_flow_signal.isin(["", "-"])].groupby("session_date").e20.mean()
    R = low[low.unusual_flow_signal.isin(CALL)].copy()
    R["exceso20"] = R.e20 - R.session_date.map(plain)
    c5, p5 = (A[A.unusual_flow_signal.isin(k)].groupby("session_date").e5.agg(["mean", "count"]) for k in (CALL, PUT))
    ls = c5.join(p5, lsuffix="_c", rsuffix="_p", how="inner")
    ls = (ls.mean_c - ls.mean_p)[(ls.count_c >= 5) & (ls.count_p >= 5)].dropna()
    I = X[X.ticker.isin(INDICES) & X.unusual_flow_signal.isin(PUT) & (X.trend == "↑") & (X.up5 > 0)]
    return {"rebote": R, "ls": ls, "indices": I, "euforia": euforia(A, m), "sesiones": S.session_date.nunique(), "ultima": S.session_date.max()}


def euforia(A: pd.DataFrame, m: pd.DataFrame) -> dict:
    """Amplitud de CALL SURGE (semilla histórica + tabla definitiva), percentil sobre 60 lecturas y resultado del SPY a 10 sesiones."""
    g = A.groupby("session_date").unusual_flow_signal
    x = g.apply(lambda s: s.isin(CALL).mean())[g.size() >= 300]
    if os.path.exists(SEED_AMP):
        old = pd.read_csv(SEED_AMP, index_col=0).iloc[:, 0]
        x = pd.concat([old[~old.index.isin(x.index)], x])
    x = x.sort_index()
    q = x.rolling(61, min_periods=26).apply(lambda a: (a[:-1] < a[-1]).mean(), raw=True)
    spy = m[m.ticker == "SPY"].drop_duplicates("date").set_index("date").sort_index()
    cal = list(spy.index); pos = {d: i for i, d in enumerate(cal)}
    ev, last = [], -99
    for d in q.index[(q >= 0.8) & (q.index >= EUFORIA_DESDE)]:
        if d in pos and pos[d] - last >= 10:
            last = pos[d]
            ev.append((d, spy.c.iloc[last + 10] / spy.o.iloc[last + 1] - 1 if last + 10 < len(cal) else np.nan))
    fwd = (spy.c.shift(-10) / spy.o.shift(-1) - 1)
    return {"ultima": x.index[-1], "valor": float(x.iloc[-1]), "pct": float(q.iloc[-1]), "ev": pd.DataFrame(ev, columns=["d", "r"]),
            "base": float(fwd[fwd.index >= EUFORIA_DESDE].mean())}


def markdown(E: dict) -> tuple[str, str]:
    R, ls, I, last = E["rebote"], E["ls"], E["indices"], E["ultima"]
    hoy = R[R.session_date == last].sort_values("momentum_score"); ih = I[I.session_date == last]
    md = [f"# Señales con dato definitivo — sesión {last} (PAPEL)", "",
          "**Hundido + CALL SURGE** (lectura alcista a 20 sesiones): " + (", ".join(hoy.ticker) or "ninguno"), "",
          "**Put surge en índices que venían subiendo** (lectura bajista a 3–5 sesiones): " + (", ".join(ih.ticker) or "ninguno"), "",
          f"**Euforia de calls** (lectura bajista del SPY a 10 sesiones si está ≥ 80): {E['euforia']['valor'] * 100:.1f} % de las acciones con "
          f"call surge, percentil {E['euforia']['pct'] * 100:.0f}" + (" → ACTIVA" if E["euforia"]["pct"] >= 0.8 else "")]
    c = R.exceso20.dropna(); wk = c.groupby(pd.to_datetime(R.session_date[c.index]).dt.strftime("%G%V")).mean()
    i5 = I.e5.dropna()
    pct = lambda v: f"{v * 100:+.2f} %" if np.isfinite(v) else "—"  # noqa: E731
    t = lambda v, k: f"{nw_t(v.values, k):+.1f}" if len(v) >= 5 else "—"  # noqa: E731
    sb = [f"## Marcador con dato definitivo (papel, desde {E['sesiones']} sesiones guardadas)", "",
          "| Hipótesis | Casos cerrados | Resultado medio | t | Éxito si |", "|---|---:|---:|---:|---|",
          f"| REBOTE_CALLS_DEF_V2 (20 ses.) | {len(c)} | {pct(c.mean())} | {t(wk, 4)} | ≥ 40, media > 0, t ≥ 2 |",
          f"| SURGE_DEF_LS_V1 (5 ses.) | {len(ls)} sesiones | {pct(ls.mean())} | {t(ls, 4)} | ≥ 40 sesiones, t ≥ 2 |",
          f"| PUT_SURGE_INDICES_V1 (5 ses.) | {len(i5)} en {I.session_date[i5.index].nunique()} días | {pct(i5.mean())} | — | "
          f"≥ 20 en ≥ 15 días, media < 0, baja ≥ 60 % |",
          f"| EUFORIA_CALLS_V1 (SPY 10 ses.) | {E['euforia']['ev'].r.notna().sum()} episodios | {pct(E['euforia']['ev'].r.mean())} "
          f"(cualquier día {pct(E['euforia']['base'])}) | — | ≥ 10, media < 0 y < base, baja ≥ 65 % |"]
    return "\n".join(md), "\n".join(sb)


def run(data_root: str | None, mdir: str) -> tuple[str, str]:
    live = os.path.join(data_root or "", "data_bot", "db", "live", "tmad_flow_live.db")
    new = read_live(live)
    old = pd.read_csv(STORE, dtype={"session_date": str}) if os.path.exists(STORE) else pd.DataFrame(columns=COLS)
    S = new if old.empty else old if new.empty else pd.concat([old, new], ignore_index=True)
    if S.empty:
        print(f"{VERSION}: sin datos definitivos todavía (Data Bot < 6.2.80)"); return "", ""
    S = S.drop_duplicates(["session_date", "ticker"], keep="last").sort_values(["session_date", "ticker"])
    os.makedirs("ledger", exist_ok=True); S.to_csv(STORE, index=False)
    m = load_massive(mdir)
    if m.empty:
        print(f"{VERSION}: sin precios de Massive"); return "", ""
    E = evaluate(S, m)
    print(f"{VERSION}: {E['sesiones']} sesiones (última {E['ultima']}), {len(E['rebote'])} rebotes, {len(E['ls'])} días call−put, {len(E['indices'])} índices")
    return markdown(E)
