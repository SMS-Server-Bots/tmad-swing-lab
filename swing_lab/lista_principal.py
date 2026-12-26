"""LISTA PRINCIPAL EOD (papel, desde el 10/12/2026): una sola lista con las situaciones que tienen evidencia.

No elige nada nuevo: reúne las señales del día de las reglas en papel que tienen respaldo en los estudios y las ordena
con su plazo y su regla de salida. Ninguna selección ni registro de esas reglas cambia.
  - MOMENTUM_REGIMEN_V1 (alcista): solo con el mercado alcista tranquilo. Salida: mientras el régimen siga encendido
    (idea de Raul «válido hasta que cambie la situación»; estudio 10/12: +6,2 % por operación frente a +4,2 % a plazo
    fijo, pero todo de 2025). Se mide en papel con las dos salidas.
  - REBOTE_CALLS_V1 (alcista), 20 sesiones.
  - SOBREEXT_JOVEN_V1 y FALLO_REPETIDO_JOVEN_V1 (bajistas), 20 sesiones; primero los que tienen dilución previa.
    Salir por precio los estropea (estudio 10/12), así que el plazo es fijo.
  - CALL_FADE_V1: no comprar calls en esos valores.
  - MOVE_TREND_V1 queda como anexo (sin ventaja en 18 meses) con la marca «largo fuera de mercado tranquilo: evitar»
    (−2,6 % a 7 sesiones, t −2,3).
Se cuelga del paso REBOTE (el último): antepone su sección a la del TOP10 (la primera de ULTIMA_LISTA) y añade su
marcador al de REBOTE, sin tocar el .ps1."""
from __future__ import annotations

import glob
import os

import numpy as np
import pandas as pd

VERSION = "LISTA_PRINCIPAL_V1"
FREEZE = "2026-12-09"           # señales posteriores = PROSPECTIVE
CAP = 60                        # tope de sesiones para la salida por régimen
INI, FIN = "<!-- LISTA_PRINCIPAL -->", "<!-- /LISTA_PRINCIPAL -->"
L = "ledger"

REGLAS = [  # fichero, nombre, lectura (+1 alcista / −1 bajista), salida, evidencia
    ("momentum_regimen.csv", "MOMENTUM_REGIMEN", +1, "mientras el régimen siga encendido",
     "+2,4 % a 20 ses. en 2 años; con salida por régimen +6,2 %/op. (casi todo 2025)"),
    ("rebote_calls.csv", "REBOTE_CALLS", +1, "20 sesiones", "pista sin confirmar: +1,5 % a 20 ses. (t 2,3) con el dato definitivo; esta versión usa la foto del día anterior"),
    ("sobreext_joven.csv", "SOBREEXT_JOVEN", -1, "20 sesiones",
     "−14 % a 20 ses.; con dilución previa −26 % (casi todo fuera del universo con opciones)"),
    ("fallo_repetido_joven.csv", "FALLO_REPETIDO_JOVEN", -1, "20 sesiones", "−18 % a 20 ses.; con dilución previa −33 %"),
]


def _read(fn: str) -> pd.DataFrame:
    p = os.path.join(L, fn)
    try:
        return pd.read_csv(p) if os.path.exists(p) else pd.DataFrame()
    except Exception:
        return pd.DataFrame()


def _massive(mdir: str) -> pd.DataFrame:
    files = sorted(glob.glob(os.path.join(mdir, "grouped_daily_*.csv.gz")))[-17:]
    if not files:
        return pd.DataFrame()
    m = pd.concat([pd.read_csv(f, dtype={"ticker": str}, usecols=["date", "ticker", "o", "h", "l", "c", "v"]) for f in files])
    return m.drop_duplicates(["date", "ticker"], keep="last")


def regimen(C: pd.DataFrame) -> pd.Series:
    """Mercado alcista tranquilo: SPY sobre su media de 50 y volatilidad de 20 días bajo su mediana de 250."""
    s = C["SPY"].dropna()
    r = np.log(s).diff(); v20 = r.rolling(20).std(); med = v20.rolling(250, min_periods=120).median()
    return ((s > s.rolling(50).mean()) & (v20 < med)).reindex(C.index).fillna(False)


