"""Movimiento alrededor de los resultados (detector v3, alta confianza = otro resultado a 58–68 sesiones)."""
import sys
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *
E = pd.read_pickle("/home/claude/izz/resultados_v3.pkl"); E = E[E.periodico].reset_index(drop=True)
hc = np.zeros(len(E), bool)
for t, g in E.groupby("ticker"):
    ii = g.i.values
    for j, x in zip(g.index, ii):
        dd = np.abs(ii - x); hc[j] = ((dd >= 58) & (dd <= 68)).any()
E["hc"] = hc
R = E[E.hc]
print("resultados de alta confianza:", len(R), "valores:", R.ticker.nunique())
EARN = pd.DataFrame(False, index=C.index, columns=C.columns)
for d, t in zip(R.date, R.ticker): EARN.at[d, t] = True
pd.to_pickle(EARN, "/home/claude/izz/EARN.pkl")
VW = m.pivot(index="date", columns="ticker", values="vw").sort_index().reindex(index=C.index, columns=C.columns)
aux = pd.read_pickle("/home/claude/izz/det_aux.pkl"); vri, gapz = aux["vri"], aux["gapz"]

# 1) cuánto mueve el día de resultados
az = dz.abs()
print(f"\n|movimiento| del día en σ: resultados {az[EARN].stack().mean():.2f} (mediana {az[EARN].stack().median():.2f})"
      f" | días normales {az.where(liq).stack().mean():.2f} (mediana {az.where(liq).stack().median():.2f})")

def win(cond, h, entry, lab):
    r, refm = fwd(h, entry)
    st = cond.fillna(False).stack(); st = st[st]; idx = st.index
    k = [key.at[d, t] for d, t in idx]
    rr = np.array([r.at[d, t] for d, t in idx])
    rf = np.array([refm.at[d, kk] if (np.isfinite(kk) and kk in refm.columns) else np.nan for (d, t), kk in zip(idx, k)])
    y = pd.DataFrame({"date": idx.get_level_values(0), "x": rr - rf}).dropna()
    w = y.assign(wk=pd.to_datetime(y.date).dt.to_period("W")).groupby("wk").x.mean()
    a, b = y[y.date < "2025-11-25"].x.mean(), y[y.date >= "2025-11-25"].x.mean()
    print(f"{lab:<52} n={len(y):>5}  {y.x.mean()*100:+.2f}% (t {T.nw_t(w.values, max(1, h//5)):+.1f}; año1 {a*100:+.2f} / año2 {b*100:+.2f};"
          f" med {y.x.median()*100:+.2f}; >0 {np.mean(y.x>0)*100:.0f}%)")

print("\n2) ANTES de los resultados (exceso frente a pares de igual volatilidad y tamaño)")
win(EARN.shift(-11), 10, "open", "de −10 a −1 sesiones (apertura −10 → cierre −1)")
win(EARN.shift(-6), 5, "open", "de −5 a −1")
win(EARN.shift(-3), 2, "open", "de −2 a −1")
win(EARN.shift(-1), 1, "close", "el día de reacción (cierre −1 → cierre 0)")
win(EARN.shift(-11), 11, "open", "de −10 a 0 (incluye la reacción)")

print("\n3) DESPUÉS, según la reacción (entrada en la apertura siguiente; exceso SIN cambiar de signo)")
up, dn = gapz >= 1, gapz <= -1
typ = {"hueco ≥ +1σ que AGUANTA (cierre ≥ VWAP y en la mitad alta)": up & (C >= VW) & (cl >= 0.5),
       "hueco ≥ +1σ que se DESINFLA (cierre < VWAP)": up & (C < VW),
       "hueco ≤ −1σ que SIGUE (cierre ≤ VWAP y en la mitad baja)": dn & (C <= VW) & (cl <= 0.5),
       "hueco ≤ −1σ que RECUPERA (cierre > VWAP)": dn & (C > VW)}
news = (vri >= 1.5) & liq & ~EARN
for lab, c in typ.items():
    study("RESULTADOS: " + lab, c & EARN)
    study("otra noticia: " + lab, c & news)
pd.to_pickle(typ, "/home/claude/izz/typ.pkl")

print("\n4) ¿Las subidas que se desinflan son de resultados o de otra cosa?")
day = C / C.shift(1) - 1
sob = (day >= 0.07) & (vr >= 3) & (C < VW) & liq
spk = (dz >= 3) & (vr >= 3) & (cl < 0.7) & liq
study("SOBREEXTENSION en día de resultados", sob & EARN, sign=-1)
study("SOBREEXTENSION sin resultados", sob & ~EARN, sign=-1)
study("SPIKE_FADE en día de resultados", spk & EARN, sign=-1)
study("SPIKE_FADE sin resultados", spk & ~EARN, sign=-1)
