"""SPIKE_FADE_V1 — subida fuerte con volumen que cierra débil → el valor va peor después (CONGELADO 03/12/2026).

Origen: research/deriva_20261203 (2 años de Massive, 11/2024–11/2026, todo EE. UU.):
  888 eventos, −3,2 % a 20 sesiones frente a valores de igual volatilidad y tamaño (t −5,2), negativo los dos años
  (−2,4 % y −3,9 %), mediana −2,0 %. Placebo (misma subida sin volumen): 0. Con cierre fuerte: nada.
Reglas (no se tocan; un cambio = versión nueva con contador desde cero):
  Evento el día d: log(cierre/cierre previo) ≥ 3σ (σ diaria de los 60 días previos), volumen ≥ 3× la media de 20 días,
  cierre por debajo del 70 % del rango del día, precio previo ≥ 5 $, volumen medio en dólares de 20 días ≥ 10 M$.
  Entrada: cierre de d. Dirección: BAJISTA (corto o puts). Resultado a 20 sesiones:
  exceso = retorno del valor − media de los valores líquidos del mismo decil de volatilidad y tercio de tamaño.
  Éxito del evento: exceso < 0. «Cae ≥ 1σ»: el mínimo de los 20 cierres cae al menos 1σ de 20 días.
Promoción: ≥ 40 eventos PROSPECTIVE cerrados, exceso medio < 0 con t ≤ −2.
Datos: Massive grouped daily (release massive-grouped-daily de tmad-swing-lab + descarga diaria con MASSIVE_API_KEY).
"""
from __future__ import annotations

import datetime as dt
import glob
import json
import os
import subprocess
import sys

import numpy as np
import pandas as pd

VERSION = "SPIKE_FADE_V1"
FREEZE = "2026-12-03"
H, Z, VR, CL, MIN_PX, MIN_DV = 20, 3.0, 3.0, 0.7, 5.0, 10e6
REPO, TAG = "SMS-Server-Bots/tmad-swing-lab", "massive-grouped-daily"
LEDGER = os.path.join("ledger", "spike_fade.csv")


def sync(mdir: str, repo_root: str) -> str:
    """Trae de GitHub los meses que falten, descarga los días nuevos si hay MASSIVE_API_KEY y sube lo actualizado."""
    os.makedirs(mdir, exist_ok=True)
    msg = []
    try:
        assets = json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/releases/tags/{TAG}"], text=True))["assets"]
        for a in assets:
            p = os.path.join(mdir, a["name"])
            if a["name"].startswith("grouped_daily_") and (not os.path.exists(p) or os.path.getsize(p) < a["size"]):
                with open(p, "wb") as f:
                    subprocess.run(["gh", "api", "-H", "Accept: application/octet-stream",
                                    f"repos/{REPO}/releases/assets/{a['id']}"], stdout=f, check=True)
                msg.append(f"bajado {a['name']}")
    except Exception as ex:
        msg.append(f"GitHub no disponible ({type(ex).__name__})")
    if os.environ.get("MASSIVE_API_KEY", "").strip():
        before = {p: os.path.getsize(p) for p in glob.glob(os.path.join(mdir, "grouped_daily_*.csv.gz"))}
        last = max([os.path.basename(p)[14:21] for p in before] or ["2026-11"])
        start = f"{last}-01"
        # Hasta la sesión de HOY si en Nueva York ya son ≥ 18:00 (el VPS está en hora del Pacífico y el valor por defecto
        # del script, «ayer», dejaba fuera la última sesión). Si aún no está publicada, no se guarda y se pide mañana.
        et = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=5)
        end = (et.date() if et.hour >= 18 else et.date() - dt.timedelta(days=1)).isoformat()
        r = subprocess.run([sys.executable, os.path.join(repo_root, "ops", "massive_grouped_daily_fetch.py"),
                            "--out", mdir, "--start", start, "--end", end, "--sleep", "12.5"],
                           capture_output=True, text=True, timeout=3600)
        msg.append("Massive: " + (r.stdout.strip().splitlines() or ["sin salida"])[-1])
        changed = [p for p in glob.glob(os.path.join(mdir, "grouped_daily_*.csv.gz")) if os.path.getsize(p) != before.get(p)]
        if changed:
            u = subprocess.run(["gh", "release", "upload", TAG, *changed, "--repo", REPO, "--clobber"], capture_output=True, text=True)
            msg.append(f"subidos {len(changed)} meses a GitHub (código {u.returncode})")
    else:
        msg.append("SIN MASSIVE_API_KEY: no se descargan días nuevos (la lista se queda en el último día disponible)")
    return "; ".join(msg)


