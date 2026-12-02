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
import zipfile

import pandas as pd

from .data import CANON_Q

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
    done = {**_done(e_con), **_done(i_con)}
    try:
        assets = _archive_assets()
    except Exception as ex:  # sin red o sin gh: se sigue con lo que haya
        print(f"HISTORIA: no se pudo listar GitHub ({type(ex).__name__}); se usa la caché existente")
        return
    todo = [a for a in assets if done.get((a["kind"], a["key"])) != a["name"]]
    if verbose:
        print(f"HISTORIA: {len(assets)} archivos en GitHub, {len(todo)} por descargar")
    for a in todo:
        with tempfile.TemporaryDirectory() as td:
            zp = os.path.join(td, "z.zip")
            try:
                _download(a["id"], zp)
                zf = zipfile.ZipFile(zp)
                prefix = "scanner_" if a["kind"] == "week" else "scanner_intraday"
                names = [n for n in zf.namelist() if os.path.basename(n).startswith(prefix) and n.endswith(".sqlite")]
                if a["kind"] == "week":
                    names = [n for n in names if not os.path.basename(n).startswith("scanner_intraday")]
                if not names:
                    raise RuntimeError("sin base del Scanner")
                zf.extract(names[0], td)
                src = sqlite3.connect(os.path.join(td, names[0]))
                if a["kind"] == "week":
                    df = pd.read_sql(CANON_Q, src)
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
                    df = pd.read_sql("select ticker, captured_at_utc, current_price from scanner_snapshots", src)
                    con, table = i_con, "px"          # duplicados (resubidas) se quitan al leer
                src.close()
                df.to_sql(table, con, if_exists="append", index=False)
                con.execute("insert or replace into done values (?,?,?)", (a["kind"], a["key"], a["name"]))
                con.commit()
                if verbose:
                    print(f"HISTORIA: {a['name']} → {len(df)} filas")
            except Exception as ex:
                print(f"HISTORIA: fallo en {a['name']}: {type(ex).__name__}: {str(ex)[:120]}")
    e_con.close(); i_con.close()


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
