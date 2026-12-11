"""RESULTADOS_IV_V1 (papel, desde el 10/12/2026): ¿pagan las opciones de más el movimiento de los resultados?

Estudios: research/movimiento_implicito_20261208 (76 casos: movimiento real = 0,68 × implícito, solo el 30 % lo supera)
y research/venta_prima_20261209 (50 casos con IV por strike: iron fly vendido gana el 62 %, mediana +16 %, media ≈ 0
con costes). Este registro acumula casos nuevos para decidir con cientos en enero.

Cada noche:
  1. Candidatos: valores del mapa de calor en vivo con resultados previstos entre hoy −12 y hoy +3 días (calendario
     ops/calendario_resultados_2027_T1.csv y fecha del año anterior + 364 de la SEC).
  2. SEC (necesita SEC_USER_AGENT): 8-K con item 2.02, fecha y hora de aceptación (edgar/resultados_8k.csv).
  3. Sesión de reacción R: aceptado antes de las 16:00 ET → ese día; después → la sesión siguiente (sin hora: la de mayor
     movimiento de las dos). S = sesión anterior a R. Con la foto del mapa de calor de S (calls y puts, IV por strike):
     primer vencimiento que cubre R (≤ 10 días; si no, ≤ 14), straddle ATM, alas a ±2 × movimiento implícito
     (0,8 × IV × √(días/365)); cada pata con Black-Scholes y su propia IV. Se guarda en el registro ese mismo día (la base
     en vivo solo guarda 14 días).
  4. Resultado: movimiento real de la reacción (cierre S → cierre R) frente al implícito; al vencimiento, straddle e iron
     fly vendidos con 5 % de costes (straddle en % del crédito; iron fly en % del riesgo máximo).
Solo lectura de 03_DATOS. Revisión: final de la temporada de enero (≥ 200 casos)."""
from __future__ import annotations

import glob
import json
import math
import os
import sqlite3
import time
import zlib

import numpy as np
import pandas as pd

VERSION = "RESULTADOS_IV_V1"
FREEZE = "2026-12-09"
LEDGER = os.path.join("ledger", "resultados_iv.csv")
RES8K = os.path.join("edgar", "resultados_8k.csv")
CAL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ops", "calendario_resultados_2027_T1.csv")
W, COST, MAX_SEC = 2.0, 0.05, 300
_SQRT2 = math.sqrt(2.0)


def _ncdf(x: float) -> float:
    return 0.5 * (1 + math.erf(x / _SQRT2))


def bs(S, K, T, s, call):
    if T <= 0 or s <= 0:
        return max(S - K, 0) if call else max(K - S, 0)
    d1 = (math.log(S / K) + 0.5 * s * s * T) / (s * math.sqrt(T)); d2 = d1 - s * math.sqrt(T)
    return S * _ncdf(d1) - K * _ncdf(d2) if call else K * _ncdf(-d2) - S * _ncdf(-d1)


def _massive(mdir: str) -> pd.DataFrame:
    files = sorted(glob.glob(os.path.join(mdir, "grouped_daily_*.csv.gz")))[-17:]
    m = pd.concat([pd.read_csv(f, dtype={"ticker": str}, usecols=["date", "ticker", "c"]) for f in files])
    return m.drop_duplicates(["date", "ticker"], keep="last").pivot(index="date", columns="ticker", values="c").sort_index()


def _live(data_root: str | None) -> str | None:
    if not data_root:
        return None
    p = os.path.join(data_root, "data_bot", "db", "live", "tmad_flow_live.db")
    return p if os.path.exists(p) else None


def _query(db: str, sql: str, args=()) -> list:
    last = None
    for uri in (f"file:{db}?mode=ro", f"file:{db}?mode=ro&immutable=1"):
        try:
            con = sqlite3.connect(uri, uri=True)
            try:
                return con.execute(sql, args).fetchall()
            finally:
                con.close()
        except sqlite3.Error as ex:
            last = ex
    raise last