def load(mdir: str, sessions: int = 330) -> pd.DataFrame:
    files = sorted(glob.glob(os.path.join(mdir, "grouped_daily_*.csv.gz")))[-17:]
    m = pd.concat([pd.read_csv(f, dtype={"ticker": str}) for f in files], ignore_index=True)
    m = m[m.ticker.str.fullmatch(r"[A-Z]{1,5}", na=False)].drop_duplicates(["date", "ticker"], keep="last")
    keep = sorted(m.date.unique())[-sessions:]
    return m[m.date.isin(keep)]


def compute(m: pd.DataFrame):
    P = {k: m.pivot(index="date", columns="ticker", values=k).sort_index().astype("float32") for k in ("h", "l", "c", "v", "vw")}
    C, Hh, L, V, VW = P["c"], P["h"], P["l"], P["v"], P["vw"]
    lr = np.log(C).diff()
    sig = lr.rolling(60, min_periods=60).std().shift(1)
    dv = (C * V).rolling(20, min_periods=20).mean().shift(1)
    vr = V / V.rolling(20, min_periods=20).mean().shift(1)
    liq = (C.shift(1) >= MIN_PX) & (dv >= MIN_DV) & sig.notna()
    cl = ((C - L) / (Hh - L)).where(Hh > L, 0.5)
    ev = ((lr / sig) >= Z) & (vr >= VR) & (cl < CL) & liq
    # DEBILIDAD_V1 (congelado 03/12/2026): subida ≥ 1σ con volumen ≥ 2× y cierre débil en valores hundidos o muy
    # fuertes (retorno de 20 días en el 20 % más bajo o más alto de los líquidos), sin los eventos de SPIKE_FADE.
    q20 = np.log(C / C.shift(20)).where(liq).rank(axis=1, pct=True)
    dz = lr / sig
    ev_deb = (dz >= 1) & (vr >= 2) & (cl < CL) & liq & ((q20 <= 0.2) | (q20 >= 0.8)) & ~ev
    sd = sig.where(liq).rank(axis=1, pct=True).mul(10).clip(upper=9.999).apply(np.floor)
    dd = dv.where(liq).rank(axis=1, pct=True).mul(3).clip(upper=2.999).apply(np.floor)
    key = sd * 3 + dd
    # SOBREEXTENSION_V1 (congelado 03/12/2026; lógica de sobreextensión del CORE del bot + cierre bajo el VWAP del día):
    # día ≥ +7 %, volumen ≥ 3×, cierre por DEBAJO del VWAP diario, líquido. Estudio 2 años: −8,9 % a 20 ses. (t 7,9).
    ev_sob = ((C / C.shift(1) - 1) >= 0.07) & (vr >= 3) & (C < VW) & liq
    # APALANCADO_V1 (congelado 03/12/2026; lógica de «confirmación apalancada» del bot): el producto apalancado alcista
    # de un valor/índice negocia ≥ 3× su volumen y el subyacente sube ≥ 1σ → el subyacente va MEJOR (+2,1 % a 20 ses., n 52).
    liq_any = (C.shift(1) >= MIN_PX) & sig.notna()
    ev_apa = pd.DataFrame(False, index=C.index, columns=C.columns)
    for par, prods in BULL_LEV.items():
        if par not in C.columns: continue
        spike = None
        for pr in prods:
            if pr in vr.columns:
                x = (vr[pr] >= 3).fillna(False)
                spike = x if spike is None else (spike | x)
        if spike is not None:
            ev_apa[par] = spike & (dz[par] >= 1).fillna(False) & liq_any[par].fillna(False)
    # FALLO_REPETIDO_JOVEN_V1 (congelado 05/12/2026; research/secuencias_20261205): fallo = subida ≥ 1σ con volumen ≥ 2×
    # y cierre bajo el VWAP; evento = fallo hoy con otro fallo en las 10 sesiones previas (el filtro de «joven» va en run).
    fail = ((dz >= 1) & (vr >= 2) & (C < VW)).fillna(False).astype(bool)
    prev = fail.shift(1).fillna(False).astype(bool)
    for k in range(2, 11):
        prev |= fail.shift(k).fillna(False).astype(bool)
    ev_f2 = fail & prev & liq
    return C, sig, liq, lr, vr, cl, ev, key, ev_deb, ev_sob, ev_apa, ev_f2


