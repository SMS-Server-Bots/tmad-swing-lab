"""Revisión externa (ChatGPT, 03/12): trayectoria tras la señal, solapamiento entre estrategias y robustez.
Para cada estrategia en papel con 2 años de datos (Massive): curva media del exceso día a día (cuándo se produce el
movimiento), excursión máxima a favor y en contra, día del máximo a favor, y qué barrera se toca antes (±1σ de 20 días)
en 60 sesiones. Además: una sola señal por valor cada 20 sesiones, entrada retrasada 1–3 días y solapamiento."""
import sys
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *
VW = m.pivot(index="date", columns="ticker", values="vw").sort_index().reindex(index=C.index, columns=C.columns)
q20 = np.log(C / C.shift(20)).where(liq).rank(axis=1, pct=True)
day = C / C.shift(1) - 1
SP = (dz >= 3) & (vr >= 3) & (cl < 0.7) & liq
SOB = (day >= 0.07) & (vr >= 3) & (C < VW) & liq
DEB = (dz >= 1) & (vr >= 2) & (cl < 0.7) & liq & ((q20 <= 0.2) | (q20 >= 0.8)) & ~SP
BULL = {"TSLA": ["TSLL"], "NVDA": ["NVDL"], "AAPL": ["AAPU"], "GOOGL": ["GGLL"], "AMZN": ["AMZU"], "MSFT": ["MSFU"],
        "META": ["METU"], "NFLX": ["NFLU"], "AMD": ["AMDL"], "COIN": ["CONL"], "MSTR": ["MSTU", "MSTX"],
        "QQQ": ["TQQQ", "QLD"], "SPY": ["UPRO", "SPXL"], "IWM": ["TNA", "UWM"], "DIA": ["UDOW"], "SMH": ["SOXL"],
        "XLF": ["FAS"], "XBI": ["LABU"], "XLE": ["ERX"], "GDX": ["NUGT"], "TLT": ["TMF"], "KRE": ["DPST"], "XRT": ["RETL"]}
APA = pd.DataFrame(False, index=C.index, columns=C.columns)
for par, prods in BULL.items():
    if par not in C.columns: continue
    sp_ = None
    for p_ in prods:
        if p_ in vr.columns:
            x_ = (vr[p_] >= 3).fillna(False); sp_ = x_ if sp_ is None else (sp_ | x_)
    if sp_ is not None: APA[par] = sp_ & (dz[par] >= 1).fillna(False) & ((C.shift(1)[par] >= 5) & sig[par].notna()).fillna(False)
STRATS = {"SOBREEXTENSION": (SOB, -1), "SPIKE_FADE": (SP, -1), "DEBILIDAD": (DEB, -1), "APALANCADO": (APA, 1)}
HS = (1, 2, 3, 5, 10, 15, 20, 30, 40, 60)
REF = {h: fwd(h, "open") for h in HS}
dates = list(C.index); di = {d: i for i, d in enumerate(dates)}
print("1) Curva media del EXCESO a favor de la lectura (entrada en la apertura siguiente; % acumulado)")
print("   " + " ".join(f"{h:>6}d" for h in HS))
summ = {}
for name, (cond, sg) in STRATS.items():
    st = cond.fillna(False).stack(); st = st[st]; ev = list(st.index)
    curve = []
    for h in HS:
        r, refm = REF[h]
        v = [sg * (r.at[d, t] - refm.at[d, key.at[d, t]]) for d, t in ev
             if d in refm.index and np.isfinite(key.at[d, t]) and key.at[d, t] in refm.columns and np.isfinite(r.at[d, t])]
        curve.append(np.mean(v) * 100 if v else np.nan)
    print(f"   {name:<15}" + " ".join(f"{c:+6.2f}" for c in curve))
    # trayectoria del precio (bruta, a favor) en σ diarias, 60 sesiones
    mfe, mae, tmfe, first, mfe20, mae20 = [], [], [], [], [], []
    for d, t in ev:
        i = di[d]
        if i + 61 >= len(dates) or not np.isfinite(O.iat[i + 1, C.columns.get_loc(t)]): continue
        p0 = O.iat[i + 1, C.columns.get_loc(t)]; s = sig.at[d, t]
        path = sg * (C[t].iloc[i + 1:i + 61].values / p0 - 1)
        if not np.isfinite(path).all() or not np.isfinite(s): continue
        mfe.append(path.max() / s); mae.append(-path.min() / s); tmfe.append(int(path.argmax()) + 1)
        mfe20.append(path[:20].max() / s); mae20.append(-path[:20].min() / s)
        b = s * np.sqrt(20)
        up = np.argmax(path >= b) if (path >= b).any() else 999
        dn = np.argmax(path <= -b) if (path <= -b).any() else 999
        first.append("a favor" if up < dn else ("en contra" if dn < up else "ninguna"))
    f = pd.Series(first).value_counts(normalize=True)
    summ[name] = dict(n=len(mfe), mfe20=np.median(mfe20), mae20=np.median(mae20), mfe60=np.median(mfe), mae60=np.median(mae),
                      tmfe=np.median(tmfe), a_favor=f.get("a favor", 0), en_contra=f.get("en contra", 0), ninguna=f.get("ninguna", 0))
print("\n2) Trayectoria del precio a favor de la lectura (medianas, en σ diarias del propio valor; barrera = 1σ de 20 días ≈ 4,5σ diarias)")
print(pd.DataFrame(summ).T.round(2).to_string())
print("\n3) Robustez")
for name, (cond, sg) in STRATS.items():
    if name == "APALANCADO": continue
    st = cond.fillna(False).stack(); st = st[st]
    keep, last = [], {}
    for d, t in sorted(st.index):
        if t in last and di[d] - last[t] < 20: continue
        keep.append((d, t)); last[t] = di[d]
    one = pd.DataFrame(False, index=C.index, columns=C.columns)
    for d, t in keep: one.at[d, t] = True
    study(f"   {name}: una señal por valor cada 20 sesiones", one, sg)
    for lagd in (1, 3):
        study(f"   {name}: entrada {lagd} día(s) más tarde", cond.shift(lagd).fillna(False) & liq, sg)
    study(f"   {name}: solo precio ≥ 10 $", cond & (C.shift(1) >= 10), sg)
print("\n4) Solapamiento entre las tres bajistas (valor-días)")
a, b, c = SOB.fillna(False), SP.fillna(False), DEB.fillna(False)
print(f"   SOBREEXT {int(a.values.sum())} | SPIKE {int(b.values.sum())} | DEBILIDAD {int(c.values.sum())} | SOB∩SPIKE {int((a & b).values.sum())} | "
      f"SOB∩DEB {int((a & c).values.sum())} | SPIKE∩DEB {int((b & c).values.sum())} | en alguna {int((a | b | c).values.sum())}")
study("   SOBREEXT sin SPIKE ni DEBILIDAD", a & ~b & ~c, -1)
study("   SPIKE sin SOBREEXT", b & ~a, -1)
study("   DEBILIDAD sin SOBREEXT", c & ~a, -1)
