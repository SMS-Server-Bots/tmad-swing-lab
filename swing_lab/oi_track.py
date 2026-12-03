"""OI_NUEVO_V1 — seguimiento en papel del OI nuevo concentrado en un strike fuera de dinero (CONGELADO 03/12/2026).

Origen: research/oi_nuevo_20261203. Caso CIBR: OI de calls en 110 de 1.217 a 6.038 en dos días antes del CALL SURGE.
Reglas (no se tocan; un cambio = versión nueva con contador desde cero):
  Datos: OI por strike de la 1ª foto GEX de cada valor y día (refleja lo abierto el día anterior).
  Evento CALL: strike ≥ 2 % sobre el precio, ΔOI de calls ≥ 500 contratos y ≥ 10 % del OI total de calls del valor
  (del día anterior). PUT: igual con puts y strike ≥ 2 % por debajo. Precio ≥ 3 $. Uno por valor, día y lado (el mayor).
  Entrada: precio de esa foto. Dirección: CALL al alza, PUT a la baja (pensado para opciones a ~3 meses).
  Día +3: se marca si el precio va en contra y si el OI del strike se mantiene (≥ el del evento).
  Resultado a 20 cierres: «se mueve a favor» si el máximo a favor supera 1σ de 20 días del propio valor
  (σ diaria de los 20 días previos × √20). Base = misma medida para todos los valores ese día.
Hipótesis principal (de Raul): «precio en contra y OI mantenido al día +3» se mueve más que la base y que «OI bajó».
Revisión: ≥ 40 eventos PROSPECTIVE cerrados en el grupo.
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

VERSION = "OI_NUEVO_V1"
FREEZE = "2026-12-02"          # eventos posteriores = PROSPECTIVE
H, OTM, MIN_NEW, MIN_SHARE, MIN_PX = 20, 0.02, 500, 0.10, 3.0
LEDGER = os.path.join("ledger", "oi_events.csv")


def events(lv: pd.DataFrame) -> pd.DataFrame:
    lv = lv.copy()
    for c in ("current_price", "strike", "call_oi", "put_oi"):
        lv[c] = pd.to_numeric(lv[c], errors="coerce")
    lv = lv.drop_duplicates(["ticker", "day", "strike"], keep="last")
    days = sorted(lv.day.unique())
    nxt = {d: days[i + 1] for i, d in enumerate(days[:-1])}
    prev = lv[["ticker", "day", "strike", "call_oi", "put_oi"]].rename(columns={"call_oi": "c0", "put_oi": "p0"})
    prev["day"] = prev.day.map(nxt)
    m = lv.merge(prev.dropna(subset=["day"]), on=["ticker", "day", "strike"], how="left")
    m["dc"], m["dp"] = m.call_oi - m.c0, m.put_oi - m.p0
    tot = m.groupby(["ticker", "day"]).agg(tc0=("c0", "sum"), tp0=("p0", "sum"), price=("current_price", "first"))
    m = m.join(tot, on=["ticker", "day"])
    m["otm"] = m.strike / m.price - 1
    out = []
    for side, dcol, base, oicol, mask in (("CALL", "dc", "tc0", "call_oi", m.otm >= OTM),
                                          ("PUT", "dp", "tp0", "put_oi", m.otm <= -OTM)):
        e = m[mask & (m[dcol] >= MIN_NEW) & (m[dcol] >= MIN_SHARE * m[base]) & (m.price >= MIN_PX)].copy()
        e["new_share"] = e[dcol] / e[base]
        e = e.sort_values("new_share").groupby(["ticker", "day"]).tail(1)
        out.append(pd.DataFrame({"side": side, "ticker": e.ticker, "day": e.day, "strike": e.strike, "otm": e.otm,
                                 "entry": e.price, "new_oi": e[dcol], "new_share": e.new_share, "oi0": e[oicol]}))
    E = pd.concat(out, ignore_index=True)
    E["mode"] = np.where(E.day > FREEZE, "PROSPECTIVE", "HISTORICAL")
    E["version"] = VERSION
    return E.sort_values(["day", "side", "new_share"], ascending=[True, True, False]).reset_index(drop=True), m


def evaluate(E: pd.DataFrame, m: pd.DataFrame, px: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    px = px[["ticker", "date", "close"]].dropna()
    cal = sorted(px.date.unique()); pos = {d: i for i, d in enumerate(cal)}
    W = px.pivot(index="date", columns="ticker", values="close").reindex(cal)
    sig = np.log(W).diff().rolling(20, min_periods=10).std().shift(1)
    oi_days = sorted(m.day.unique()); opos = {d: i for i, d in enumerate(oi_days)}
    OI = m.set_index(["ticker", "day", "strike"])[["call_oi", "put_oi"]]
    rows = []
    for r in E.itertuples():
        sgn, oc = (1, "call_oi") if r.side == "CALL" else (-1, "put_oi")
        d = dict(day3_against=np.nan, day3_oi_held=np.nan, group="", day3=None, moved=np.nan, mfe_sigma=np.nan,
                 final_sigma=np.nan, status="ABIERTO", moved_d3=np.nan)
        i, tk = pos.get(r.day), r.ticker
        if i is not None and tk in W:
            j = opos.get(r.day)
            if i + 3 < len(cal) and j is not None and j + 3 < len(oi_days):
                p3 = W[tk].iloc[i + 3]
                oi3 = OI[oc].get((tk, oi_days[j + 3], r.strike), np.nan)
                if np.isfinite(p3) and np.isfinite(oi3):
                    ag, hd = bool(sgn * (p3 / r.entry - 1) < 0), bool(oi3 >= r.oi0)
                    d.update(day3_against=ag, day3_oi_held=hd, day3=cal[i + 3],
                             group=("EN CONTRA + OI MANTENIDO" if ag and hd else "EN CONTRA + OI BAJÓ" if ag
                                    else "A FAVOR + OI MANTENIDO" if hd else "A FAVOR + OI BAJÓ"))
            if i + H < len(cal):
                path = W[tk].iloc[i:i + H + 1].values / r.entry - 1
                s = sig[tk].iloc[i] * np.sqrt(H)
                if np.isfinite(s) and s > 0 and np.isfinite(path).all():
                    fav = np.max(sgn * path)
                    d.update(moved=bool(fav >= s), mfe_sigma=fav / s, final_sigma=sgn * path[-1] / s,
                             status="SE MOVIÓ" if fav >= s else "NO SE MOVIÓ")
                    # Desde el día +3 (cuando ya se sabe el grupo): 17 cierres, σ de ese día × √17
                    if d["day3"] is not None:
                        p3 = W[tk].iloc[i + 3]; path3 = W[tk].iloc[i + 3:i + H + 1].values / p3 - 1
                        s3 = sig[tk].iloc[i + 3] * np.sqrt(H - 3)
                        if np.isfinite(s3) and s3 > 0 and np.isfinite(path3).all():
                            d["moved_d3"] = bool(np.max(sgn * path3) >= s3)
        rows.append(d)
    R = pd.concat([E.reset_index(drop=True), pd.DataFrame(rows)], axis=1)
    # Base del día: todos los valores, misma medida, desde el cierre del día
    def base(i, h):
        path = W.iloc[i:i + h + 1] / W.iloc[i] - 1
        s = sig.iloc[i] * np.sqrt(h)
        ok = (W.iloc[i] >= MIN_PX) & s.gt(0) & path.notna().all()
        return (path.max()[ok] >= s[ok]).mean(), ((-path).max()[ok] >= s[ok]).mean()
    B = []
    for d in sorted(set(E.day) | set(R.day3.dropna())):
        i = pos.get(d)
        if i is None or i + H >= len(cal):
            continue
        bc, bp = base(i, H)
        b3 = base(i, H - 3) if i + H - 3 < len(cal) else (np.nan, np.nan)
        B.append({"day": d, "base_call": bc, "base_put": bp, "base3_call": b3[0], "base3_put": b3[1]})
    return R, pd.DataFrame(B)


def markdown(R: pd.DataFrame, B: pd.DataFrame) -> tuple[str, str]:
    last = R.day.max()
    t = R[R.day == last]
    lines = [f"# {VERSION} — OI nuevo concentrado, señal {last} (PAPEL)", "",
             "Contratos nuevos (≥ 500 y ≥ 10 % del OI del lado) en un strike ≥ 2 % fuera de dinero, vistos en la 1ª foto del día.",
             "Dirección: CALL al alza, PUT a la baja. Se vigila el día +3 (¿precio en contra con el OI aguantando?).", ""]
    for side in ("CALL", "PUT"):
        x = t[t.side == side].head(15)
        lines += [f"## {side} ({len(t[t.side == side])})", "", "| Ticker | Precio | Strike | OTM | OI nuevo | % del OI |",
                  "|---|---:|---:|---:|---:|---:|"]
        lines += [f"| {r.ticker} | {r.entry:.2f} | {r.strike:g} | {r.otm*100:+.1f} % | {r.new_oi:,.0f} | {r.new_share*100:.0f} % |"
                  for r in x.itertuples()] or ["| — | | | | | |"]
        lines.append("")
    w = R[(R.group == "EN CONTRA + OI MANTENIDO") & (R.status == "ABIERTO")].sort_values("day", ascending=False).head(20)
    lines += ["## Vigilar: día +3 con el precio en contra y el OI aguantando (abiertos)", "",
              "| Señal | Lado | Ticker | Strike | Entrada |", "|---|---|---|---:|---:|"]
    lines += [f"| {r.day} | {r.side} | {r.ticker} | {r.strike:g} | {r.entry:.2f} |" for r in w.itertuples()] or ["| — | | | | |"]
    md = "\n".join(lines)

    C = R[R.status != "ABIERTO"].merge(B[["day", "base_call", "base_put"]], on="day", how="left")
    C["base"] = np.where(C.side == "CALL", C.base_call, C.base_put)
    B3 = B.rename(columns={"day": "day3"})[["day3", "base3_call", "base3_put"]]
    C = C.merge(B3, on="day3", how="left")
    C["base3"] = np.where(C.side == "CALL", C.base3_call, C.base3_put)
    sb = [f"## Marcador {VERSION} (papel)", "",
          "«Se mueve» = en 20 cierres llega a favor al menos 1σ de 20 días del propio valor. Base = todos los valores ese día.",
          "«Desde día +3» = misma medida desde el cierre del día +3 (17 cierres), que es cuando se conoce el grupo.", "",
          "| Modo | Lado | Grupo día +3 | Cerrados | Se mueve | Base | Desde día +3 | Base día +3 | Abiertos |",
          "|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for mode in ("PROSPECTIVE", "HISTORICAL"):
        for side in ("CALL", "PUT"):
            for g in ("TODOS", "EN CONTRA + OI MANTENIDO", "EN CONTRA + OI BAJÓ", "A FAVOR + OI MANTENIDO"):
                sel = (R["mode"] == mode) & (R.side == side) & ((R.group == g) if g != "TODOS" else True)
                c = C[(C["mode"] == mode) & (C.side == side) & ((C.group == g) if g != "TODOS" else True)]
                op = int((sel & (R.status == "ABIERTO")).sum())
                mv = f"{c.moved.astype(float).mean()*100:.0f} %" if len(c) else "—"
                bs = f"{c.base.mean()*100:.0f} %" if len(c) and c.base.notna().any() else "—"
                c3 = c.dropna(subset=["moved_d3"])
                m3 = f"{c3.moved_d3.astype(float).mean()*100:.0f} % ({len(c3)})" if len(c3) else "—"
                b3 = f"{c3.base3.mean()*100:.0f} %" if len(c3) and c3.base3.notna().any() else "—"
                sb.append(f"| {mode} | {side} | {g} | {len(c)} | {mv} | {bs} | {m3} | {b3} | {op} |")
    sb += ["", "Hipótesis: desde el día +3, EN CONTRA + OI MANTENIDO se mueve más que la base y que EN CONTRA + OI BAJÓ. "
           "Revisión con ≥ 40 cerrados PROSPECTIVE en el grupo."]
    return md, "\n".join(sb)


def run(lv: pd.DataFrame, px: pd.DataFrame, out_dir: str = "out") -> None:
    if lv.empty:
        print(f"{VERSION}: sin datos de OI en la caché"); return
    E, m = events(lv)
    R, B = evaluate(E, m, px)
    os.makedirs("ledger", exist_ok=True); os.makedirs(out_dir, exist_ok=True)
    R.to_csv(LEDGER, index=False)
    md, sb = markdown(R, B)
    open(os.path.join(out_dir, "oi_nuevo.md"), "w", encoding="utf-8-sig").write(md)
    open(os.path.join(out_dir, "oi_scoreboard.md"), "w", encoding="utf-8-sig").write(sb)
    print(f"{VERSION}: {len(R)} eventos ({(R['mode'] == 'PROSPECTIVE').sum()} prospectivos), última señal {R.day.max()}")
