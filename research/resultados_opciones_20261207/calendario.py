"""Calendario de resultados para la temporada de enero–febrero de 2027 (universo con opciones), 07/12/2026.
Fecha prevista = fecha oficial (8-K 2.02) del mismo trimestre del año anterior + 364 días (mismo día de la semana).
Validación: prever oct–nov 2026 desde oct–nov 2025 y comparar con lo real."""
import sqlite3
import numpy as np, pandas as pd
uni = set(r[0] for r in sqlite3.connect("/home/claude/hc/eod.sqlite").execute("select distinct ticker from snap"))
f = pd.read_csv("/home/claude/sec_data/edgar_filings.csv.gz", dtype=str)
e = f[(f.form == "8-K") & f["items"].fillna("").str.contains("2.02", regex=False) & f.ticker.isin(uni)].copy()
e["et"] = pd.to_datetime(e.acceptance, utc=True).dt.tz_convert("America/New_York")
e["d"] = pd.to_datetime(e.et.dt.date); e["despues"] = (e.et.dt.hour * 60 + e.et.dt.minute) >= 16 * 60
e = e.sort_values("et").drop_duplicates(["ticker", "d"])
def season(df, a, b):       # primera presentación de cada valor en la ventana
    return df[(df.d >= a) & (df.d <= b)].sort_values("d").drop_duplicates("ticker").set_index("ticker")
# validación
prev = season(e, "2025-10-01", "2025-12-05"); real = season(e, "2026-10-01", "2026-12-05")
j = prev.join(real, lsuffix="_prev", rsuffix="_real", how="inner")
err = ((j.d_prev + pd.Timedelta(days=364)) - j.d_real).dt.days
print(f"validación oct–nov 2026: {len(j)} valores | error exacto {np.mean(err == 0)*100:.0f} %, ≤ 3 días {np.mean(err.abs() <= 3)*100:.0f} %,"
      f" ≤ 7 días {np.mean(err.abs() <= 7)*100:.0f} % | misma hora (antes/después) {np.mean(j.despues_prev == j.despues_real)*100:.0f} %")
print("sin dato el año anterior:", len(set(real.index) - set(prev.index)), "valores")
# previsión 2027
base = season(e, "2026-01-05", "2026-03-15")
cal = pd.DataFrame({"ticker": base.index, "fecha_2026": base.d.dt.strftime("%Y-%m-%d"),
                    "fecha_prevista_2027": (base.d + pd.Timedelta(days=364)).dt.strftime("%Y-%m-%d"),
                    "momento": np.where(base.despues, "después del cierre", "antes de la apertura")}).sort_values("fecha_prevista_2027")
cal.to_csv("ops/calendario_resultados_2027_T1.csv", index=False)
print(f"\ncalendario ene–mar 2027: {len(cal)} valores del universo")
w = pd.to_datetime(cal.fecha_prevista_2027).dt.to_period("W").value_counts().sort_index()
print(w.to_string())
