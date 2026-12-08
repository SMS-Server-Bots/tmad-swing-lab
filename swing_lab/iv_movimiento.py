"""MOV_IV_V1 — ¿quién se va a mover MÁS de lo que pagan sus opciones? (congelado 08/12/2026; research/movimiento_implicito_20261208)

Estudio (16 sesiones, 931 valores, sin resultados): la volatilidad realizada de 20 días frente a la IV ATM a 30 días anticipa
la realizada de los 5 días siguientes frente a esa IV (correlación de rango +0,23 por sesión, t 7,3). Quintil alto: realizada
≈ 1,02 × IV (las opciones salen a precio justo o baratas); quintil bajo: 0,77 (caras). El GEX no ayuda.

Reglas (no se tocan; un cambio = versión nueva):
  Foto diaria del mapa de calor de opciones del bot (option_heatmap_snapshots, sesión S, calls y puts).
  IV30 = media call/put de la IV en los 2 strikes más cercanos al cierre de S, vencimiento de 20–45 días más cercano a 30.
  RV20 = desviación de los 20 últimos retornos diarios hasta S × √252 (Massive). Cociente previo = RV20 / IV30 → quintil del día.
  Resultado: RV5 = desviación de los 5 retornos siguientes × √252; cociente posterior = RV5 / IV30.
  Se excluyen del marcador los valores con resultados previsibles en los 7 días siguientes (fecha del año anterior + 364 ± 3,
  SEC 8-K 2.02) o publicados en esa ventana. Precio ≥ 3 $.
Revisión: ≥ 20 sesiones PROSPECTIVE; éxito si la correlación media es > 0 con t ≥ 2 y el quintil alto tiene mediana ≥ 1.
"""
from __future__ import annotations

import glob
import json
import os
import sqlite3
import zlib

import numpy as np
import pandas as pd

VERSION = "MOV_IV_V1"
FREEZE = "2026-12-03"            # sesiones posteriores = PROSPECTIVE
LEDGER = os.path.join("ledger", "iv_movimiento.csv")
SEED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "seed", "iv_movimiento_historico.csv")
COLS = ["S", "ticker", "price", "iv30", "ivc", "rv20", "ratio_pre"]


def _iv(blob: bytes, spot: float, lo: int, hi: int, target: int):
    d = pd.DataFrame(json.loads(zlib.decompress(blob)))
    d = d[(d.impliedVolatility > 0) & (d.dte >= lo) & (d.dte <= hi)]
    if not len(d):
        return np.nan
    dte = d.dte.iloc[(d.dte - target).abs().argmin()]
    d = d[d.dte == dte]
    return float(d.iloc[(d.strike - spot).abs().argsort()[:2]].impliedVolatility.mean())


def _mean(xs) -> float:
    xs = [x for x in xs if np.isfinite(x)]
    return float(sum(xs) / len(xs)) if xs else np.nan


def features_from_db(db_path: str, Cl: pd.DataFrame, sessions: set | None = None) -> pd.DataFrame:
    """Filas (S, ticker, IV30, IV corta, RV20, cociente previo) de una base de flujo (en vivo o semanal), solo lectura."""
    q = "select ticker, side, session_date, contracts_blob from option_heatmap_snapshots"
    snaps = {}
    last_err = None
    for uri in (f"file:{db_path}?mode=ro", f"file:{db_path}?mode=ro&immutable=1"):   # 2.º intento si el WAL no deja leer
        try:
            con = sqlite3.connect(uri, uri=True)
            try:
                for t, side, sd, blob in con.execute(q):
                    if sessions is not None and sd not in sessions:
                        continue
                    snaps[(t, sd, side)] = blob
            finally:
                con.close()
            last_err = None
            break
        except sqlite3.Error as ex:
            last_err = ex; snaps = {}
    if last_err is not None:
        raise last_err
    lr = np.log(Cl).diff()
    rv20 = lr.rolling(20).std() * np.sqrt(252)
    rows = []
    for (t, sd, side), blob in snaps.items():
        if side != "call" or (t, sd, "put") not in snaps or t not in Cl.columns or sd not in Cl.index:
            continue
        spot = Cl.at[sd, t]
        if not np.isfinite(spot) or spot < 3:
            continue
        try:
            iv30 = _mean([_iv(blob, spot, 20, 45, 30), _iv(snaps[(t, sd, "put")], spot, 20, 45, 30)])
            ivc = _mean([_iv(blob, spot, 0, 10, 0), _iv(snaps[(t, sd, "put")], spot, 0, 10, 0)])
        except Exception:
            continue
        if not np.isfinite(iv30):
            continue
        if iv30 > 5:
            iv30, ivc = iv30 / 100, ivc / 100
        if iv30 < 0.1:
            continue
        r = rv20.at[sd, t]
        if np.isfinite(r):
            rows.append(dict(S=sd, ticker=t, price=spot, iv30=iv30, ivc=ivc, rv20=r, ratio_pre=r / iv30))
    return pd.DataFrame(rows, columns=COLS)


