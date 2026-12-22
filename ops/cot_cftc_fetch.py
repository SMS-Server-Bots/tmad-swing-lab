"""Descarga los informes COT de la CFTC (públicos, semanales): materias primas (disaggregated) y financieros (TFF), solo futuros.
Uso: python cot_cftc_fetch.py --out <carpeta> [--desde 2015]. Valida que cada ZIP se abre y trae filas."""
from __future__ import annotations

import argparse, datetime as dt, io, os, sys, time, urllib.request, zipfile

BASE = "https://www.cftc.gov/files/dea/history/{pre}_txt_{y}.zip"


def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--desde", type=int, default=2017)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); bad = 0
    for pre in ("fut_disagg", "fut_fin"):
        for y in range(a.desde, dt.date.today().year + 1):
            url = BASE.format(pre=pre, y=y)
            for k in range(3):
                try:
                    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                    b = urllib.request.urlopen(req, timeout=60).read(); z = zipfile.ZipFile(io.BytesIO(b))
                    n = z.read(z.namelist()[0]).count(b"\n")
                    if n < 100:
                        raise ValueError(f"solo {n} filas")
                    with open(os.path.join(a.out, f"{pre}_{y}.zip"), "wb") as f:
                        f.write(b)
                    print(f"OK {pre} {y}: {n:,} filas", flush=True); break
                except Exception as e:  # noqa: BLE001
                    if k == 2:
                        bad += 1; print(f"FALLO {pre} {y}: {type(e).__name__}: {str(e)[:120]}", flush=True)
                    time.sleep(3)
    print("COT_CFTC", "OK" if not bad else f"{bad} fallos"); return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
