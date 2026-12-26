"""Historia completa para el laboratorio desde las releases de GitHub de tmad-dual-bot.

En el VPS, 03_DATOS/data_bot/db/archive solo guarda unas pocas semanas: el TOP10 se entrenaba con ~20 sesiones
(todas de la caída de noviembre) y salía «todo corto al 94 %». Este módulo mantiene una caché compacta:
  history_cache/eod.sqlite    foto canónica de cierre (último run profundo con éxito) de cada ZIP semanal
  history_cache/intra.sqlite  fotos intradía (ticker, hora, precio) de cada ZIP diario intraday_<fecha>.zip
Cada ZIP se descarga una vez a un temporal, se extrae lo necesario y se borra. Las siguientes ejecuciones solo bajan
lo nuevo. Requiere `gh` con sesión (la misma que usa el backup).
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
import subprocess
import tempfile
import shutil
import zipfile

import numpy as np
import pandas as pd

from .data import CANON_Q, NYSE_HOLIDAYS

REPO = "SMS-Server-Bots/tmad-dual-bot"
FIRST_MONTH = "2026-07"


def _gh(path: str):
    return json.loads(subprocess.check_output(["gh", "api", path], text=True))


def _download(asset_id: int, dest: str) -> None:
    with open(dest, "wb") as f:
        subprocess.run(["gh", "api", "-H", "Accept: application/octet-stream",
                        f"repos/{REPO}/releases/assets/{asset_id}"], stdout=f, check=True)


def _archive_assets() -> list[dict]:
    tags = []
    page = 1
    while True:
        rel = _gh(f"repos/{REPO}/releases?per_page=100&page={page}")
        if not rel:
            break
        tags += [r["tag_name"] for r in rel if re.fullmatch(r"tmad-data-archive-\d{4}-\d{2}", r["tag_name"])
                 and r["tag_name"][-7:] >= FIRST_MONTH]
        page += 1
    out = []
    for t in sorted(tags):
        for a in _gh(f"repos/{REPO}/releases/tags/{t}")["assets"]:
            m = re.search(r"__(\d{4}-W\d{2})\.zip$", a["name"]) or re.search(r"intraday_(\d{4}-\d{2}-\d{2})\.zip$", a["name"])
            if m:
                out.append({"id": a["id"], "name": a["name"], "key": m.group(1), "updated": a["updated_at"],
                            "kind": "week" if "W" in m.group(1) else "intraday"})
    # si un mismo periodo se subió varias veces, la última
    best = {}
    for a in out:
        k = (a["kind"], a["key"])
        if k not in best or a["updated"] > best[k]["updated"]:
            best[k] = a
    return sorted(best.values(), key=lambda a: (a["kind"], a["key"]))


def _done(con: sqlite3.Connection) -> dict:
    con.execute("create table if not exists done(kind text, key text, asset text, primary key(kind, key))")
    return {(k, key): a for k, key, a in con.execute("select kind, key, asset from done")}


def sync(cache_dir: str, verbose: bool = True) -> None:
    os.makedirs(cache_dir, exist_ok=True)
    eod_db, intra_db = os.path.join(cache_dir, "eod.sqlite"), os.path.join(cache_dir, "intra.sqlite")
    e_con, i_con = sqlite3.connect(eod_db), sqlite3.connect(intra_db)
    o_con = sqlite3.connect(os.path.join(cache_dir, "oi.sqlite"))
    done = {**_done(e_con), **_done(i_con)}
    done_oi = _done(o_con)
    try:
        assets = _archive_assets()
    except Exception as ex:  # sin red o sin gh: se sigue con lo que haya
        print(f"HISTORIA: no se pudo listar GitHub ({type(ex).__name__}); se usa la caché existente")
        return
    todo = []
    for a in assets:
        need_main = done.get((a["kind"], a["key"])) != a["name"]
        need_oi = a["kind"] == "intraday" and done_oi.get(("oi", a["key"])) != a["name"]
        need_gx = a["kind"] == "intraday" and done_oi.get(("gx1", a["key"])) != a["name"]
        if need_main or need_oi or need_gx:
            todo.append((a, need_main, need_oi, need_gx))
    if verbose:
        print(f"HISTORIA: {len(assets)} archivos en GitHub, {len(todo)} por descargar")
    for a, need_main, need_oi, need_gx in todo:
        # Windows no deja borrar un archivo abierto: el zip y las bases se cierran siempre y la carpeta temporal se
        # borra sin que un resto bloqueado pueda tumbar el proceso (04/12: TemporaryDirectory fallaba en cada archivo).
        td = tempfile.mkdtemp(prefix="tmad_hist_")
        try:
            zp = os.path.join(td, "z.zip")
            try:
                _download(a["id"], zp)
            except Exception as ex:
                print(f"HISTORIA: fallo al descargar {a['name']}: {type(ex).__name__}: {str(ex)[:120]}")
                continue
            try:
                with zipfile.ZipFile(zp) as zf:
                    if need_main:
                        try:
                            n = _main_part(a, zf, td, e_con, i_con)
                            if verbose:
                                print(f"HISTORIA: {a['name']} → {n} filas")
                        except Exception as ex:
                            print(f"HISTORIA: fallo en {a['name']}: {type(ex).__name__}: {str(ex)[:120]}")
                    if need_oi:
                        try:
                            n = _oi_part(a, zf, td, o_con)
                            if verbose:
                                print(f"HISTORIA: OI {a['key']} → {n} filas")
                        except Exception as ex:
                            print(f"HISTORIA: fallo OI en {a['name']}: {type(ex).__name__}: {str(ex)[:120]}")
                    if need_gx:
                        try:
                            n = _gx_part(a, zf, td, o_con)
                            if verbose:
                                print(f"HISTORIA: GEX 1ª pasada {a['key']} → {n} valores")
                        except Exception as ex:
                            print(f"HISTORIA: fallo GEX en {a['name']}: {type(ex).__name__}: {str(ex)[:120]}")
            except zipfile.BadZipFile as ex:
                print(f"HISTORIA: zip dañado {a['name']}: {str(ex)[:120]}")
        finally:
            shutil.rmtree(td, ignore_errors=True)
    e_con.close(); i_con.close(); o_con.close()


def _main_part(a, zf, td, e_con, i_con) -> int:
    prefix = "scanner_" if a["kind"] == "week" else "scanner_intraday"
    names = [n for n in zf.namelist() if os.path.basename(n).startswith(prefix) and n.endswith(".sqlite")]
    if a["kind"] == "week":
        names = [n for n in names if not os.path.basename(n).startswith("scanner_intraday")]
    if not names:
        raise RuntimeError("sin base del Scanner")
    zf.extract(names[0], td)
    src = sqlite3.connect(os.path.join(td, names[0]))
    try:
        if a["kind"] == "week":
            df = pd.read_sql(CANON_Q, src)
        else:
            df = pd.read_sql("select ticker, captured_at_utc, current_price from scanner_snapshots", src)
    finally:
        src.close()
    if a["kind"] == "week":
        df = df.loc[:, ~df.columns.duplicated()].drop(columns=["id"], errors="ignore")
        con, table = e_con, "snap"
        if len(df):
            existing = {r[1] for r in con.execute("pragma table_info(snap)")} if con.execute(
                "select 1 from sqlite_master where name='snap'").fetchone() else None
            if existing is not None:
                for c in set(df.columns) - existing:
                    con.execute(f'alter table snap add column "{c}"')
                con.execute(f"delete from snap where trade_date in ({','.join('?' * df.trade_date.nunique())})",
                            tuple(df.trade_date.unique()))
    else:
        con, table = i_con, "px"          # duplicados (resubidas) se quitan al leer
    df.to_sql(table, con, if_exists="append", index=False)
    con.execute("insert or replace into done values (?,?,?)", (a["kind"], a["key"], a["name"]))
    con.commit()
    return len(df)


def _oi_part(a, zf, td, con) -> int:
    """OI por strike de la PRIMERA foto GEX de cada valor en el día (el OI no cambia durante la sesión)."""
    names = [n for n in zf.namelist() if os.path.basename(n).startswith("gex_intraday") and n.endswith(".sqlite")]
    if not names:
        raise RuntimeError("sin base GEX")
    zf.extract(names[0], td)
    src = sqlite3.connect(os.path.join(td, names[0]))
    try:
        src.execute("create temp table k as select ticker, min(captured_at_utc) t from gex_levels group by ticker")
        df = pd.read_sql("select ticker, captured_at_utc, current_price, strike, call_oi, put_oi from gex_levels "
                         "where (ticker, captured_at_utc) in (select ticker, t from k)", src)
    finally:
        src.close()
    for c in ("current_price", "strike", "call_oi", "put_oi"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df[(df.call_oi.fillna(0) > 0) | (df.put_oi.fillna(0) > 0)]
    df["day"] = a["key"]
    if con.execute("select 1 from sqlite_master where name='lv'").fetchone():
        con.execute("delete from lv where day=?", (a["key"],))
    df.to_sql("lv", con, if_exists="append", index=False)
    con.execute("insert or replace into done values (?,?,?)", ("oi", a["key"], a["name"]))
    con.commit()
    return len(df)


def _et_minutes(ts_utc: pd.Series) -> pd.Series:
    """Minuto del día en Nueva York (con tz si está disponible; si no, UTC−5)."""
    try:
        et = ts_utc.dt.tz_convert("America/New_York")
    except Exception:
        et = ts_utc - pd.Timedelta(hours=5)
    return et.dt.hour * 60 + et.dt.minute


def _gx_part(a, zf, td, con) -> int:
    """Para H3H4_V1: en la PRIMERA pasada GEX del día (09:30–16:00 Nueva York), por valor: suma de |GEX| por strike y el
    strike OTM (≥ 3 %) con mayor subida de GEX (calls) y con mayor bajada (puts) frente a la pasada anterior."""
    names = [n for n in zf.namelist() if os.path.basename(n).startswith("gex_intraday") and n.endswith(".sqlite")]
    if not names:
        raise RuntimeError("sin base GEX")
    zf.extract(names[0], td)
    src = sqlite3.connect(os.path.join(td, names[0]))
    try:
        g = pd.read_sql("select ticker, captured_at_utc, current_price, strike, gex, gex_change_abs from gex_levels", src)
    finally:
        src.close()
    for c in ("current_price", "strike", "gex", "gex_change_abs"):
        g[c] = pd.to_numeric(g[c], errors="coerce")
    ts = pd.to_datetime(g.captured_at_utc, utc=True, format="ISO8601")
    etm = _et_minutes(ts)
    g = g[(etm >= 570) & (etm < 960)].copy()
    rows = []
    if len(g):
        ts = pd.to_datetime(g.captured_at_utc, utc=True, format="ISO8601")
        g["run"] = (ts.dt.hour * 60 + ts.dt.minute - 35) // 60
        g = g[g.run == g.run.min()]
        first = g.groupby("ticker").captured_at_utc.transform("min")
        g = g[g.captured_at_utc == first]
        for (t, cap), x in g.groupby(["ticker", "captured_at_utc"]):
            px = x.current_price.iloc[0]
            if not (px and np.isfinite(px)):
                continue
            otm = x.strike / px - 1
            c, p = x[(otm >= 0.03) & (x.gex_change_abs > 0)], x[(otm <= -0.03) & (x.gex_change_abs < 0)]
            ci = c.gex_change_abs.idxmax() if c.gex_change_abs.notna().any() else None
            pi = p.gex_change_abs.idxmin() if p.gex_change_abs.notna().any() else None
            rows.append(dict(ticker=t, day=a["key"], captured_at_utc=cap, price=px, tot_abs=float(x.gex.abs().sum()),
                             c_strike=x.strike.get(ci, np.nan), c_chg=x.gex_change_abs.get(ci, np.nan),
                             p_strike=x.strike.get(pi, np.nan), p_chg=x.gex_change_abs.get(pi, np.nan)))
    df = pd.DataFrame(rows, columns=["ticker", "day", "captured_at_utc", "price", "tot_abs", "c_strike", "c_chg", "p_strike", "p_chg"])
    if con.execute("select 1 from sqlite_master where name='gx1'").fetchone():
        con.execute("delete from gx1 where day=?", (a["key"],))
    df.to_sql("gx1", con, if_exists="append", index=False)
    con.execute("insert or replace into done values (?,?,?)", ("gx1", a["key"], a["name"]))
    con.commit()
    return len(df)


def load_gx1(cache_dir: str) -> pd.DataFrame:
    p = os.path.join(cache_dir, "oi.sqlite")
    if not os.path.exists(p):
        return pd.DataFrame()
    con = sqlite3.connect(p)
    try:
        if not con.execute("select 1 from sqlite_master where name='gx1'").fetchone():
            return pd.DataFrame()
        g = pd.read_sql("select * from gx1", con)
        return g[~g.day.isin(NYSE_HOLIDAYS)].reset_index(drop=True)
    finally:
        con.close()


def load_oi(cache_dir: str) -> pd.DataFrame:
    p = os.path.join(cache_dir, "oi.sqlite")
    if not os.path.exists(p):
        return pd.DataFrame()
    con = sqlite3.connect(p)
    try:
        if not con.execute("select 1 from sqlite_master where name='lv'").fetchone():
            return pd.DataFrame()
        o = pd.read_sql("select ticker, day, captured_at_utc, current_price, strike, call_oi, put_oi from lv", con)
        return o[~o.day.isin(NYSE_HOLIDAYS)].reset_index(drop=True)
    finally:
        con.close()


def load(cache_dir: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    eod, intra = pd.DataFrame(), pd.DataFrame()
    p = os.path.join(cache_dir, "eod.sqlite")
    if os.path.exists(p):
        con = sqlite3.connect(p)
        if con.execute("select 1 from sqlite_master where name='snap'").fetchone():
            eod = pd.read_sql("select * from snap", con)
        con.close()
    p = os.path.join(cache_dir, "intra.sqlite")
    if os.path.exists(p):
        con = sqlite3.connect(p)
        if con.execute("select 1 from sqlite_master where name='px'").fetchone():
            intra = pd.read_sql("select ticker, captured_at_utc, current_price from px", con).drop_duplicates()
        con.close()
    return eod, intra