def _earnings_dates(edgar_dir: str = "edgar") -> dict:
    parts = [p for p in (os.path.join(edgar_dir, "edgar_filings.csv.gz"), os.path.join(edgar_dir, "edgar_recientes.csv")) if os.path.exists(p)]
    if not parts:
        return {}
    f = pd.concat(pd.read_csv(p, dtype=str, usecols=["ticker", "form", "filing_date", "items"]) for p in parts)
    f = f[f.form.isin(["8-K", "8-K/A"]) & f["items"].fillna("").str.contains("2.02", regex=False)]
    d = pd.to_datetime(f.filing_date, errors="coerce")
    out = {}
    for t, x in zip(f.ticker, d):
        if pd.notna(x):
            out.setdefault(t, set()).update({x, x + pd.Timedelta(days=364)})
    return out


def evaluate(L: pd.DataFrame, Cl: pd.DataFrame, earn: dict) -> pd.DataFrame:
    L = L.copy()
    lr = np.log(Cl).diff(); cal = list(Cl.index); pos = {d: i for i, d in enumerate(cal)}
    rv5 = []
    for t, s in zip(L.ticker, L.S):
        i = pos.get(s)
        if i is None or i + 5 >= len(cal) or t not in lr.columns:
            rv5.append(np.nan); continue
        rv5.append(lr.iloc[i + 1:i + 6, lr.columns.get_loc(t)].std() * np.sqrt(252))
    L["rv5"] = rv5
    L["ratio_post"] = L.rv5 / L.iv30
    def near(t, s):
        s = pd.Timestamp(s)
        return any(s - pd.Timedelta(days=3) <= x <= s + pd.Timedelta(days=10) for x in earn.get(t, ()))
    L["resultados"] = [near(t, s) for t, s in zip(L.ticker, L.S)]
    L["q"] = L.groupby("S").ratio_pre.transform(lambda s: np.floor(s.rank(pct=True).mul(5).clip(upper=4.999)) + 1)
    L["mode"] = np.where(L.S > FREEZE, "PROSPECTIVE", "HISTORICAL")
    return L


def _nw_t(x, lag=4):
    x = np.asarray(x, float); x = x[np.isfinite(x)]; n = len(x)
    if n < 3:
        return np.nan
    e = x - x.mean(); v = e @ e / n
    for k in range(1, min(lag, n - 1) + 1):
        v += 2 * (1 - k / (lag + 1)) * (e[k:] @ e[:-k]) / n
    return x.mean() / np.sqrt(v / n) if v > 0 else np.nan