def candidatos(tickers: set, today: str) -> set:
    lo = (pd.Timestamp(today) - pd.Timedelta(days=12)); hi = pd.Timestamp(today) + pd.Timedelta(days=3)
    out = set()
    if os.path.exists(CAL):
        c = pd.read_csv(CAL, dtype=str)
        for col in ("fecha_prevista_2027", "fecha_2026"):
            if col in c.columns:
                d = pd.to_datetime(c[col], errors="coerce")
                out |= set(c.ticker[(d >= lo) & (d <= hi)])
    try:
        from .iv_movimiento import _earnings_dates
        for t, ds in _earnings_dates().items():
            if any(lo <= d <= hi for d in ds):
                out.add(t)
    except Exception:
        pass
    return out & tickers


def sec_8k(tickers: set) -> str:
    from . import sec_dilution as SD
    ua = SD._ua()
    if not ua:
        return "sin SEC_USER_AGENT"
    if not tickers:
        return "sin candidatos"
    try:
        m = json.loads(SD._get("https://www.sec.gov/files/company_tickers.json", ua))
    except Exception as ex:
        return f"SEC no responde ({type(ex).__name__})"
    cik = {v["ticker"].upper(): int(v["cik_str"]) for v in m.values()}
    rows, ok = [], 0
    for t in sorted(tickers)[:MAX_SEC]:
        c = cik.get(t) or cik.get(t.replace(".", "-"))
        if not c:
            continue
        try:
            b = json.loads(SD._get(f"https://data.sec.gov/submissions/CIK{c:010d}.json", ua)).get("filings", {}).get("recent", {})
            for k in range(len(b.get("form", []))):
                it = (b.get("items") or [""] * (k + 1))[k] or ""
                if b["form"][k] in ("8-K", "8-K/A") and "2.02" in it and b["filingDate"][k] >= "2026-11-01":
                    rows.append(dict(ticker=t, filing_date=b["filingDate"][k],
                                     acceptance=(b.get("acceptanceDateTime") or [""] * (k + 1))[k]))
            ok += 1
        except Exception:
            pass
        time.sleep(0.15)
    os.makedirs("edgar", exist_ok=True)
    if rows:
        old = pd.read_csv(RES8K, dtype=str) if os.path.exists(RES8K) else pd.DataFrame(columns=["ticker", "filing_date", "acceptance"])
        pd.concat([old, pd.DataFrame(rows).astype(str)]).drop_duplicates(["ticker", "filing_date"]).to_csv(RES8K, index=False)
    return f"SEC: {ok} de {min(len(tickers), MAX_SEC)} candidatos consultados, {len(rows)} anuncios 2.02 desde noviembre"


def _reaccion(t: str, fd: str, acc: str, C: pd.DataFrame) -> tuple[str | None, str | None]:
    cal = list(C.index)
    nxt = [d for d in cal if d >= fd]
    if not nxt:
        return None, None
    d0 = nxt[0]
    i0 = cal.index(d0)
    hh = None
    if isinstance(acc, str) and len(acc) >= 16 and acc[10] == "T":
        try:
            hh = int(acc[11:13]) * 60 + int(acc[14:16])     # la SEC da la hora del Este (con «Z» aunque no lo sea)
        except ValueError:
            hh = None
    if d0 != fd:
        R = d0                                              # presentado en día sin mercado: reacciona la sesión siguiente
    elif hh is not None:
        R = d0 if hh < 16 * 60 else (cal[i0 + 1] if i0 + 1 < len(cal) else None)
    else:                                                   # sin hora: la de mayor movimiento de las dos sesiones
        if i0 + 1 >= len(cal) or i0 < 1 or t not in C.columns:
            return None, None
        m0 = abs(C.at[cal[i0], t] / C.at[cal[i0 - 1], t] - 1); m1 = abs(C.at[cal[i0 + 1], t] / C.at[cal[i0], t] - 1)
        R = cal[i0] if m0 >= m1 else cal[i0 + 1]
    if R is None:
        return None, None
    iR = cal.index(R)
    return R, (cal[iR - 1] if iR >= 1 else None)


