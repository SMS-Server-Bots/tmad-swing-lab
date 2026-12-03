"""REBOTE_CALLS_V1 — valores hundidos (momentum en el 10 % más bajo del Scanner) con CALL SURGE → rebote (CONGELADO 03/12/2026).

Origen: research/eventos_scanner_20261203 (idea del tuit de Alessio sobre DRAM). 22/07–20/11/2026: 388 eventos,
+2,4 % a 20 sesiones frente a valores de igual volatilidad y tamaño (t +4,5; +1,7 % y +5,8 % en cada mitad; sin
extremos +2,1 %; mediana +0,6 %; aciertos 52 %). Mismo valor hundido SIN surge: +0,6 %. Umbrales vecinos parecidos.
Pago asimétrico (pocos rebotes grandes): P(sube ≥ 1σ) 20 %, igual que la base → interesa por la media, no por la frecuencia.
Reglas (no se tocan):
  Señal día d (foto canónica del Scanner, posterior al cierre): momentum_score en el 10 % más bajo del Scanner ese día y
  otm_call_volume_z ≥ 2; valor líquido el día d (precio previo ≥ 5 $, ≥ 10 M$/día de media en 20 días, ≥ 60 días de
  historia; como en el estudio: los ilíquidos y céntimos se hunden y no son operables con opciones). Entrada: APERTURA de d+1. Salida: cierre de la sesión 20 (contando d+1).
  Exceso = retorno − media de los valores líquidos de EE. UU. del mismo decil de volatilidad y tercio de tamaño.
Promoción: ≥ 40 PROSPECTIVE cerrados con exceso medio > 0 y t ≥ 2.
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

from .spike_fade import load as load_massive, nw_t

VERSION = "REBOTE_CALLS_V1"
FREEZE = "2026-12-03"
H = 20
LEDGER = os.path.join("ledger", "rebote_calls.csv")


def signals_call_fade(eod: pd.DataFrame) -> pd.DataFrame:
    """CALL_FADE_V1 (congelado 03/12/2026, research/combinatoria_20261203): volumen de calls OTM hundido
    (otm_call_volume_z ≤ −2) → el valor va peor a 20 sesiones. Estudio (universo TMAD, valores líquidos): −0,8 % en
    descubrimiento (22/07–25/09) y −2,2 % en confirmación (28/09–22/10), negativo en 3 de 4 meses. Lectura BAJISTA."""
    e = eod[["ticker", "trade_date", "momentum_score", "otm_call_volume_z", "current_price"]].copy()
    for c in ("momentum_score", "otm_call_volume_z", "current_price"):
        e[c] = pd.to_numeric(e[c], errors="coerce")
    e = e.drop_duplicates(["ticker", "trade_date"])
    return e[e.otm_call_volume_z <= -2].copy()


def signals(eod: pd.DataFrame) -> pd.DataFrame:
    e = eod[["ticker", "trade_date", "momentum_score", "otm_call_volume_z", "current_price"]].copy()
    for c in ("momentum_score", "otm_call_volume_z", "current_price"):
        e[c] = pd.to_numeric(e[c], errors="coerce")
    e = e.drop_duplicates(["ticker", "trade_date"])
    e["mom_q"] = e.groupby("trade_date").momentum_score.rank(pct=True)
    return e[(e.mom_q <= 0.10) & (e.otm_call_volume_z >= 2)].copy()


def evaluate(S: pd.DataFrame, m: pd.DataFrame, version: str = VERSION) -> pd.DataFrame:
    P = {k: m.pivot(index="date", columns="ticker", values=k).sort_index().astype("float32") for k in ("o", "c", "v")}
    O, C, V = P["o"], P["c"], P["v"]
    sig = np.log(C).diff().rolling(60, min_periods=60).std().shift(1)
    dv = (C * V).rolling(20, min_periods=20).mean().shift(1)
    liq = (C.shift(1) >= 5) & (dv >= 10e6) & sig.notna()
    key = sig.where(liq).rank(axis=1, pct=True).mul(10).clip(upper=9.999).apply(np.floor) * 3 + \
        dv.where(liq).rank(axis=1, pct=True).mul(3).clip(upper=2.999).apply(np.floor)
    dates = list(C.index); di = {d: i for i, d in enumerate(dates)}
    R = (C.shift(-(H - 1)) / O - 1)
    rows = []
    for r in S.itertuples():
        d = r.trade_date
        nxt = [x for x in dates if x > d]
        row = dict(version=version, date=d, ticker=r.ticker, momentum=r.momentum_score, call_z=r.otm_call_volume_z,
                   scanner_price=r.current_price, mode="PROSPECTIVE" if d > FREEZE else "HISTORICAL", status="PENDIENTE",
                   entry=np.nan, ret20=np.nan, excess20=np.nan)
        known = d in liq.index
        liquid = bool(known and r.ticker in liq.columns and liq.at[d, r.ticker])
        row["liquid"] = liquid if known else np.nan
        if known and not liquid:
            row["status"] = "EXCLUIDO"
        elif not known:
            row["status"] = "PENDIENTE"
        elif nxt and r.ticker in C:
            d1 = nxt[0]; i1 = di[d1]
            row["entry"] = float(O.at[d1, r.ticker]) if np.isfinite(O.at[d1, r.ticker]) else np.nan
            row["status"] = "ABIERTO"
            if i1 + H - 1 < len(dates) and np.isfinite(row["entry"]):
                ret = float(R.at[d1, r.ticker]); k = key.at[d, r.ticker] if d in key.index else np.nan
                if np.isfinite(ret):
                    peers = (key.loc[d1] == k) & liq.loc[d1] if np.isfinite(k) else liq.loc[d1]
                    ref = R.loc[d1][peers].clip(-0.8, 3).mean()
                    row.update(status="CERRADO", ret20=ret, excess20=float(np.clip(ret, -0.8, 3) - ref))
            else:
                last = C[r.ticker].dropna()
                row["ret_now"] = float(last.iloc[-1] / row["entry"] - 1) if len(last) and np.isfinite(row["entry"]) else np.nan
        rows.append(row)
    return pd.DataFrame(rows).sort_values("date")


def run(eod: pd.DataFrame, mdir: str, out_dir: str = "out") -> None:
    S = signals(eod)
    m = load_massive(mdir)
    R = evaluate(S, m) if len(S) and not m.empty else pd.DataFrame()
    if not R.empty:
        R = R[R.status != "EXCLUIDO"]
    os.makedirs("ledger", exist_ok=True); os.makedirs(out_dir, exist_ok=True)
    if R.empty:
        print(f"{VERSION}: sin datos"); return
    R.to_csv(LEDGER, index=False)
    last = eod.trade_date.max(); t = R[R.date == last].sort_values("momentum")
    if last > m.date.max():
        note = f"(liquidez sin comprobar: Massive llega hasta {m.date.max()})"
    else:
        note = ""
    md = [f"# {VERSION} — valores hundidos con CALL SURGE, señal {last} (PAPEL, lectura ALCISTA a 20 sesiones)", "",
          f"Momentum en el 10 % más bajo del Scanner, call z ≥ 2, valor líquido. Entrada en la apertura siguiente. Pago asimétrico: pocos rebotes grandes. {note}", "",
          "| Ticker | Precio Scanner | Momentum | Call z |", "|---|---:|---:|---:|"]
    md += [f"| {r.ticker} | {r.scanner_price:.2f} | {r.momentum:.1f} | {r.call_z:.1f} |" for r in t.itertuples()] or ["| — | | | |"]
    op = R[R.status == "ABIERTO"].sort_values("date", ascending=False)
    md += ["", f"Abiertos: {len(op)} (15 más recientes)", "", "| Señal | Ticker | Entrada | Ahora |", "|---|---|---:|---:|"]
    md += [f"| {r.date} | {r.ticker} | {r.entry:.2f} | {r.ret_now*100:+.1f} % |" for r in op.head(15).itertuples()
           if np.isfinite(getattr(r, "ret_now", np.nan))] or ["| — | | | |"]
    sb = [f"## Marcador {VERSION} (papel; éxito = exceso > 0)", "",
          "| Modo | Cerrados | Exceso medio 20 ses. | t | Mediana | Aciertos | Abiertos |", "|---|---:|---:|---:|---:|---:|---:|"]
    for mode in ("PROSPECTIVE", "HISTORICAL"):
        c = R[(R["mode"] == mode) & (R.status == "CERRADO")]
        op_n = int(((R["mode"] == mode) & (R.status == "ABIERTO")).sum())
        if len(c):
            w = c.assign(wk=pd.to_datetime(c.date).dt.to_period("W")).groupby("wk").excess20.mean()
            sb.append(f"| {mode} | {len(c)} | {c.excess20.mean()*100:+.2f} % | {nw_t(w.values, 4):+.1f} | "
                      f"{c.excess20.median()*100:+.2f} % | {(c.excess20 > 0).mean()*100:.0f} % | {op_n} |")
        else:
            sb.append(f"| {mode} | 0 | — | — | — | — | {op_n} |")
    sb += ["", "Promoción: ≥ 40 PROSPECTIVE cerrados con exceso medio > 0 y t ≥ 2."]
    # CALL_FADE_V1 (bajista)
    F = evaluate(signals_call_fade(eod), m, version="CALL_FADE_V1")
    F = F[F.status != "EXCLUIDO"]
    F.to_csv(os.path.join("ledger", "call_fade.csv"), index=False)
    tf = F[F.date == last]
    md += ["", "---", "", f"# CALL_FADE_V1 — interés por las calls hundido (call z ≤ −2), señal {last} (PAPEL, lectura BAJISTA a 20 sesiones)", "",
           f"{len(tf)} valores hoy. Uso práctico: no comprar calls en ellos. Lista completa en ledger/call_fade.csv. {note}"]
    sb += ["", "## Marcador CALL_FADE_V1 (papel; éxito = exceso < 0)", "",
           "| Modo | Cerrados | Exceso medio 20 ses. | t | Mediana | Aciertos | Abiertos |", "|---|---:|---:|---:|---:|---:|---:|"]
    for mode in ("PROSPECTIVE", "HISTORICAL"):
        c = F[(F["mode"] == mode) & (F.status == "CERRADO")]
        op_n = int(((F["mode"] == mode) & (F.status == "ABIERTO")).sum())
        if len(c):
            w = c.assign(wk=pd.to_datetime(c.date).dt.to_period("W")).groupby("wk").excess20.mean()
            sb.append(f"| {mode} | {len(c)} | {c.excess20.mean()*100:+.2f} % | {nw_t(w.values, 4):+.1f} | "
                      f"{c.excess20.median()*100:+.2f} % | {(c.excess20 < 0).mean()*100:.0f} % | {op_n} |")
        else:
            sb.append(f"| {mode} | 0 | — | — | — | — | {op_n} |")
    sb += ["", "Promoción: ≥ 200 PROSPECTIVE cerrados (señal frecuente) con exceso medio < 0 y t ≤ −2."]
    open(os.path.join(out_dir, "rebote_calls.md"), "w", encoding="utf-8-sig").write("\n".join(md))
    open(os.path.join(out_dir, "rebote_calls_scoreboard.md"), "w", encoding="utf-8-sig").write("\n".join(sb))
    print(f"{VERSION}: {len(R)} señales, {len(t)} el {last} | CALL_FADE_V1: {len(F)} señales, {len(tf)} el {last}")