def joven(C: pd.DataFrame, liq: pd.DataFrame) -> pd.DataFrame:
    """SOBREEXT_JOVEN_V1 (congelado 03/12/2026): valor «joven» = empieza a cotizar ≥ 25 sesiones después del inicio de la
    ventana cargada (salida a bolsa reciente) o no era líquido hace 135 sesiones (líquido desde hace poco)."""
    n = len(C.index); idx = np.arange(n)
    seen = C.notna().values
    first = np.where(seen.any(axis=0), seen.argmax(axis=0), n)
    new = np.broadcast_to((first >= 25)[None, :], C.shape)
    was = liq.shift(JOVEN_LAG).fillna(False).astype(bool).values
    ok = (idx >= JOVEN_LAG)[:, None]
    return pd.DataFrame(new | (~was & ok), index=C.index, columns=C.columns)


JOVEN_LAG = 135


BULL_LEV = {"TSLA": ["TSLL"], "NVDA": ["NVDL"], "AAPL": ["AAPU"], "GOOGL": ["GGLL"], "AMZN": ["AMZU"], "MSFT": ["MSFU"],
            "META": ["METU"], "NFLX": ["NFLU"], "AMD": ["AMDL"], "COIN": ["CONL"], "MSTR": ["MSTU", "MSTX"],
            "QQQ": ["TQQQ", "QLD"], "SPY": ["UPRO", "SPXL"], "IWM": ["TNA", "UWM"], "DIA": ["UDOW"], "SMH": ["SOXL"],
            "XLF": ["FAS"], "XBI": ["LABU"], "XLE": ["ERX"], "GDX": ["NUGT"], "TLT": ["TMF"], "KRE": ["DPST"], "XRT": ["RETL"]}


def evaluate(C, sig, liq, lr, vr, cl, ev, key, version=VERSION) -> pd.DataFrame:
    dates = list(C.index); n = len(dates)
    st = ev.stack(); st = st[st]
    f20 = C.shift(-H) / C - 1
    rows = []
    for d, t in st.index:
        i = dates.index(d)
        r = dict(version=version, date=d, ticker=t, close=float(C.at[d, t]), day_pct=float(np.expm1(lr.at[d, t]) * 100),
                 day_sigma=float(lr.at[d, t] / sig.at[d, t]), vol_x=float(vr.at[d, t]), close_loc=float(cl.at[d, t]),
                 mode="PROSPECTIVE" if d > FREEZE else "HISTORICAL", status="ABIERTO", ret20=np.nan, excess20=np.nan,
                 fell_1sigma=np.nan, sessions=min(H, n - 1 - i))
        if i + H < n and np.isfinite(C[t].iloc[i + H]):
            k = key.at[d, t]
            peers = ((key.loc[d] == k) & liq.loc[d]) if np.isfinite(k) else liq.loc[d]
            ref = f20.loc[d][peers].clip(-0.8, 3).mean()
            r20 = float(C[t].iloc[i + H] / C.at[d, t] - 1)
            path = C[t].iloc[i:i + H + 1].values / C.at[d, t] - 1
            r.update(status="CERRADO", ret20=r20, excess20=float(np.clip(r20, -0.8, 3) - ref),
                     fell_1sigma=float(np.nanmin(path) <= -sig.at[d, t] * np.sqrt(H)))
        else:
            r["ret_now"] = float(C[t].iloc[-1] / C.at[d, t] - 1) if np.isfinite(C[t].iloc[-1]) else np.nan
        rows.append(r)
    return pd.DataFrame(rows).sort_values("date")


