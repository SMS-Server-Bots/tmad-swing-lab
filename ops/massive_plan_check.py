"""¿Qué incluye el plan actual de Massive? (11/12/2026) — solo lectura, gratis, ~10 consultas.

Uso en el VPS (PowerShell, en la carpeta ops de este repo):
    python massive_plan_check.py
La clave se lee de la variable de usuario MASSIVE_API_KEY (o se pide por teclado SIN mostrarla). Nunca se escribe en
disco, en la URL ni en la salida: va en la cabecera Authorization. Solo se imprime si cada tipo de dato responde.
"""
from __future__ import annotations

import datetime as dt
import getpass
import json
import os
import urllib.error
import urllib.request

BASE = "https://api.massive.com"


def _key() -> str:
    k = os.environ.get("MASSIVE_API_KEY", "").strip()
    if not k:
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as h:
                k = str(winreg.QueryValueEx(h, "MASSIVE_API_KEY")[0]).strip()
        except Exception:
            k = ""
    return k or getpass.getpass("Clave de Massive (no se muestra): ").strip()


def get(path: str, key: str) -> tuple[int, dict]:
    req = urllib.request.Request(BASE + path, headers={"Authorization": "Bearer " + key, "Accept": "application/json",
                                                       "User-Agent": "tmad-swing-lab/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        try:
            body = json.loads(e.read().decode("utf-8") or "{}")
        except Exception:
            body = {}
        return e.code, body
    except Exception as e:
        return 0, {"error": type(e).__name__}


def main() -> None:
    key = _key()
    if not key:
        print("Sin clave: no se puede comprobar."); return
    hoy = dt.date.today()
    ayer = hoy - dt.timedelta(days=1 if hoy.weekday() not in (0, 6) else (3 if hoy.weekday() == 0 else 2))
    hace = (hoy - dt.timedelta(days=10)).isoformat()
    # contrato de referencia: el primer put de SPY que vence dentro de 7–30 días
    st, b = get(f"/v3/reference/options/contracts?underlying_ticker=SPY&contract_type=put"
                f"&expiration_date.gte={(hoy + dt.timedelta(days=7)).isoformat()}"
                f"&expiration_date.lte={(hoy + dt.timedelta(days=30)).isoformat()}&limit=1", key)
    opt = (b.get("results") or [{}])[0].get("ticker") if st == 200 else None
    pruebas = [
        ("Acciones: diario agrupado (lo que ya usa el laboratorio)", f"/v2/aggs/grouped/locale/us/market/stocks/{ayer.isoformat()}?adjusted=true"),
        ("Acciones: operaciones una a una", "/v3/trades/SPY?limit=1"),
        ("Acciones: cotizaciones (horquilla)", "/v3/quotes/SPY?limit=1"),
        ("Opciones: lista de contratos (referencia)", None),
    ]
    print(f"Comprobación del plan de Massive ({hoy.isoformat()})\n")
    for nombre, path in pruebas:
        if path is None:
            print(f"  {'SÍ' if opt else 'NO':<3} {nombre}" + ("" if opt else f"  (código {st})"))
            continue
        s, body = get(path, key)
        ok = s == 200 and (body.get("results") is not None or body.get("status") in ("OK", "DELAYED"))
        print(f"  {'SÍ' if ok else 'NO':<3} {nombre}  (código {s})")
    if opt:
        for nombre, path in (
            ("Opciones: barras diarias del contrato", f"/v2/aggs/ticker/{opt}/range/1/day/{hace}/{hoy.isoformat()}"),
            ("Opciones: foto de la cadena (IV, griegas, OI)", "/v3/snapshot/options/SPY?limit=1"),
            ("Opciones: OPERACIONES una a una (plan Developer o superior)", f"/v3/trades/{opt}?limit=1"),
            ("Opciones: COTIZACIONES (plan Advanced)", f"/v3/quotes/{opt}?limit=1"),
        ):
            s, body = get(path, key)
            ok = s == 200 and body.get("results") is not None
            print(f"  {'SÍ' if ok else 'NO':<3} {nombre}  (código {s})")
    print("\nCopia estas líneas en el chat (no contienen la clave).")


if __name__ == "__main__":
    main()
