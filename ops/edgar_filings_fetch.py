"""Descarga desde SEC EDGAR las presentaciones de los valores de ops/edgar_eventos.csv y ops/edgar_universo.csv (todos los
líquidos de 2 años): dilución y catalizadores (S-1/S-3/424B, 8-K…) y fechas oficiales de resultados (8-K, item 2.02).

Fuentes públicas y gratuitas de la SEC (sin clave):
  https://www.sec.gov/files/company_tickers.json            ticker → CIK
  https://data.sec.gov/submissions/CIK##########.json       presentaciones recientes de cada empresa
La SEC exige un User-Agent con nombre y correo de contacto (--ua) y como máximo 10 peticiones por segundo (se usan 5).

    python edgar_filings_fetch.py --ua "Nombre Apellido correo@dominio" --out C:\\...\\edgar

Salida: edgar_filings.csv.gz (ticker, cik, form, filing_date, acceptance, items, description) y edgar_status.json.
Reanudable: si se corta, al relanzarlo solo pide las empresas que faltan.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import os
import sys
import time
import urllib.error
import urllib.request

FORMS = {"S-1", "S-1/A", "S-3", "S-3/A", "S-3ASR", "F-1", "F-1/A", "F-3", "F-3/A", "F-3ASR", "424B1", "424B2", "424B3",
         "424B4", "424B5", "424B7", "8-K", "8-K/A", "6-K", "10-Q", "10-K", "20-F", "SC 13D", "SC 13G", "SC 13D/A",
         "SC 13G/A", "EFFECT", "S-8", "D", "PRE 14A", "DEF 14A", "424H", "FWP"}


def get(url: str, ua: str, tries: int = 4) -> bytes:
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept-Encoding": "identity"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise
            time.sleep(2 * (k + 1))
        except Exception:
            time.sleep(2 * (k + 1))
    raise RuntimeError(f"sin respuesta: {url}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ua", required=True, help='User-Agent exigido por la SEC: "Nombre correo@dominio"')
    ap.add_argument("--out", required=True)
    here = os.path.dirname(os.path.abspath(__file__))
    ap.add_argument("--events", nargs="+", default=[os.path.join(here, "edgar_eventos.csv"), os.path.join(here, "edgar_universo.csv")])
    ap.add_argument("--since", default="2024-09-01")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    tickers = sorted({row["ticker"].upper() for f in a.events if os.path.exists(f)
                      for row in csv.DictReader(open(f, encoding="utf-8"))})
    m = json.loads(get("https://www.sec.gov/files/company_tickers.json", a.ua))
    cik = {v["ticker"].upper(): int(v["cik_str"]) for v in m.values()}
    out = os.path.join(a.out, "edgar_filings.csv.gz")
    status_p = os.path.join(a.out, "edgar_status.json")
    status = json.load(open(status_p)) if os.path.exists(status_p) else {"done": [], "sin_cik": [], "error": {}}
    done = set(status["done"]) | set(status["sin_cik"])
    pending = [t for t in tickers if t not in done]
    print(f"Valores: {len(tickers)} | ya hechos {len(tickers) - len(pending)} | pendientes {len(pending)}", flush=True)
    new = not os.path.exists(out)
    with gzip.open(out, "at", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["ticker", "cik", "form", "filing_date", "acceptance", "items", "description"])
        for i, t in enumerate(pending, 1):
            c = cik.get(t) or cik.get(t.replace(".", "-"))
            if not c:
                status["sin_cik"].append(t); continue
            try:
                d = json.loads(get(f"https://data.sec.gov/submissions/CIK{c:010d}.json", a.ua))
                blocks = [d.get("filings", {}).get("recent", {})]
                for f in d.get("filings", {}).get("files", []):          # histórico más antiguo, solo si hace falta
                    if f.get("filingTo", "") >= a.since:
                        blocks.append(json.loads(get("https://data.sec.gov/submissions/" + f["name"], a.ua))); time.sleep(0.2)
                n = 0
                for b in blocks:
                    for k in range(len(b.get("form", []))):
                        form, fd = b["form"][k], b["filingDate"][k]
                        if fd < a.since or form not in FORMS:
                            continue
                        w.writerow([t, c, form, fd, b.get("acceptanceDateTime", [""] * (k + 1))[k],
                                    b.get("items", [""] * (k + 1))[k], b.get("primaryDocDescription", [""] * (k + 1))[k]])
                        n += 1
                status["done"].append(t)
            except Exception as e:
                status["error"][t] = type(e).__name__
            if i % 50 == 0:
                fh.flush(); json.dump(status, open(status_p, "w")); print(f"[{i}/{len(pending)}] {t}", flush=True)
            time.sleep(0.2)
    json.dump(status, open(status_p, "w"))
    print("FIN", {k: len(v) for k, v in status.items()}, flush=True)


if __name__ == "__main__":
    main()