def salida_regimen(D: pd.DataFrame, C: pd.DataFrame, calma: pd.Series) -> pd.DataFrame:
    """Para cada señal de momentum: resultado desde el cierre de la señal hasta el cierre del primer día con el régimen
    apagado (o 60 sesiones). Abierta si el régimen sigue encendido."""
    dates = list(C.index); pos = {d: i for i, d in enumerate(dates)}
    out = []
    for r in D.itertuples():
        if r.date not in pos or r.ticker not in C.columns:
            continue
        i = pos[r.date]; c0 = C.at[r.date, r.ticker]
        if not np.isfinite(c0):
            continue
        j_exit = None
        for j in range(i + 1, min(i + CAP, len(dates) - 1) + 1):
            if not calma.iloc[j]:
                j_exit = j; break
        if j_exit is None and i + CAP <= len(dates) - 1:
            j_exit = i + CAP
        if j_exit is None:
            cx = C[r.ticker].iloc[-1]
            out.append(dict(date=r.date, ticker=r.ticker, mode=r.mode, estado="ABIERTA", ret_reg=cx / c0 - 1 if np.isfinite(cx) else np.nan,
                            ses=len(dates) - 1 - i))
        else:
            cx = C[r.ticker].iloc[j_exit]
            out.append(dict(date=r.date, ticker=r.ticker, mode=r.mode, estado="CERRADA", ret_reg=cx / c0 - 1 if np.isfinite(cx) else np.nan,
                            ses=j_exit - i))
    return pd.DataFrame(out)


def _pct(x) -> str:
    try:
        x = float(x)
    except (TypeError, ValueError):
        return "—"
    return "—" if not np.isfinite(x) else f"{x*100:+.1f} %"


