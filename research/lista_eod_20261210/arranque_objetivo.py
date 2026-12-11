"""Idea de Raul (11/12/2026 11:11): sabemos QUÉ se va a mover y cuánto (el límite), no hacia dónde. Esperar a que el
movimiento arranque en una dirección y entrar a favor, con objetivo en el límite detectado; sin plazo fijo.
Reglas fijadas antes de mirar (barras diarias de Massive, 18 meses, universo con opciones y líquido):
  Candidatos: decil alto de ATR10 % al cierre de t (los que se van a mover). Referencia = cierre de t.
  Límite L: (a) 5 % fijo (umbral del detector); (b) 1σ de 5 días (σ diaria de 20 días × √5).
  Arranque: el precio se aleja A = 40 % de L de la referencia en una dirección, en las 5 sesiones siguientes (el primer
  lado que lo toque; si el mismo día toca los dos, se descarta). Entrada en ese nivel (o en la apertura si salta por hueco).
  Objetivo: referencia × (1 ± L). Stop: vuelta a la referencia (el arranque era falso). Tope 10 sesiones (salida al cierre).
  Dentro del mismo día no se sabe qué llega antes: PESIMISTA (si toca objetivo y stop, cuenta el stop) y OPTIMISTA.
  Coste 0,2 %. Referencia de comparación: lo mismo en valores del 50 % de menos ATR (los que no se mueven).
Ganancia al objetivo = (L − A)/(1 + A) ≈ 3 %; pérdida al stop ≈ A = 2 % → hace falta acertar > ~40 % para empatar."""
import sys, glob, sqlite3
import numpy as np, pandas as pd
sys.path.insert(0, "/home/claude/tmad-swing-lab")
from swing_lab.gex_strike_track import nw_t

m = pd.read_pickle("/home/claude/data/massive/all.pkl")[["date", "ticker", "o", "h", "l", "c", "v"]]
ex = pd.concat(pd.read_csv(f, usecols=["date", "ticker", "o", "h", "l", "c", "v"]) for f in glob.glob("/tmp/mdtest/grouped_daily_2026-1[12].csv.gz"))
m = pd.concat([m, ex]).drop_duplicates(["date", "ticker"], keep="last")
UNI = {r[0] for r in sqlite3.connect("/home/claude/hc/eod.sqlite").execute("select distinct ticker from snap")}
m = m[m.ticker.isin(UNI | {"SPY"})]
P = {k: m.pivot(index="date", columns="ticker", values=k).sort_index() for k in ("o", "h", "l", "c", "v")}
cal = list(P["c"].index); tick = list(P["c"].columns); n = len(cal)
O, H, L_, C = (P[k].values for k in ("o", "h", "l", "c"))
Cdf = P["c"]
liq = ((Cdf >= 5) & ((Cdf * P["v"]).rolling(20, min_periods=10).mean() >= 10e6)).values
atr = (((P["h"] - P["l"]) / Cdf * 100).rolling(10, min_periods=5).mean()).values
sig = np.log(Cdf).diff().rolling(20).std().values
si = tick.index("SPY")

