"""¿Qué añade el Scanner a los efectos robustos de precio y volumen? (03/12/2026, fijado antes de mirar)
Eventos (Massive, valores líquidos del universo TMAD, 22/07–20/11/2026), entrada en la apertura siguiente, exceso a 20 sesiones
frente a valores de igual volatilidad y tamaño. Signo + = a favor de la lectura del evento.
S1 «debilidad con volumen» (SPIKE_FADE ∪ DEBILIDAD) → BAJA. Hipótesis sobre el Scanner ese día:
   a) con CALL SURGE (z ≥ 2) cae MÁS (compradores de calls atrapados)
   b) option_signal bajista (Call Selling / Put Buying) cae más que alcista (Call Buying / Put Selling)
   c) GEX total negativo cae más (sin colchón de los creadores de mercado)
   d) IV subiendo ese día (iv_change > 0) — sin dirección prevista
S2 REBOTE_CALLS (momentum 10 % más bajo + CALL SURGE) → SUBE, según cómo cerró el día:
   cierre fuerte (≥ 70 % del rango) debería rebotar más que cierre débil (que sería un rebote fallido)."""
import sys
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *
from swing_lab import history as H

he, _ = H.load("/home/claude/hc")
e = he.drop_duplicates(["ticker", "trade_date"])
def mat(col, num=True):
    x = e.pivot(index="trade_date", columns="ticker", values=col)
    if num: x = x.apply(pd.to_numeric, errors="coerce")
    return x.reindex(index=C.index, columns=C.columns)
cz, pz, mom = mat("otm_call_volume_z"), mat("otm_put_volume_z"), mat("momentum_score")
gex, ivc = mat("total_gex"), mat("iv_change")
osig = mat("option_signal", num=False)
intmad = cz.notna() | mom.notna()
momq = mom.rank(axis=1, pct=True)
r20 = np.log(C / C.shift(20)); q20 = r20.where(liq).rank(axis=1, pct=True)
win = pd.DataFrame(np.broadcast_to(((C.index >= "2026-07-22") & (C.index <= "2026-11-20"))[:, None], C.shape), index=C.index, columns=C.columns)
sp = (dz >= 3) & (vr >= 3) & (cl < 0.7) & liq
deb = (dz >= 1) & (vr >= 2) & (cl < 0.7) & liq & ((q20 <= 0.2) | (q20 >= 0.8))
weak = (sp | deb) & intmad & win
print("S1 debilidad con volumen en el universo TMAD (signo + = cae más que sus pares)")
study("  todos", weak, -1)
study("  a) con CALL SURGE (z ≥ 2)", weak & (cz >= 2), -1)
study("     sin CALL SURGE (z < 2)", weak & (cz < 2), -1)
study("  b) option_signal bajista", weak & osig.isin(["Call Selling", "Put Buying"]), -1)
study("     option_signal alcista", weak & osig.isin(["Call Buying", "Put Selling"]), -1)
study("     option_signal neutral", weak & (osig == "Neutral"), -1)
study("  c) GEX total < 0", weak & (gex < 0), -1)
study("     GEX total ≥ 0", weak & (gex >= 0), -1)
study("  d) IV subiendo (iv_change > 0)", weak & (ivc > 0), -1)
study("     IV bajando o igual", weak & (ivc <= 0), -1)
print("\nMismo universo y ventana, fuera de eventos: base del universo TMAD (signo + = cae)")
study("  universo TMAD, cualquier día", intmad & win & liq, -1)
print("\nS2 REBOTE_CALLS según el cierre del día (signo + = sube más que sus pares)")
rb = (momq <= 0.1) & (cz >= 2) & liq & win
study("  todos", rb, 1)
study("  cierre fuerte (≥ 70 % del rango)", rb & (cl >= 0.7), 1)
study("  cierre débil (< 70 %)", rb & (cl < 0.7), 1)
study("  día de subida", rb & (dz > 0), 1)
study("  día de bajada", rb & (dz <= 0), 1)