def nw_t(x: np.ndarray, lag: int) -> float:
    x = np.asarray(x, float); x = x[np.isfinite(x)]; n = len(x)
    if n < 3: return np.nan
    e = x - x.mean(); v = (e @ e) / n
    for k in range(1, min(lag, n - 1) + 1):
        v += 2 * (1 - k / (lag + 1)) * (e[k:] @ e[:-k]) / n
    return x.mean() / np.sqrt(v / n) if v > 0 else np.nan


def markdown(R: pd.DataFrame, last_day: str, note: str, version: str = VERSION, rule: str = "", bullish: bool = False) -> tuple[str, str]:
    t = R[R.date == last_day].sort_values("day_sigma", ascending=False)
    rule = rule or "Subida ≥ 3σ, volumen ≥ 3×, cierre por debajo del 70 % del rango, líquidos."
    lines = [f"# {version} — día {last_day} (PAPEL, lectura {'ALCISTA' if bullish else 'BAJISTA'} a 20 sesiones)", "",
             f"{rule} Datos: {note}", "",
             "| Ticker | Cierre | Día | σ | Volumen | Cierre en el rango |", "|---|---:|---:|---:|---:|---:|"]
    lines += [f"| {r.ticker} | {r.close:.2f} | {r.day_pct:+.1f} % | {r.day_sigma:.1f} | {r.vol_x:.1f}× | {r.close_loc*100:.0f} % |"
              for r in t.itertuples()] or ["| — | | | | | |"]
    op = R[R.status == "ABIERTO"].sort_values("date", ascending=False)
    lines += ["", f"Abiertos: {len(op)} (los 15 más recientes; «ahora» = retorno desde la entrada)", "",
              "| Señal | Ticker | Entrada | Ahora |", "|---|---|---:|---:|"]
    lines += [f"| {r.date} | {r.ticker} | {r.close:.2f} | {r.ret_now*100:+.1f} % |" for r in op.head(15).itertuples()] or ["| — | | | |"]
    sb = [f"## Marcador {version} (papel; éxito = exceso {'> 0' if bullish else '< 0'})", "",
          "| Modo | Cerrados | Exceso medio 20 ses. | t | Aciertos | Cae ≥ 1σ | Abiertos |", "|---|---:|---:|---:|---:|---:|---:|"]
    for mode in ("PROSPECTIVE", "HISTORICAL"):
        c = R[(R["mode"] == mode) & (R.status == "CERRADO")]
        w = c.assign(wk=pd.to_datetime(c.date).dt.to_period("W")).groupby("wk").excess20.mean() if len(c) else pd.Series(dtype=float)
        sb.append(f"| {mode} | {len(c)} | {c.excess20.mean()*100:+.2f} % | {nw_t(w.values, 4):+.1f} | "
                  f"{((c.excess20 > 0) if bullish else (c.excess20 < 0)).mean()*100:.0f} % | {c.fell_1sigma.mean()*100:.0f} % | {int(((R['mode'] == mode) & (R.status == 'ABIERTO')).sum())} |"
                  if len(c) else f"| {mode} | 0 | — | — | — | — | {int(((R['mode'] == mode) & (R.status == 'ABIERTO')).sum())} |")
    sb += ["", f"Promoción: ≥ 40 PROSPECTIVE cerrados con exceso medio {'> 0 y t ≥ 2' if bullish else '< 0 y t ≤ −2'}."]
    return "\n".join(lines), "\n".join(sb)