def sim(j, i, Lm, mode):
    """Devuelve (lado, resultado) o None si no arranca."""
    ref = C[i, j]; A = 0.4 * Lm
    up, dn = ref * (1 + A), ref * (1 - A)
    side = entry = e = None
    for k in range(i + 1, min(i + 6, n)):
        o, h, l = O[k, j], H[k, j], L_[k, j]
        if not np.isfinite(o): continue
        hu, hd = h >= up, l <= dn
        if hu and hd: return None
        if hu: side, entry, e = 1, max(o, up), k; break
        if hd: side, entry, e = -1, min(o, dn), k; break
    if side is None: return None
    tgt = ref * (1 + side * Lm); stp = ref
    # día de entrada: si entró en la apertura (hueco), todo el rango es posterior a la entrada; si no, el mínimo/máximo
    # pudo ser ANTES de la entrada, así que ese día solo cuenta el cierre (corrección del 11/12)
    gap = (side > 0 and O[e, j] >= up) or (side < 0 and O[e, j] <= dn)
    h, l = (H[e, j], L_[e, j]) if gap else (C[e, j], C[e, j])
    hit_t = (h >= tgt) if side > 0 else (l <= tgt)
    hit_s = (l <= stp) if side > 0 else (h >= stp)
    if hit_t and hit_s: return side, (side * (stp / entry - 1) if mode == "pes" else side * (tgt / entry - 1)) - 0.002
    if hit_t: return side, side * (tgt / entry - 1) - 0.002
    if hit_s: return side, side * (stp / entry - 1) - 0.002
    for k in range(e + 1, min(e + 10, n)):
        o, h, l = O[k, j], H[k, j], L_[k, j]
        if not np.isfinite(o): continue
        if (side > 0 and o >= tgt) or (side < 0 and o <= tgt): return side, side * (o / entry - 1) - 0.002
        if (side > 0 and o <= stp) or (side < 0 and o >= stp): return side, side * (o / entry - 1) - 0.002
        hit_t = (h >= tgt) if side > 0 else (l <= tgt)
        hit_s = (l <= stp) if side > 0 else (h >= stp)
        if hit_t and hit_s: return side, (side * (stp / entry - 1) if mode == "pes" else side * (tgt / entry - 1)) - 0.002
        if hit_t: return side, side * (tgt / entry - 1) - 0.002
        if hit_s: return side, side * (stp / entry - 1) - 0.002
    kx = min(e + 9, n - 1)
    if e + 9 > n - 1: return None
    return side, side * (C[kx, j] / entry - 1) - 0.002

recs = []
for i in range(140, n - 6):
    a = atr[i]; ok = liq[i] & np.isfinite(a) & (a <= 25); ok[si] = False
    if ok.sum() < 100: continue
    hi_cut = np.nanquantile(a[ok], 0.9); lo_cut = np.nanquantile(a[ok], 0.5)
    for grp, sel in (("mueven", np.where(ok & (a >= hi_cut))[0]), ("quietos", np.where(ok & (a <= lo_cut))[0])):
        if grp == "quietos" and len(sel) > 100: sel = np.random.default_rng(i).choice(sel, 100, replace=False)
        for j in sel:
            for lname, Lm in (("5 %", 0.05), ("1σ 5 d", sig[i, j] * np.sqrt(5) if np.isfinite(sig[i, j]) else np.nan)):
                if not np.isfinite(Lm) or Lm <= 0.005: continue
                for mode in ("pes", "opt"):
                    r = sim(j, i, Lm, mode)
                    if r: recs.append(dict(S=cal[i], t=tick[j], grp=grp, lim=lname, mode=mode, side=r[0], ret=r[1], L=Lm))
X = pd.DataFrame(recs)
X.to_csv("/home/claude/tmad-swing-lab/research/lista_eod_20261210/arranque_objetivo.csv.gz", index=False)
print("(versión corregida: el día de entrada sin hueco solo cuenta el cierre)")
X["tri"] = pd.PeriodIndex(X.S, freq="Q").astype(str)
print(f"periodo {X.S.min()} – {X.S.max()}")
for (grp, lim, mode), g in X.groupby(["grp", "lim", "mode"]):
    by = g.groupby("S").ret.mean()
    tgt_hit = (g.ret > g.L * 0.4).mean()
    print(f"{grp:<8} límite {lim:<7} {mode} | n {len(g):>6} | media {g.ret.mean()*100:+.2f} % (t {nw_t(by.values, 5):+.1f}) | "
          f"llega al objetivo ~{tgt_hit*100:.0f} % | gana {(g.ret>0).mean()*100:.0f} % | largos {g[g.side>0].ret.mean()*100:+.2f} % cortos {g[g.side<0].ret.mean()*100:+.2f} %")
print("\nPor trimestre (mueven, límite 5 %, pesimista / optimista):")
g = X[(X.grp == "mueven") & (X.lim == "5 %")]
print(g.groupby(["tri", "mode"]).ret.mean().unstack().mul(100).round(2).to_string())
