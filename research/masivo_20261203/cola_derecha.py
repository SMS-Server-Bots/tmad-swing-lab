"""Para CALLS lo que paga es la cola derecha: ¿qué eventos tienen más probabilidad de una subida grande?
Medida: en las 60 sesiones siguientes (≈ 3 meses) el máximo cierre supera la entrada (apertura siguiente) en ≥ 1σ y en
≥ 2σ trimestrales (σ diaria 60d × √60). Base: todos los valores líquidos (muestra cada 5 días) y su mismo decil de volatilidad."""
import sys
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *
r20 = np.log(C / C.shift(20)); q20 = r20.where(liq).rank(axis=1, pct=True)
gap = np.log(O / C.shift(1)) / sig
H = 60
E0 = O.shift(-1)
mx = C[::-1].rolling(H, min_periods=H).max()[::-1].shift(-1)          # máximo de los cierres d+1 … d+H
mn = C[::-1].rolling(H, min_periods=H).min()[::-1].shift(-1)
up = (mx / E0 - 1) / (sig * np.sqrt(H)); dn = (1 - mn / E0) / (sig * np.sqrt(H))
sdec = sig.where(liq).rank(axis=1, pct=True).mul(10).clip(upper=9.999).apply(np.floor)
def tail(lab, cond):
    st = cond.fillna(False).stack(); st = st[st]; idx = st.index
    u = np.array([up.at[d, t] for d, t in idx]); w = np.array([dn.at[d, t] for d, t in idx])
    dd = np.array([sdec.at[d, t] for d, t in idx]); ok = np.isfinite(u)
    # base del mismo decil de volatilidad
    bu1 = np.nanmean([B1[int(x)] for x in dd[ok]]); bu2 = np.nanmean([B2[int(x)] for x in dd[ok]]); bd1 = np.nanmean([BD1[int(x)] for x in dd[ok]])
    print(f"{lab:<52} n={ok.sum():>5} | sube ≥1σ {np.mean(u[ok] >= 1):.0%} (base {bu1:.0%}) | sube ≥2σ {np.mean(u[ok] >= 2):.1%} (base {bu2:.1%}) | baja ≥1σ {np.mean(w[ok] >= 1):.0%} (base {bd1:.0%})")
sample = liq.copy(); sample.iloc[[i for i in range(len(sample)) if i % 5]] = False
st = sample.stack(); st = st[st]; idx = st.index
bu = pd.DataFrame({"u": [up.at[d, t] for d, t in idx], "w": [dn.at[d, t] for d, t in idx], "dec": [sdec.at[d, t] for d, t in idx]}).dropna()
B1 = bu.groupby("dec").u.apply(lambda x: (x >= 1).mean()).to_dict(); B2 = bu.groupby("dec").u.apply(lambda x: (x >= 2).mean()).to_dict()
BD1 = bu.groupby("dec").w.apply(lambda x: (x >= 1).mean()).to_dict()
print(f"Base global: sube ≥1σ {(bu.u >= 1).mean():.0%}, ≥2σ {(bu.u >= 2).mean():.1%}, baja ≥1σ {(bu.w >= 1).mean():.0%}\n")
tail("P3 hundido + caída con volumen que cierra arriba", (q20 <= 0.2) & (dz <= -1) & (vr >= 2) & (cl >= 0.7) & liq)
tail("D  bajada ≥3σ con volumen que recupera", (dz <= -3) & (vr >= 3) & (cl >= 0.7) & liq)
tail("Subida ≥3σ con volumen y cierre FUERTE", (dz >= 3) & (vr >= 3) & (cl >= 0.7) & liq)
tail("Subida ≥1σ con volumen y cierre fuerte, tendencia media", (q20 >= 0.4) & (q20 <= 0.8) & (dz >= 1) & (vr >= 2) & (cl >= 0.7) & liq)
tail("SPIKE_FADE (subida ≥3σ, volumen, cierre débil)", (dz >= 3) & (vr >= 3) & (cl < 0.7) & liq)
tail("N1 hundidos, subida con volumen, cierre débil", (q20 <= 0.2) & (dz >= 1) & (vr >= 2) & (cl < 0.7) & liq)
tail("P1 fuertes, caída ≥1σ con volumen bajo", (q20 >= 0.8) & liq & (dz <= -1) & (vr <= 0.8))