def build(mdir: str) -> tuple[str, str]:
    m = _massive(mdir)
    if m.empty:
        return "", ""
    C = m.pivot(index="date", columns="ticker", values="c").sort_index()
    H = m.pivot(index="date", columns="ticker", values="h").reindex(C.index)
    Lo = m.pivot(index="date", columns="ticker", values="l").reindex(C.index)
    atr = ((H - Lo) / C * 100).rolling(10, min_periods=5).mean()
    calma = regimen(C)
    last = C.index[-1]
    spy, s20, s50 = C["SPY"].iloc[-1], C["SPY"].rolling(20).mean().iloc[-1], C["SPY"].rolling(50).mean().iloc[-1]
    on = bool(calma.iloc[-1])
    mv = _read("movers_tracking.csv")
    p5 = mv[mv.date == mv.date.max()].set_index("ticker").p_touch5 if not mv.empty else pd.Series(dtype=float)

    rows, abiertos, sb_rows = [], [], []
    for fn, name, sgn, salida, evid in REGLAS:
        D = _read(fn)
        if D.empty:
            continue
        D["date"] = D["date"].astype(str)
        hoy = D[D.date == last]
        for r in hoy.itertuples():
            dil = getattr(r, "dilucion_90d", None)
            why = ""
            if isinstance(dil, str) and dil:
                why = f"dilución: {dil}" + (f" ({r.dilucion_tipo})" if isinstance(getattr(r, "dilucion_tipo", None), str) else "")
            a = atr.at[last, r.ticker] if r.ticker in atr.columns else np.nan
            px = getattr(r, "close", None)
            if px is None or not np.isfinite(pd.to_numeric(px, errors="coerce")):
                px = C.at[last, r.ticker] if r.ticker in C.columns else np.nan
            rows.append(dict(t=r.ticker, lect="ALCISTA" if sgn > 0 else "BAJISTA", sit=name, why=why, close=float(px),
                             atr=a, p5=p5.get(r.ticker, np.nan), salida=salida, evid=evid,
                             orden=(0 if dil == "sí" else 1, -sgn)))
        op = D[D.status.astype(str).eq("ABIERTO")] if "status" in D.columns else pd.DataFrame()
        for r in op.itertuples():
            abiertos.append(dict(date=r.date, t=r.ticker, sit=name, lect=sgn, ahora=pd.to_numeric(getattr(r, "ret_now", np.nan), errors="coerce")))
        cl = D[D.status.astype(str).eq("CERRADO")] if "status" in D.columns else pd.DataFrame()
        if not cl.empty and "excess20" in cl.columns:
            cl = cl.assign(fav=sgn * cl.excess20.astype(float), sit=name,
                           modo=np.where(cl.date > FREEZE, "PROSPECTIVE", "HISTORICAL"))
            sb_rows.append(cl[["date", "ticker", "sit", "modo", "fav"]])

    md = [INI, f"# LISTA PRINCIPAL EOD — señal {last} (PAPEL)", "",
          "Solo las situaciones con evidencia en los estudios, cada una con su plazo y su salida. **Sin ventaja demostrada "
          "en tiempo real todavía**: la decisión se toma a mediados de enero con el marcador. Detalle de cada regla más abajo.", "",
          f"Mercado: SPY {spy:.2f} ({'sobre' if spy > s20 else 'bajo'} su media 20 {s20:.2f}; {'sobre' if spy > s50 else 'bajo'} su media 50 {s50:.2f}). "
          f"Régimen alcista tranquilo: **{'ENCENDIDO' if on else 'APAGADO'}**" + ("" if on else " → no hay largos de momentum."), ""]
    if rows:
        rows.sort(key=lambda d: d["orden"])
        md += ["| Ticker | Lectura | Situación | Detalle | Cierre | Recorrido diario (ATR 10 d) | P(±5 % en 5 ses.) | Salida | Evidencia |",
               "|---|---|---|---|---:|---:|---:|---|---|"]
        for d in rows:
            a_txt = "—" if not np.isfinite(d["atr"]) else "%.1f %%" % d["atr"]
            p_txt = "—" if not np.isfinite(d["p5"]) else "%.0f %%" % (d["p5"] * 100)
            c_txt = "—" if not np.isfinite(d["close"]) else "%.2f" % d["close"]
            md.append(f"| {d['t']} | {d['lect']} | {d['sit']} | {d['why'] or '—'} | {c_txt} | {a_txt} | {p_txt} | {d['salida']} | {d['evid']} |")
        md.append("")
        md.append("Stop orientativo solo de catástrofe: 3 × recorrido diario desde la entrada (un stop ajustado empeora estas reglas).")
    else:
        md.append("Hoy no hay ninguna situación con evidencia.")
    cf = _read("call_fade.csv")
    if not cf.empty:
        cf["date"] = cf["date"].astype(str)
        hoy = cf[cf.date == last].ticker.tolist()
        if hoy:
            md += ["", f"**No comprar calls** (interés por las calls hundido, CALL_FADE; no se repitió en abr–jul): {', '.join(hoy)}."]
    if abiertos:
        A = pd.DataFrame(abiertos).sort_values("date", ascending=False)
        md += ["", f"Abiertas de estas situaciones: {len(A)} (las 15 más recientes; resultado a favor de la lectura)", "",
               "| Señal | Ticker | Situación | A favor |", "|---|---|---|---:|"]
        md += [f"| {r.date} | {r.t} | {r.sit} | {_pct(r.lect * r.ahora)} |" for r in A.head(15).itertuples()]
    # Anexo MOVE_TREND con la marca de régimen
    ms = _read("move_trend_signals.csv")
    if not ms.empty:
        ms["signal_date"] = ms["signal_date"].astype(str)
        hoy = ms[ms.signal_date == ms.signal_date.max()]
        if len(hoy):
            lado = hoy.side.iloc[0]
            nota = ("largos con el régimen APAGADO: **evitar** (18 meses: −2,6 % a 7 sesiones, t −2,3)"
                    if lado == "LONG" and not on else "sin marca hoy")
            md += ["", f"Anexo MOVE_TREND_V1 ({len(hoy)} órdenes {lado}, sin ventaja en 18 meses): {nota}."]
    md.append(FIN)

    # Marcador
    sb = [f"## Marcador {VERSION} (papel; exceso a 20 sesiones a favor de la lectura; PROSPECTIVE = señales después del {FREEZE})", "",
          "| Situación | Modo | Cerradas | Media | Mediana | Aciertos |", "|---|---|---:|---:|---:|---:|"]
    if sb_rows:
        S = pd.concat(sb_rows)
        for (sit, modo), g in S.groupby(["sit", "modo"]):
            sb.append(f"| {sit} | {modo} | {len(g)} | {g.fav.mean()*100:+.1f} % | {g.fav.median()*100:+.1f} % | {(g.fav > 0).mean()*100:.0f} % |")
        for modo, g in S.groupby("modo"):
            sb.append(f"| **Todas** | {modo} | {len(g)} | {g.fav.mean()*100:+.1f} % | {g.fav.median()*100:+.1f} % | {(g.fav > 0).mean()*100:.0f} % |")
    D = _read("momentum_regimen.csv")
    if not D.empty:
        D["date"] = D["date"].astype(str)
        R = salida_regimen(D, C, calma)
        if not R.empty:
            R = R.merge(D[["date", "ticker", "ret20"]], on=["date", "ticker"], how="left")
            sb += ["", "### MOMENTUM_REGIMEN: salida cuando se apaga el régimen frente a plazo fijo de 20 sesiones (resultado absoluto)", "",
                   "| Modo | Cerradas | Salida por régimen | Sesiones (mediana) | Plazo fijo 20 (mismas) | Abiertas |", "|---|---:|---:|---:|---:|---:|"]
            for modo, g in R.groupby("mode"):
                c = g[g.estado == "CERRADA"]
                sb.append(f"| {modo} | {len(c)} | {_pct(c.ret_reg.mean())} | {c.ses.median() if len(c) else 0:.0f} | "
                          f"{_pct(c.ret20.astype(float).mean())} | {int((g.estado == 'ABIERTA').sum())} |")
    mt = _read("move_trend_trades.csv")
    if not mt.empty and "ret" in mt.columns:
        mt = mt[mt.ret.notna()].copy()
        mt["calma"] = mt.signal_date.astype(str).map(calma)
        if len(mt):
            sb += ["", "### MOVE_TREND_V1 según el régimen el día de la señal (marca: largos fuera de mercado tranquilo)", "",
                   "| Lado | Régimen | Cerradas | Media | Aciertos |", "|---|---|---:|---:|---:|"]
            for (side, cm), g in mt.groupby(["side", "calma"]):
                r = g.ret.astype(float)
                sb.append(f"| {side} | {'tranquilo' if cm else 'no tranquilo'} | {len(g)} | {r.mean()*100:+.2f} % | {(r > 0).mean()*100:.0f} % |")
    return "\n".join(md), "\n".join(sb)


def run(mdir: str, out_dir: str = "out") -> str:
    md, sb = build(mdir)
    if not md:
        return "LISTA_PRINCIPAL: sin datos de Massive"
    t10 = sorted(glob.glob(os.path.join(out_dir, "top10_20*.md")))
    if t10:
        p = t10[-1]
        with open(p, encoding="utf-8") as fh:
            txt = fh.read()
        if INI in txt and FIN in txt:      # quita la versión anterior (si el TOP10 no se regeneró)
            txt = txt[:txt.index(INI)] + txt[txt.index(FIN) + len(FIN):].lstrip("\n-\r ")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(md + "\n\n---\n\n" + txt)
    else:
        with open(os.path.join(out_dir, "rebote_calls.md"), "a", encoding="utf-8") as fh:
            fh.write("\n\n" + md)
    with open(os.path.join(out_dir, "rebote_calls_scoreboard.md"), "a", encoding="utf-8") as fh:
        fh.write("\n\n" + sb)
    return f"LISTA_PRINCIPAL: lista principal escrita ({'antes del TOP10' if t10 else 'al final de REBOTE'})"