def _pre(db: str, t: str, S: str, R: str, spot: float) -> dict | None:
    rows = _query(db, "select side, contracts_blob from option_heatmap_snapshots where ticker = ? and session_date = ?", (t, S))
    sides = {}
    for side, blob in rows:
        d = pd.DataFrame(json.loads(zlib.decompress(blob)))
        if len(d) and d.impliedVolatility.median() > 5:
            d["impliedVolatility"] = d.impliedVolatility / 100
        sides[side] = d[(d.impliedVolatility > 0.05) & (d.impliedVolatility < 5)]
    if "call" not in sides or "put" not in sides:
        return None
    c, p = sides["call"], sides["put"]
    need = (pd.Timestamp(R) - pd.Timestamp(S)).days
    common = sorted(set(c.dte) & set(p.dte))
    dts = [x for x in common if need <= x <= 10] or [x for x in common if need <= x <= 14]
    if not dts:
        return None
    dte = int(dts[0]); T = dte / 365
    agg = {"impliedVolatility": "mean", "openInterest": "sum"}
    cc = c[c.dte == dte].groupby("strike").agg(agg); pp = p[p.dte == dte].groupby("strike").agg(agg)
    ks = sorted(set(cc.index) & set(pp.index))
    if len(ks) < 5:
        return None
    K0 = min(ks, key=lambda k: abs(k - spot))
    if abs(K0 / spot - 1) > 0.05:
        return None
    sc, sp = float(cc.at[K0, "impliedVolatility"]), float(pp.at[K0, "impliedVolatility"])
    iv = (sc + sp) / 2; mv = 0.8 * iv * math.sqrt(T)
    up = [k for k in cc.index if k > K0]; dn = [k for k in pp.index if k < K0]
    if not up or not dn:
        return None
    Kc = min(up, key=lambda k: abs(k - spot * (1 + W * mv))); Kp = min(dn, key=lambda k: abs(k - spot * (1 - W * mv)))
    C0, P0 = bs(spot, K0, T, sc, True), bs(spot, K0, T, sp, False)
    Cw, Pw = bs(spot, Kc, T, float(cc.at[Kc, "impliedVolatility"]), True), bs(spot, Kp, T, float(pp.at[Kp, "impliedVolatility"]), False)
    return dict(dte=dte, E=(pd.Timestamp(S) + pd.Timedelta(days=dte)).strftime("%Y-%m-%d"), spot=spot, iv=iv, implicito=mv,
                K0=K0, Kc=Kc, Kp=Kp, cred_str=C0 + P0, cred_fly=C0 + P0 - Cw - Pw, legs_fly=C0 + P0 + Cw + Pw,
                width=max(Kc - K0, K0 - Kp), oi_atm=float(cc.at[K0, "openInterest"] + pp.at[K0, "openInterest"]))


def outcome(L: pd.DataFrame, C: pd.DataFrame) -> pd.DataFrame:
    cal = list(C.index); last = cal[-1]
    for c in ("real", "ratio", "straddle", "iron_fly"):
        if c not in L.columns:
            L[c] = np.nan
    L["status"] = "ABIERTO"
    for i, r in L.iterrows():
        t = r.ticker
        if t not in C.columns:
            continue
        if r.R in C.index and r.S in C.index:
            L.at[i, "real"] = abs(C.at[r.R, t] / C.at[r.S, t] - 1)
            L.at[i, "ratio"] = L.at[i, "real"] / r.implicito if r.implicito > 0 else np.nan
        if r.E <= last:
            ds = [d for d in cal if d <= r.E]
            SE = C.at[ds[-1], t]
            if np.isfinite(SE):
                pay = abs(SE - r.K0)
                payf = pay - max(SE - r.Kc, 0) - max(r.Kp - SE, 0)
                L.at[i, "straddle"] = (r.cred_str * (1 - COST) - pay) / r.cred_str
                risk = r.width - r.cred_fly + COST * r.legs_fly
                L.at[i, "iron_fly"] = (r.cred_fly - COST * r.legs_fly - payf) / risk if risk > 0 else np.nan
                L.at[i, "status"] = "CERRADO"
    return L


