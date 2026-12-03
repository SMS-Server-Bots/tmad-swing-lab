"""Robustez de T1 (sobreextensión con cierre bajo el VWAP) y T2a (volumen raro en el apalancado alcista confirma la subida)."""
import sys, io, contextlib
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
src = open("research/ideas_modulos_20261203/ideas.py").read().split('print("\\nT3')[0]
with contextlib.redirect_stdout(io.StringIO()):
    exec(src)
sp = (dz >= 3) & (vr >= 3) & (cl < 0.7) & liq
t1a = ext & (C < VW)
print("T1a desglose (signo + = cae más que sus pares)")
study("  T1a sin los eventos de SPIKE_FADE", t1a & ~sp, -1)
study("  SPIKE_FADE con cierre bajo el VWAP", sp & (C < VW), -1)
study("  SPIKE_FADE con cierre sobre el VWAP", sp & (C >= VW), -1)
study("  subida ≥ 3σ con vol ≥ 3× y cierre bajo el VWAP (sin exigir +7 %)", (dz >= 3) & (vr >= 3) & (C < VW) & liq, -1)
study("  subida ≥ 1σ con vol ≥ 2× y cierre bajo el VWAP", (dz >= 1) & (vr >= 2) & (C < VW) & liq, -1)
for lo, hi, lab in ((10e6, 30e6, "10–30 M$/día"), (30e6, 150e6, "30–150 M$/día"), (150e6, 1e15, "> 150 M$/día")):
    study(f"  T1a {lab}", t1a & (dv >= lo) & (dv < hi), -1)
rows, _ = study("T1a", t1a, -1, show=False)
y = rows.dropna(subset=["x20"])
tr = y[(y.x20 > y.x20.quantile(0.02)) & (y.x20 < y.x20.quantile(0.98))]
print(f"  T1a 20d sin 2 %+2 % extremos {tr.x20.mean()*100:+.2f}% | aciertos {(y.x20 > 0).mean():.0%} | por trimestre:",
      y.groupby(pd.PeriodIndex(pd.to_datetime(y.date), freq="Q").astype(str)).x20.agg(lambda v: round(v.mean() * 100, 1)).to_dict())
print("\nT2a desglose (signo − = el subyacente SUBE más que sus pares, confirma)")
rows, _ = study("  T2a", prod_cond(BULL, 3, dz >= 1), -1, show=False)
print("  eventos por subyacente:", rows.ticker.value_counts().to_dict())
y = rows.dropna(subset=["x20"])
print(f"  20d: media {y.x20.mean()*100:+.2f}%, mediana {y.x20.median()*100:+.2f}%, aciertos (sube más) {(y.x20 < 0).mean():.0%}, n {len(y)}")
print("  por subyacente (20d, − = sube más):", y.groupby("ticker").x20.agg(lambda v: round(v.mean() * 100, 1)).to_dict())
study("  T2a con umbral 2× en el apalancado", prod_cond(BULL, 2, dz >= 1), -1)
study("  T2a con umbral 4×", prod_cond(BULL, 4, dz >= 1), -1)
study("  T2a solo acciones (sin índices/sectores)", prod_cond({k: v for k, v in BULL.items() if k in ("TSLA","NVDA","AAPL","GOOGL","AMZN","MSFT","META","NFLX","AMD","COIN","MSTR")}, 3, dz >= 1), -1)
