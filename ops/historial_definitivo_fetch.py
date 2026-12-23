"""Descarga (solo GET) el historial de ~30 sesiones de la ficha de cada valor de tmad.app: la etiqueta DEFINITIVA de
GEX Activity (surge/fade), señal, GEX total, momentum, IV z y cierre por sesión.

Por qué: la foto de cierre del Scanner no lleva la etiqueta definitiva de esa sesión (research/surge_nocturno_20261222).
Usa el cliente y la sesión del propio Data Bot. No escribe cookies ni toca el bot. ~10 min para ~930 valores.
Salida: <out>/historial_definitivo_<fecha>.csv.gz y <out>/historial_definitivo_<fecha>.json (estado por valor).
"""
from __future__ import annotations

import argparse, csv, datetime as dt, gzip, json, os, sys, time

CAMPOS = ["date", "isLive", "closePrice", "changePercent", "unusualFlowSignal", "signal", "totalGex", "momentumScore",
          "trend", "ivZSpread", "otmCallVolumeZ", "otmPutVolumeZ"]


def filas(ticker: str, payload: dict, cap: str) -> list[list]:
    h = ((payload or {}).get("data") or {}).get("history") or []
    return [[ticker, cap, str(r.get("date") or "")[:10]] + [r.get(k) for k in CAMPOS[1:]] for r in h if isinstance(r, dict)]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--install-root", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--tickers", default=""); ap.add_argument("--sleep", type=float, default=0.3)
    a = ap.parse_args()
    root = os.path.abspath(a.install_root)
    for k, v in (("TMAD_INSTALL_ROOT", root), ("TMAD_CONFIG_DIR", os.path.join(root, "02_CONFIG")),
                 ("TMAD_DATA_DIR", os.path.join(root, "03_DATOS")), ("TMAD_RUNTIME_DIR", os.path.join(root, "04_RUNTIME"))):
        os.environ.setdefault(k, v)
    sys.path.insert(0, os.path.join(root, "01_PROGRAMAS", "data_bot"))
    sys.path.insert(1, os.path.dirname(os.path.abspath(__file__)))
    import tmad_client as T  # noqa: E402
    from config import STOCK_DETAIL_URL_TEMPLATE  # noqa: E402
    from capturar_intradia_1min import find_rows  # noqa: E402

    os.makedirs(a.out, exist_ok=True)
    client = T.make_client()
    if a.tickers.strip():
        tk = [t.strip().upper() for t in a.tickers.split(",") if t.strip()]
    else:
        payload, _ = T.fetch_scanner(client)
        tk = sorted({str(r.get("ticker") or r.get("symbol")).upper() for r in find_rows(payload) if (r.get("ticker") or r.get("symbol"))})
    print(f"Universo: {len(tk)} valores", flush=True)
    base = os.path.join(a.out, "historial_definitivo_" + dt.datetime.now().strftime("%Y%m%d"))
    estado, n, seguidos = {}, 0, 0
    with gzip.open(base + ".csv.gz", "wt", newline="", encoding="utf-8") as gz:
        w = csv.writer(gz); w.writerow(["ticker", "captured_at_utc"] + CAMPOS)
        for i, t in enumerate(tk, 1):
            try:
                p, _ = T.fetch_json_with_retries(client, STOCK_DETAIL_URL_TEMPLATE.format(ticker=t), retries=4)
                r = filas(t, p, dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
                w.writerows(r); n += len(r); estado[t] = len(r); seguidos = 0
            except Exception as e:  # noqa: BLE001
                estado[t] = type(e).__name__; seguidos += 1
                if seguidos >= 15:
                    print("15 fallos seguidos: paro (¿sesión caducada o límite de peticiones?)", flush=True); break
            if i % 100 == 0 or i == len(tk):
                print(f"  {i}/{len(tk)} valores, {n:,} filas", flush=True)
            time.sleep(a.sleep)
    with open(base + ".json", "w", encoding="utf-8") as f:
        json.dump(estado, f)
    ok = sum(isinstance(v, int) and v > 0 for v in estado.values())
    print("AVISO: la ultima sesion solo es definitiva si se captura despues de las 18:30 de Nueva York (00:30 Madrid)")
    print(f"HISTORIAL_DEFINITIVO {ok}/{len(tk)} valores, {n:,} filas")
    return 0 if ok >= 0.8 * len(tk) else 1


if __name__ == "__main__":
    sys.exit(main())
