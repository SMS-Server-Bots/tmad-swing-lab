"""Descarga los «Insider Transactions Data Sets» trimestrales de la SEC (formularios 3, 4 y 5 ya estructurados: compras y
ventas de directivos, consejeros y accionistas de ≥ 10 %). Sin clave; la SEC exige User-Agent con nombre y correo.

    python sec_insider_fetch.py --ua "Nombre correo@dominio" --out C:\\...\\edgar

Baja de 2024 T4 en adelante los trimestres publicados (los que aún no existen se saltan).
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import time
import urllib.error
import urllib.request

URL = "https://www.sec.gov/files/structureddata/data/insider-transactions-data-sets/{y}q{q}_form345.zip"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ua", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    today = dt.date.today()
    y, q = 2024, 4
    while (y, q) <= (today.year, (today.month - 1) // 3 + 1):
        name = f"{y}q{q}_form345.zip"; dst = os.path.join(a.out, name)
        if os.path.exists(dst) and os.path.getsize(dst) > 1_000_000:
            print("ya está", name)
        else:
            try:
                req = urllib.request.Request(URL.format(y=y, q=q), headers={"User-Agent": a.ua})
                with urllib.request.urlopen(req, timeout=120) as r, open(dst, "wb") as f:
                    f.write(r.read())
                print("bajado", name, os.path.getsize(dst) // 1_000_000, "MB")
            except urllib.error.HTTPError as e:
                print("no publicado aún" if e.code == 404 else f"error {e.code}", name)
            time.sleep(1)
        y, q = (y + 1, 1) if q == 4 else (y, q + 1)


if __name__ == "__main__":
    main()
