import sys
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *
X = pd.read_pickle("/home/claude/izz/EARN_causal.pkl"); EARN, NOT = X["EARN"], X["NOT"]
VW = m.pivot(index="date", columns="ticker", values="vw").sort_index().reindex(index=C.index, columns=C.columns)
aux = pd.read_pickle("/home/claude/izz/det_aux.pkl"); gapz = aux["gapz"]
day = C / C.shift(1) - 1
sob = (day >= 0.07) & (vr >= 3) & (C < VW) & liq
hist = liq.shift(135).fillna(False).astype(bool)          # ya era líquido hace 135 sesiones (no es recién llegado)
print("a) Solo valores que ya eran líquidos hace 135 sesiones")
study("SOBREEXT resultados (hist)", sob & EARN & hist, sign=-1)
study("SOBREEXT sin resultados (hist)", sob & NOT & hist, sign=-1)
study("SOBREEXT sin resultados, recién llegados", sob & NOT & ~hist, sign=-1)
print("\nb) Con o sin hueco de apertura (≥ 1σ)")
g = gapz >= 1
study("sin resultados, CON hueco", sob & NOT & g, sign=-1)
study("sin resultados, SIN hueco (subida en sesión)", sob & NOT & ~g, sign=-1)
study("resultados, CON hueco", sob & EARN & g, sign=-1)
study("resultados, SIN hueco", sob & EARN & ~g, sign=-1)
print("\nc) Tamaño ($ por día, 20 sesiones) y precio, solo sin resultados")
for lab, c in {"10–30 M$": dv < 30e6, "30–150 M$": (dv >= 30e6) & (dv < 150e6), "> 150 M$": dv >= 150e6,
               "precio 5–10 $": C.shift(1) < 10, "precio 10–50 $": (C.shift(1) >= 10) & (C.shift(1) < 50), "precio ≥ 50 $": C.shift(1) >= 50}.items():
    study("sin resultados, " + lab, sob & NOT & c, sign=-1)
print("\nd) Una sola señal por valor cada 20 sesiones (sin resultados)")
ev = (sob & NOT).fillna(False)
st = ev.stack(); st = st[st]
keep = pd.DataFrame(False, index=C.index, columns=C.columns); last = {}
pos = {d: i for i, d in enumerate(C.index)}
for d, t in st.index:
    if t not in last or pos[d] - last[t] >= 20:
        keep.at[d, t] = True; last[t] = pos[d]
study("sin resultados, 1 por valor/20 ses.", keep, sign=-1)
print("\ne) Retorno ABSOLUTO y frecuencia de movimiento (entrada en la apertura siguiente)")
for lab, c in {"SOBREEXT sin resultados": sob & NOT, "SOBREEXT con resultados": sob & EARN}.items():
    st = c.fillna(False).stack(); st = st[st]; idx = st.index
    out = []
    for h in (5, 20, 60):
        rr = np.array([(C.shift(-h) / O.shift(-1) - 1).at[d, t] for d, t in idx])
        rr = rr[np.isfinite(rr)]
        out.append(f"{h}d media {np.mean(rr)*100:+.1f}% mediana {np.median(rr)*100:+.1f}% cae {np.mean(rr<0)*100:.0f}%")
    # toca −1σ√20 antes que +1σ√20 en 20 sesiones
    lo = L.shift(-1).iloc[::-1].rolling(20, min_periods=1).min().iloc[::-1]
    hi = Hh.shift(-1).iloc[::-1].rolling(20, min_periods=1).max().iloc[::-1]
    e0 = O.shift(-1)
    b = sig * np.sqrt(20)
    dn_hit = np.array([(np.log(lo.at[d, t] / e0.at[d, t]) <= -b.at[d, t]) for d, t in idx])
    up_hit = np.array([(np.log(hi.at[d, t] / e0.at[d, t]) >= b.at[d, t]) for d, t in idx])
    print(f"{lab:<26} n={len(idx)} | " + " | ".join(out) + f" | toca −1σ(20d) {dn_hit.mean()*100:.0f}%, toca +1σ {up_hit.mean()*100:.0f}%")
