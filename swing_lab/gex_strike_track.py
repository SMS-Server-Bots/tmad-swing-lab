"""H3H4_V1 — acumulación extrema de GEX en un strike fuera de dinero (CONGELADO 02/12/2026; automatizado el 04/12).

Origen: research/surge_intradia_20261203 (gex_strike.py; caso CIBR 02/12). En 92 sesiones funcionaba AL REVÉS de la lectura
«smart money»: calls −1,0 % al cierre siguiente (t −2,4) y −2,3 % a 5 sesiones; puts +0,9 % y +2,0 %.
Reglas (no se tocan; un cambio = versión nueva):
  Datos: PRIMERA pasada GEX del día (09:30–16:00 Nueva York), por valor (precio ≥ 3 $): suma de |GEX| por strike y el
  strike ≥ 3 % fuera de dinero con mayor subida de GEX (calls) o mayor bajada (puts) frente a la pasada anterior.
  H3 (CALL): ese strike suma ≥ 50 % del |GEX| total → se espera exceso NEGATIVO al cierre siguiente y a 5 sesiones.
  H4 (PUT): ese strike resta ≥ 50 % del |GEX| total → se espera exceso POSITIVO.
  Entrada: precio de esa foto. Exceso = retorno − media de todos los valores de esa misma pasada (recortado −60 %/+150 %).
Revisión: ≥ 40 sesiones PROSPECTIVE con evento; éxito si t ≥ 2 en la dirección prevista (t semanal por día, Newey-West).
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

VERSION = "H3H4_V1"
FREEZE = "2026-12-02"          # sesiones posteriores = PROSPECTIVE
SHARE, MIN_PX = 0.50, 3.0
LEDGER = os.path.join("ledger", "h3h4.csv")


def nw_t(x: np.ndarray, lag: int) -> float:
    x = np.asarray(x, float); x = x[np.isfinite(x)]; n = len(x)
    if n < 3:
        return np.nan
    e = x - x.mean(); v = (e @ e) / n
    for k in range(1, min(lag, n - 1) + 1):
        v += 2 * (1 - k / (lag + 1)) * (e[k:] @ e[:-k]) / n
    return x.mean() / np.sqrt(v / n) if v > 0 else np.nan


def evaluate(gx: pd.DataFrame, px: pd.DataFrame) -> pd.DataFrame:
    g = gx.copy()
    for c in ("price", "tot_abs", "c_strike", "c_chg", "p_strike", "p_chg"):
        g[c] = pd.to_numeric(g[c], errors="coerce")
    g = g[(g.price >= MIN_PX) & (g.tot_abs > 0)].drop_duplicates(["ticker", "day"], keep="first").copy()
    g["c_share"] = g.c_chg / g.tot_abs
    g["p_share"] = -g.p_chg / g.tot_abs
    p = px[["ticker", "date", "close"]].dropna()
    cal = sorted(set(p.date) | set(g.day)); pos = {d: i for i, d in enumerate(cal)}
    close = p.drop_duplicates(["ticker", "date"], keep="last").set_index(["ticker", "date"]).close
    have = set(p.date)
    for k in (1, 5):
        tgt = {d: (cal[pos[d] + k] if pos[d] + k < len(cal) and cal[pos[d] + k] in have else None) for d in g.day.unique()}
        dd = g.day.map(tgt)
        r = np.array([close.get((t, d), np.nan) if d else np.nan for t, d in zip(g.ticker, dd)]) / g.price.values - 1
        g[f"r{k}"] = np.clip(r, -0.6, 1.5)
        g[f"x{k}"] = g[f"r{k}"] - g.groupby("day")[f"r{k}"].transform("mean")
    out = []
    for side, share, strike, sign in (("CALL", "c_share", "c_strike", -1), ("PUT", "p_share", "p_strike", 1)):
        e = g[g[share] >= SHARE].copy()
        out.append(pd.DataFrame({"version": VERSION, "side": side, "day": e.day, "ticker": e.ticker,
                                 "captured_at_utc": e.captured_at_utc, "entry": e.price, "strike": e[strike],
                                 "otm": e[strike] / e.price - 1, "share": e[share], "sign": sign,
                                 "x1": e.x1, "x5": e.x5, "fav1": sign * e.x1, "fav5": sign * e.x5}))
    E = pd.concat(out, ignore_index=True)
    E["mode"] = np.where(E.day > FREEZE, "PROSPECTIVE", "HISTORICAL")
    E["status"] = np.where(E.x5.notna(), "CERRADO", np.where(E.x1.notna(), "PARCIAL", "ABIERTO"))
    return E.sort_values(["day", "side", "share"], ascending=[True, True, False]).reset_index(drop=True)


def markdown(E: pd.DataFrame, last_day: str) -> tuple[str, str]:
    t = E[E.day == last_day]
    lines = [f"# {VERSION} — primera pasada GEX del {last_day} (PAPEL, lectura CONTRARIA)", "",
             "Un strike ≥ 3 % fuera de dinero suma (calls) o resta (puts) ≥ 50 % del |GEX| total del valor en la primera pasada "
             "del día. Estudio (92 sesiones): calls → el valor va PEOR (−1,0 % al día siguiente, −2,3 % a 5 sesiones); puts → "
             "MEJOR (+0,9 % y +2,0 %). Hipótesis congelada el 02/12; se mide frente a la media de la misma pasada.", "",
             "| Lado | Ticker | Precio | Strike | Fuera de dinero | Peso en el GEX | Lectura |", "|---|---|---:|---:|---:|---:|---|"]
    lines += [f"| {r.side} | {r.ticker} | {r.entry:.2f} | {r.strike:g} | {r.otm*100:+.1f} % | {r.share*100:.0f} % | "
              f"{'bajista' if r.side == 'CALL' else 'alcista'} |" for r in t.itertuples()] or ["| — | | | | | | |"]
    op = E[E.status != "CERRADO"].sort_values("day", ascending=False)
    lines += ["", f"Pendientes de cerrar: {len(op)} (los 15 más recientes; a favor = en la dirección contraria esperada)", "",
              "| Día | Lado | Ticker | A favor, 1 sesión |", "|---|---|---|---:|"]
    lines += [f"| {r.day} | {r.side} | {r.ticker} | {'—' if pd.isna(r.fav1) else f'{r.fav1*100:+.2f} %'} |"
              for r in op.head(15).itertuples()] or ["| — | | | |"]
    sb = [f"## Marcador {VERSION} (papel; a favor = calls bajan / puts suben frente a la pasada)", "",
          "| Modo | Lado | Sesiones con evento | Eventos | A favor 1 ses. | t | A favor 5 ses. | t | Aciertos 5 ses. |",
          "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for mode in ("PROSPECTIVE", "HISTORICAL"):
        for side in ("CALL", "PUT"):
            e = E[(E["mode"] == mode) & (E.side == side)]
            d1 = e.dropna(subset=["fav1"]).groupby("day").fav1.mean()
            d5 = e.dropna(subset=["fav5"]).groupby("day").fav5.mean()
            if len(d1):
                sb.append(f"| {mode} | {side} | {e.day.nunique()} | {len(e)} | {d1.mean()*100:+.2f} % | {nw_t(d1.values, 1):+.1f} | "
                          + (f"{d5.mean()*100:+.2f} % | {nw_t(d5.values, 5):+.1f} | {(e.fav5.dropna() > 0).mean()*100:.0f} % |"
                             if len(d5) else "— | — | — |"))
            else:
                sb.append(f"| {mode} | {side} | {e.day.nunique()} | {len(e)} | — | — | — | — | — |")
    sb += ["", "Revisión: ≥ 40 sesiones PROSPECTIVE con evento; éxito si t ≥ 2 a favor (dirección contraria a la lectura «smart money»)."]
    return "\n".join(lines), "\n".join(sb)


def run(gx: pd.DataFrame, px: pd.DataFrame, out_dir: str = "out") -> None:
    os.makedirs("ledger", exist_ok=True); os.makedirs(out_dir, exist_ok=True)
    if gx is None or gx.empty:
        print(f"{VERSION}: sin datos de la primera pasada GEX en la caché"); return
    E = evaluate(gx, px)
    E.to_csv(LEDGER, index=False)
    last_day = gx.day.max()
    md, sb = markdown(E, last_day)
    open(os.path.join(out_dir, "h3h4.md"), "w", encoding="utf-8-sig").write(md)
    open(os.path.join(out_dir, "h3h4_scoreboard.md"), "w", encoding="utf-8-sig").write(sb)
    print(f"{VERSION}: {len(E)} eventos ({int((E.day == last_day).sum())} el {last_day}); "
          f"PROSPECTIVE {int((E['mode'] == 'PROSPECTIVE').sum())}")