def markdown(L: pd.DataFrame) -> tuple[str, str]:
    last = L.S.max()
    t = L[(L.S == last) & ~L.resultados].sort_values("ratio_pre", ascending=False)
    lines = [f"# {VERSION} — sesión {last} (PAPEL, MOVIMIENTO frente a lo que pagan sus opciones)", "",
             "Valores que vienen moviéndose más de lo que dice su IV a 30 días (quintil alto de volatilidad realizada 20 d / IV). "
             "Estudio: en los 5 días siguientes se mueven ≈ 1,02 × su IV (opciones a precio justo); el quintil bajo, 0,77 × (caras). "
             "Sin resultados en la ventana.", "",
             "| Ticker | Precio | IV 30 d | Realizada 20 d | Cociente | IV corta / IV 30 d |", "|---|---:|---:|---:|---:|---:|"]
    lines += [f"| {r.ticker} | {r.price:.2f} | {r.iv30*100:.0f} % | {r.rv20*100:.0f} % | {r.ratio_pre:.2f} | "
              f"{'—' if not np.isfinite(r.ivc) else f'{r.ivc / r.iv30:.2f}'} |" for r in t.head(15).itertuples()] or ["| — | | | | | |"]
    sb = [f"## Marcador {VERSION} (papel; realizada 5 d / IV 30 d, sin resultados)", "",
          "| Modo | Sesiones | Correlación media (t) | Q5 mediana | Q1 mediana | Q5 > 1 | Q1 > 1 |", "|---|---:|---:|---:|---:|---:|---:|"]
    for mode in ("PROSPECTIVE", "HISTORICAL"):
        x = L[(L["mode"] == mode) & ~L.resultados].dropna(subset=["ratio_post"])
        if not len(x):
            sb.append(f"| {mode} | 0 | — | — | — | — | — |"); continue
        ic = x.groupby("S").apply(lambda d: d.ratio_pre.rank().corr(d.ratio_post.rank()) if len(d) > 30 else np.nan).dropna()
        q5, q1 = x[x.q == 5].ratio_post, x[x.q == 1].ratio_post
        sb.append(f"| {mode} | {x.S.nunique()} | {ic.mean():+.3f} ({_nw_t(ic.values):+.1f}) | {q5.median():.2f} | {q1.median():.2f} | "
                  f"{(q5 > 1).mean()*100:.0f} % | {(q1 > 1).mean()*100:.0f} % |")
    sb += ["", "Revisión: ≥ 20 sesiones PROSPECTIVE; éxito si la correlación media es > 0 con t ≥ 2 y Q5 tiene mediana ≥ 1."]
    return "\n".join(lines), "\n".join(sb)


def run(data_root: str | None, mdir: str, out_dir: str = "out") -> tuple[str, str]:
    from .spike_fade import load as load_massive
    os.makedirs("ledger", exist_ok=True)
    m = load_massive(mdir)
    Cl = m.pivot(index="date", columns="ticker", values="c").sort_index()
    old = pd.read_csv(LEDGER, dtype={"S": str}) [COLS] if os.path.exists(LEDGER) else pd.DataFrame(columns=COLS)
    live = os.path.join(data_root, "data_bot", "db", "live", "tmad_flow_live.db") if data_root else None
    if live and os.path.exists(live):
        new = features_from_db(live, Cl)
        new = new[~new.set_index(["S", "ticker"]).index.isin(old.set_index(["S", "ticker"]).index)]
        old = pd.concat([old, new], ignore_index=True)
        print(f"{VERSION}: {len(new)} filas nuevas del mapa de calor en vivo")
    else:
        print(f"{VERSION}: no encuentro la base de flujo en vivo ({live})")
    old.to_csv(LEDGER, index=False)
    seed = pd.read_csv(SEED, dtype={"S": str})[COLS] if os.path.exists(SEED) else pd.DataFrame(columns=COLS)
    L = pd.concat([seed[~seed.S.isin(set(old.S))], old], ignore_index=True)
    if not len(L):
        return "", ""
    L = evaluate(L, Cl, _earnings_dates())
    L.to_csv(os.path.join("ledger", "iv_movimiento_evaluado.csv"), index=False)
    md, sb = markdown(L)
    print(f"{VERSION}: {len(L)} valor-sesiones ({L.S.nunique()} sesiones; última {L.S.max()})")
    return md, sb
