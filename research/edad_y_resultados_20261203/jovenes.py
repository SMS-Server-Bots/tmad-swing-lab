"""¿Es la edad del valor? Edad = sesiones desde su primera cotización en Massive (desde 25/11/2024) o desde que es líquido."""
import sys
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *
VW = m.pivot(index="date", columns="ticker", values="vw").sort_index().reindex(index=C.index, columns=C.columns)
n = len(C.index); idx = np.arange(n)
seen = C.notna()
first_seen = seen.values.argmax(axis=0).astype(float); first_seen[~seen.values.any(axis=0)] = np.nan
fl = liq.fillna(False).values
first_liq = fl.argmax(axis=0).astype(float); first_liq[~fl.any(axis=0)] = np.nan
age = pd.DataFrame(idx[:, None] - first_seen[None, :], index=C.index, columns=C.columns)
lage = pd.DataFrame(idx[:, None] - first_liq[None, :], index=C.index, columns=C.columns)
new_list = pd.Series(first_seen >= 25, index=C.columns)          # aparece ≥ 25 sesiones después del inicio: nuevo
print("valores que aparecen nuevos:", int(new_list.sum()), "de", len(new_list))
NEW = pd.DataFrame(np.broadcast_to(new_list.values, C.shape), index=C.index, columns=C.columns)
ok = pd.Series(idx >= 135, index=C.index).values[:, None]
day = C / C.shift(1) - 1
up7 = (day >= 0.07) & (vr >= 3) & liq
sob, hold = up7 & (C < VW), up7 & (C >= VW)
print("\n1) Base: todos los valor-días líquidos, por edad (exceso frente a pares; sin evento)")
for lab, c in {"nuevo, edad 0–60": NEW & (age <= 60), "nuevo, edad 61–135": NEW & (age > 60) & (age <= 135),
               "nuevo, edad 136–300": NEW & (age > 135) & (age <= 300),
               "ya cotizaba, líquido desde hace ≤ 135": ~NEW & (lage <= 135) & ok,
               "ya cotizaba y líquido > 135": ~NEW & (lage > 135)}.items():
    c = c & liq
    # muestreo: un día de cada 5 para aligerar
    samp = pd.Series(idx % 5 == 0, index=C.index).values[:, None]
    study("base " + lab, c & samp)
print("\n2) Subida ≥ 7 % con volumen ≥ 3×, según la edad y según aguante o no (lectura bajista: + = cae)")
for lab, c in {"nuevo, edad 0–60": NEW & (age <= 60), "nuevo, edad 61–135": NEW & (age > 60) & (age <= 135),
               "nuevo, edad > 135": NEW & (age > 135), "ya cotizaba, líquido reciente (≤ 135)": ~NEW & (lage <= 135) & ok,
               "veterano (líquido > 135)": ~NEW & (lage > 135)}.items():
    study("se DESINFLA, " + lab, sob & c, sign=-1)
    study("AGUANTA,     " + lab, hold & c, sign=-1)
print("\n3) Fin del lock-up (≈ 180 días naturales ≈ 124 sesiones desde la primera cotización), nuevos con salida a bolsa")
first_vol = pd.Series([V.iloc[int(f)][t] if np.isfinite(f) else np.nan for t, f in zip(C.columns, first_seen)], index=C.columns)
later = V.rolling(20, min_periods=10).mean().shift(-25)
lat = pd.Series([later.iloc[int(f)][t] if np.isfinite(f) and int(f) < n else np.nan for t, f in zip(C.columns, first_seen)], index=C.columns)
ipo = new_list & (first_vol >= 3 * lat)                           # primer día con volumen ≥ 3× el de las semanas siguientes
print("salidas a bolsa probables:", int(ipo.sum()))
IPO = pd.DataFrame(np.broadcast_to(ipo.values, C.shape), index=C.index, columns=C.columns)
for a0, lab in ((114, "de 10 sesiones antes del lock-up al lock-up (edad 115→124)"), (119, "5 antes → 5 después (edad 120→129)"),
                (124, "del lock-up a 10 después (edad 125→134)")):
    win_c = IPO & (age == a0) & liq
    study(f"lock-up: señal edad {a0}, {lab}", win_c)