def markdown(L: pd.DataFrame) -> tuple[str, str]:
    md = [f"# {VERSION} — resultados empresariales: movimiento real frente al que pagan las opciones (PAPEL)", "",
          "Se registra cada anuncio (SEC 8-K 2.02) con la foto de opciones de la sesión anterior. Piloto: real 0,68 × implícito; "
          "iron fly vendido gana el 62 % con media ≈ 0 tras costes (50 casos). Decisión al final de la temporada de enero.", ""]
    rec = L.sort_values("R", ascending=False).head(15)
    if len(rec):
        md += ["| Reacción | Ticker | Implícito | Real | Real / impl. | Iron fly vendido (5 % costes) |", "|---|---|---:|---:|---:|---:|"]
        for r in rec.itertuples():
            f = lambda x, p=True: "—" if not np.isfinite(x) else (f"{x*100:+.1f} %" if p else f"{x:.2f}")
            md.append(f"| {r.R} | {r.ticker} | ±{r.implicito*100:.1f} % | {f(r.real).lstrip('+')} | {f(r.ratio, False)} | {f(r.iron_fly)} |")
    else:
        md.append("Aún no hay anuncios registrados.")
    sb = [f"## Marcador {VERSION} (papel)", "", "| Modo | Casos | Real / implícito (mediana) | Supera lo implícito | Cerrados | Straddle vendido | Iron fly vendido | Iron fly gana |",
          "|---|---:|---:|---:|---:|---:|---:|---:|"]
    L = L.assign(mode=np.where(L.R > FREEZE, "PROSPECTIVE", "HISTORICAL"))
    for mode, g in L.groupby("mode"):
        r = g[g.ratio.notna()]; c = g[g.status == "CERRADO"]
        if not len(r):
            sb.append(f"| {mode} | 0 | — | — | 0 | — | — | — |"); continue
        cs = (f"{c.straddle.mean()*100:+.1f} % | {c.iron_fly.mean()*100:+.1f} % | {(c.iron_fly > 0).mean()*100:.0f} %"
              if len(c) else "— | — | —")
        sb.append(f"| {mode} | {len(r)} | {r.ratio.median():.2f} | {(r.ratio > 1).mean()*100:.0f} % | {len(c)} | {cs} |")
    return "\n".join(md), "\n".join(sb)


def run(data_root: str | None, mdir: str, out_dir: str = "out") -> str:
    db = _live(data_root)
    C = _massive(mdir)
    today = C.index[-1]
    L = pd.read_csv(LEDGER, dtype={"R": str, "S": str, "E": str}) if os.path.exists(LEDGER) else pd.DataFrame()
    msg = []
    if db:
        tick = {r[0] for r in _query(db, "select distinct ticker from option_heatmap_snapshots")}
        msg.append(sec_8k(candidatos(tick, today)))
        F = pd.read_csv(RES8K, dtype=str) if os.path.exists(RES8K) else pd.DataFrame(columns=["ticker", "filing_date", "acceptance"])
        lo = (pd.Timestamp(today) - pd.Timedelta(days=14)).strftime("%Y-%m-%d")
        done = set(zip(L.ticker, L.filing_date)) if len(L) else set()
        sessions = {r[0] for r in _query(db, "select distinct session_date from option_heatmap_snapshots")}
        new = []
        for r in F[F.filing_date >= lo].itertuples():
            if (r.ticker, r.filing_date) in done or r.ticker not in C.columns:
                continue
            R, S = _reaccion(r.ticker, r.filing_date, r.acceptance, C)
            if not R or not S or S not in sessions or not np.isfinite(C.at[S, r.ticker]):
                continue
            try:
                pre = _pre(db, r.ticker, S, R, float(C.at[S, r.ticker]))
            except Exception:
                pre = None
            if pre:
                new.append(dict(version=VERSION, ticker=r.ticker, filing_date=r.filing_date, acceptance=r.acceptance, R=R, S=S, **pre))
        if new:
            L = pd.concat([L, pd.DataFrame(new)], ignore_index=True)
        msg.append(f"{len(new)} anuncios nuevos registrados")
    else:
        msg.append("sin base en vivo del mapa de calor")
    if L.empty:
        return f"{VERSION}: " + "; ".join(msg) + "; registro vacío"
    L = outcome(L, C)
    os.makedirs("ledger", exist_ok=True)
    L.to_csv(LEDGER, index=False)
    md, sb = markdown(L)
    for fn, txt in (("rebote_calls.md", md), ("rebote_calls_scoreboard.md", sb)):
        with open(os.path.join(out_dir, fn), "a", encoding="utf-8") as fh:
            fh.write("\n\n" + txt)
    return f"{VERSION}: " + "; ".join(msg) + f"; {len(L)} en el registro"
