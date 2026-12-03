"""Aproximación de lo que habría dado comprar la opción (sin datos históricos de primas: Black-Scholes con IV supuesta).
Put (bajistas) o call (alcista) ATM a 60 días, comprada en la apertura siguiente y vendida tras 10, 20 o 40 sesiones
con la MISMA IV (no incluye la caída de IV tras el evento, que favorecería al vendedor, ni el diferencial compra/venta).
IV supuesta = volatilidad realizada de 60 días previa × 1,0 / 1,3 / 1,6 (tras un día de +7 % con volumen la IV real suele
estar por encima de la realizada). Resultado en % de la prima."""
import sys, io, contextlib, math
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
src = open("research/trayectoria_20261203/trayectoria.py").read().split('HS = (1, 2')[0]
with contextlib.redirect_stdout(io.StringIO()):
    exec(src)
dates = list(C.index); di = {d: i for i, d in enumerate(dates)}
N = lambda z: 0.5 * (1 + math.erf(z / math.sqrt(2)))
def bs(S, K, T, s, call):
    if T <= 0: return max(S - K, 0) if call else max(K - S, 0)
    d1 = (math.log(S / K) + 0.5 * s * s * T) / (s * math.sqrt(T)); d2 = d1 - s * math.sqrt(T)
    c = S * N(d1) - K * N(d2)
    return c if call else c - S + K
for name, (cond, sg) in STRATS.items():
    st = cond.fillna(False).stack(); st = st[st]
    for mult in (1.0, 1.3, 1.6):
        res = {10: [], 20: [], 40: []}
        for d, t in st.index:
            i = di[d]
            if i + 41 >= len(dates): continue
            S0 = O[t].iloc[i + 1]; s = sig.at[d, t] * math.sqrt(252) * mult
            if not (np.isfinite(S0) and np.isfinite(s)) or s <= 0: continue
            p0 = bs(S0, S0, 60 / 252, s, sg > 0)
            for h in res:
                S1 = C[t].iloc[i + h]
                if np.isfinite(S1): res[h].append(bs(S1, S0, (60 - h) / 252, s, sg > 0) / p0 - 1)
        line = " | ".join(f"{h} ses.: media {np.mean(v)*100:+.0f}%, mediana {np.median(v)*100:+.0f}%, gana {np.mean(np.array(v) > 0):.0%}" for h, v in res.items())
        print(f"{name:<15} IV = RV×{mult}: {line}")