def run(mdir: str, repo_root: str, out_dir: str = "out") -> None:
    note = sync(mdir, repo_root)
    print(f"{VERSION}: {note}")
    m = load(mdir)
    if m.empty:
        print(f"{VERSION}: sin datos"); return
    C, sig, liq, lr, vr, cl, ev, key, ev_deb, ev_sob, ev_apa, ev_f2 = compute(m)
    os.makedirs("ledger", exist_ok=True); os.makedirs(out_dir, exist_ok=True)
    last_day = m.date.max()
    R = evaluate(C, sig, liq, lr, vr, cl, ev, key)
    R.to_csv(LEDGER, index=False)
    md, sb = markdown(R, last_day, f"último día {last_day}; {note}")
    Rd = evaluate(C, sig, liq, lr, vr, cl, ev_deb, key, version="DEBILIDAD_V1")
    Rd.to_csv(os.path.join("ledger", "debilidad.csv"), index=False)
    md2, sb2 = markdown(Rd, last_day, f"último día {last_day}", "DEBILIDAD_V1",
                        "Subida ≥ 1σ, volumen ≥ 2×, cierre por debajo del 70 % del rango, en valores hundidos o muy fuertes "
                        "(20 días en el 20 % más bajo o más alto), sin los de SPIKE_FADE. Estudio: −4,7 % (hundidos) y −2,2 % "
                        "(fuertes) a 20 sesiones, los dos años.")
    Rs = evaluate(C, sig, liq, lr, vr, cl, ev_sob, key, version="SOBREEXTENSION_V1")
    Rs.to_csv(os.path.join("ledger", "sobreextension.csv"), index=False)
    md3, sb3 = markdown(Rs, last_day, f"último día {last_day}", "SOBREEXTENSION_V1",
                        "Día ≥ +7 %, volumen ≥ 3×, cierre por DEBAJO del VWAP del día (lógica de sobreextensión del CORE). "
                        "Estudio 2 años: −8,9 % a 20 sesiones y −11,8 % a 60 (t ~8, los dos años); fuerte en valores de "
                        "10–150 M$/día, nulo en los grandes.")
    Ra = evaluate(C, sig, liq, lr, vr, cl, ev_apa, key, version="APALANCADO_V1")
    Ra.to_csv(os.path.join("ledger", "apalancado.csv"), index=False)
    # MOMENTUM_REGIMEN_V1 (congelado 08/12/2026; research/estados_gex_20261208): en el universo CON OPCIONES (valores del
    # escáner TMAD), valor en el 20 % con mejor tendencia de 20 días + día de volumen 2–3×, SOLO si el SPY está sobre su media
    # de 50 sesiones y su volatilidad de 20 días bajo la mediana de 250. Estudio 2 años: +2,4 % a 20 sesiones, +3,0 % a 60
    # (t 4,3), mediana frente a pares negativa (pocos ganadores grandes); en otros regímenes no funciona.
    Rm = None
    try:
        import sqlite3
        uni_p = os.path.join("history_cache", "eod.sqlite")
        if os.path.exists(uni_p) and "SPY" in C.columns:
            uni = {r[0] for r in sqlite3.connect(uni_p).execute("select distinct ticker from snap")}
            U = pd.DataFrame(np.broadcast_to(C.columns.isin(sorted(uni))[None, :], C.shape), index=C.index, columns=C.columns)
            lu = liq & U
            q20 = np.log(C / C.shift(20)).where(lu).rank(axis=1, pct=True)
            spy = C["SPY"]; vol20 = np.log(spy).diff().rolling(20).std()
            regime = (spy > spy.rolling(50).mean()) & (vol20 < vol20.rolling(250, min_periods=120).median())
            REGM = pd.DataFrame(np.broadcast_to(regime.fillna(False).values[:, None], C.shape), index=C.index, columns=C.columns)
            ev_mom = (q20 >= 0.8) & (vr >= 2) & (vr < 3) & lu & REGM
            Rm = evaluate(C, sig, liq, lr, vr, cl, ev_mom, key, version="MOMENTUM_REGIMEN_V1")
            # Marca (no cambia la regla): ETF de sector de cada señal (el de la lista del bot que más correlaciona con el
            # valor en exceso del SPY, ≥ 0,3) y si ese sector estaba alcista y tranquilo ese día. Estudio: con sector alcista
            # tranquilo +6,1 % a 60 sesiones (mediana +0,6 %) frente a +1,3 % sin él, pero concentrado en semis/IA.
            try:
                SECTOR_ETFS = ["XLK", "XLF", "XLE", "XLV", "XLY", "XLP", "XLI", "XLB", "XLU", "XLRE", "XLC", "SMH", "SOXX", "IGV",
                               "HACK", "CIBR", "KBE", "KRE", "XBI", "IBB", "OIH", "XOP", "XRT", "XHB", "ITB", "JETS", "ITA", "XAR",
                               "XME", "SLX", "GDX", "GDXJ", "TAN", "ARKK", "ARKG", "ARKF", "BOTZ", "ROBO", "URA", "COPX", "LIT",
                               "REMX", "MJ"]
                etfs = [e for e in SECTOR_ETFS if e in C.columns]
                ex = lr.sub(lr["SPY"], axis=0).iloc[-250:]
                tick = sorted(set(Rm.ticker))
                Zs = (ex[tick] - ex[tick].mean()) / ex[tick].std(); Ze = (ex[etfs] - ex[etfs].mean()) / ex[etfs].std()
                corr = (Zs.fillna(0).T @ Ze.fillna(0)) / (ex[tick].notna().sum().values[:, None] - 1).clip(1)
                best = corr.idxmax(axis=1).where(corr.max(axis=1) >= 0.3)
                Ce = C[etfs]; v20e = np.log(Ce).diff().rolling(20).std()
                reg_e = (Ce > Ce.rolling(50).mean()) & (v20e < v20e.rolling(250, min_periods=120).median())
                Rm["sector_etf"] = Rm.ticker.map(best)
                Rm["sector_tranquilo"] = [("sí" if bool(reg_e.at[d, e]) else "no") if isinstance(e, str) and d in reg_e.index else "sin sector"
                                          for d, e in zip(Rm.date, Rm.sector_etf)]
            except Exception as ex_:
                print(f"MOMENTUM_REGIMEN_V1: sin marca de sector ({type(ex_).__name__}: {str(ex_)[:100]})")
            Rm.to_csv(os.path.join("ledger", "momentum_regimen.csv"), index=False)
            estado = "ACTIVO" if bool(regime.iloc[-1]) else "APAGADO (SPY bajo su media de 50 o volatilidad alta)"
            md7, sb7 = markdown(Rm, last_day, f"último día {last_day}; régimen hoy: {estado}", "MOMENTUM_REGIMEN_V1",
                                "Valor con opciones en el 20 % con mejor tendencia de 20 días y volumen 2–3×, solo con SPY sobre su "
                                "media de 50 y volatilidad baja. Estudio 2 años: +2,4 % a 20 sesiones y +3,0 % a 60 (t 4,3); en "
                                "absoluto +8 % de media a 60 (sube el 56 %). Fuera de ese régimen no funciona.", bullish=True)
            md7 = md7.replace("PAPEL, lectura ALCISTA", f"PAPEL, régimen {estado.split(' ')[0]}, lectura ALCISTA")
            if "sector_tranquilo" in Rm.columns:
                tb = ["### MOMENTUM_REGIMEN_V1 según el régimen de su sector", "",
                      "| Modo | Sector alcista tranquilo | Cerrados | Exceso medio 20 ses. | Mediana | Aciertos | Abiertos |", "|---|---|---:|---:|---:|---:|---:|"]
                for mode in ("PROSPECTIVE", "HISTORICAL"):
                    for v in ("sí", "no", "sin sector"):
                        x = Rm[(Rm["mode"] == mode) & (Rm.sector_tranquilo == v)]; c_ = x[x.status == "CERRADO"]
                        if len(x):
                            tb.append(f"| {mode} | {v} | {len(c_)} | " + (f"{c_.excess20.mean()*100:+.2f} % | {c_.excess20.median()*100:+.2f} % | "
                                      f"{(c_.excess20 > 0).mean()*100:.0f} % |" if len(c_) else "— | — | — |") + f" {int((x.status != 'CERRADO').sum())} |")
                tb += ["", "Estudio (2 años, a 60 sesiones): con sector alcista tranquilo +6,1 % (mediana +0,6 %) frente a +1,3 %; casi todo de semis/IA."]
                sb7 = sb7 + "\n\n" + "\n".join(tb)
        else:
            md7 = sb7 = ""
            print("MOMENTUM_REGIMEN_V1: sin caché de historia o sin SPY; se omite")
    except Exception as ex:
        md7 = sb7 = ""
        print(f"MOMENTUM_REGIMEN_V1: fallo {type(ex).__name__}: {str(ex)[:150]}")
    md4, sb4 = markdown(Ra, last_day, f"último día {last_day}", "APALANCADO_V1",
                        "Subyacente (megacaps e índices) sube ≥ 1σ y su producto apalancado ALCISTA negocia ≥ 3× su volumen "
                        "(lógica de confirmación apalancada del bot). Estudio 2 años: +2,1 % a 20 sesiones (n 52, evidencia débil).",
                        bullish=True)
    Rj = evaluate(C, sig, liq, lr, vr, cl, ev_sob & joven(C, liq), key, version="SOBREEXT_JOVEN_V1")
    Rj.to_csv(os.path.join("ledger", "sobreext_joven.csv"), index=False)
    md5, sb5 = markdown(Rj, last_day, f"último día {last_day}", "SOBREEXT_JOVEN_V1",
                        "SOBREEXTENSION en un valor JOVEN (salida a bolsa reciente o líquido desde hace < 135 sesiones). "
                        "Estudio 2 años: −14 % a 20 sesiones (t 7,5; mediana −10 %) y −19 % a 60, los 7 trimestres; en veteranos "
                        "solo −2 % (no significativo). Muchos sin opciones o con préstamo caro: es lectura de movimiento.")
    Rf = evaluate(C, sig, liq, lr, vr, cl, ev_f2 & joven(C, liq), key, version="FALLO_REPETIDO_JOVEN_V1")
    Rf.to_csv(os.path.join("ledger", "fallo_repetido_joven.csv"), index=False)
    md6, sb6 = markdown(Rf, last_day, f"último día {last_day}", "FALLO_REPETIDO_JOVEN_V1",
                        "SEGUNDA subida en 10 sesiones (≥ 1σ, volumen ≥ 2×) que cierra bajo el VWAP en un valor JOVEN. Estudio "
                        "2 años: −18 % frente a pares a 20 sesiones (t 7,8; mediana −12 %; los 6 trimestres) y −23 % a 60; "
                        "en veteranos nada. El primer fallo solo da −2,6 %: lo que cuenta es la repetición.")
    # Dilución previa (SEC) en las señales de jóvenes: con emisión/registro/PIPE en 90 días caen mucho más (−26 % / −33 %).
    try:
        from . import sec_dilution as SD
        rec = sorted(set(Rj.date) | set(Rf.date))[-30:]
        tick = sorted(set(Rj[Rj.date.isin(rec)].ticker) | set(Rf[Rf.date.isin(rec)].ticker))
        print("DILUCIÓN:", SD.refresh(tick))
        fl, cov = SD.filings()
        Rj, Rf = SD.annotate(Rj, fl, cov), SD.annotate(Rf, fl, cov)
        Rj.to_csv(os.path.join("ledger", "sobreext_joven.csv"), index=False)
        Rf.to_csv(os.path.join("ledger", "fallo_repetido_joven.csv"), index=False)
        for R_, name, which in ((Rj, "SOBREEXT_JOVEN_V1", 5), (Rf, "FALLO_REPETIDO_JOVEN_V1", 6)):
            t = R_[R_.date == last_day]
            dl = ("Dilución previa (SEC, 90 días) de las señales del día: " + ", ".join(
                f"{r.ticker} {r.dilucion_90d}{' (' + r.dilucion_tipo + ')' if r.dilucion_tipo else ''}" for r in t.itertuples())) if len(t) else ""
            if which == 5:
                md5 = md5 + ("\n\n" + dl if dl else ""); sb5 = sb5 + "\n\n" + SD.split_scoreboard(R_, name)
            else:
                md6 = md6 + ("\n\n" + dl if dl else ""); sb6 = sb6 + "\n\n" + SD.split_scoreboard(R_, name)
    except Exception as ex:
        print(f"DILUCIÓN: fallo {type(ex).__name__}: {str(ex)[:150]}")
    open(os.path.join(out_dir, "spike_fade.md"), "w", encoding="utf-8-sig").write("\n\n".join(x for x in [md, md2, md3, md5, md6, md4, md7] if x))
    open(os.path.join(out_dir, "spike_fade_scoreboard.md"), "w", encoding="utf-8-sig").write("\n\n".join(x for x in [sb, sb2, sb3, sb5, sb6, sb4, sb7] if x))
    print(f"{VERSION}: {len(R)} eventos, {int((R.date == last_day).sum())} el {last_day} | DEBILIDAD_V1: {len(Rd)} | "
          f"SOBREEXTENSION_V1: {len(Rs)} | SOBREEXT_JOVEN_V1: {len(Rj)} | FALLO_REPETIDO_JOVEN_V1: {len(Rf)} | APALANCADO_V1: {len(Ra)} | MOMENTUM_REGIMEN_V1: {len(Rm) if Rm is not None else '—'}")
