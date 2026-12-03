"""¿Se realiza el movimiento mientras el GEX del strike se mantiene, y fallan los casos en que el GEX se deshace?
Evento: un strike OTM suma (calls) o resta (puts) ≥ umbral del GEX absoluto del ticker. Lectura de Raul: calls → subida,
puts → bajada, y la operación sigue viva mientras el GEX del strike no se deshaga.
A) salida fija a 5 sesiones.  B) regla de Raul: salir en la primera pasada en que |GEX del strike| < 70 % del de la señal.
C) descriptivo (mira el futuro, no operable): casos en que el GEX se mantuvo los 5 días frente a los que se deshizo.
Todo en exceso sobre la media del universo entre las mismas dos pasadas, a favor de la dirección esperada."""
import sys, sqlite3
import numpy as np, pandas as pd
sys.path.insert(0, ".")
from swing_lab import top10 as T

def runkey(s):
    ts = pd.to_datetime(s, utc=True, format="ISO8601")
    return ts, ((ts.dt.hour * 60 + ts.dt.minute - 35) // 60)

g = sqlite3.connect("/home/claude/izz/gx.sqlite")
f = pd.read_sql("select * from f", g); lv = pd.read_sql("select * from lv", g)
z = pd.read_sql("select ticker, captured_at_utc, current_price, day from z", sqlite3.connect("/home/claude/izz/iz.sqlite"))
for d in (f, lv, z):
    ts, b = runkey(d.captured_at_utc); d["ts"] = ts; d["run"] = d.day + "|" + b.astype(str)
z["current_price"] = pd.to_numeric(z.current_price, errors="coerce")
P = z[z.current_price >= 3].pivot_table(index="run", columns="ticker", values="current_price", aggfunc="last")
P = P.loc[sorted(P.index, key=lambda r: (r.split("|")[0], int(r.split("|")[1])))]
runs = list(P.index); rpos = {r: i for i, r in enumerate(runs)}
days = sorted(z.day.unique()); dpos = {d: i for i, d in enumerate(days)}
lv["gex"] = pd.to_numeric(lv.gex, errors="coerce"); lv["current_price"] = pd.to_numeric(lv.current_price, errors="coerce")
LV = {k: v.sort_values("ts") for k, v in lv.groupby(["ticker", "strike"])}

def univ(r1, r2):
    a, b = P.loc[r1], P.loc[r2]; x = (b / a - 1).clip(-0.6, 1.5)
    return x.mean()

f["c_share"] = f.c_gex_change_abs / f.tot_abs; f["p_share"] = -f.p_gex_change_abs / f.tot_abs
out = []
for side, sc, st, sg in (("CALL", "c_share", "c_strike", 1), ("PUT", "p_share", "p_strike", -1)):
    e = f[f[sc] >= 0.2].sort_values("ts").drop_duplicates(["ticker", "day"])
    for r in e.itertuples():
        path = LV.get((r.ticker, getattr(r, st)))
        if path is None or r.day not in dpos or dpos[r.day] + 5 >= len(days): continue
        last_day = days[dpos[r.day] + 5]
        p = path[(path.ts >= r.ts) & (path.day <= last_day)]
        if len(p) < 3 or p.day.iloc[-1] != last_day: continue
        g0, p0, r0 = abs(p.gex.iloc[0]), p.current_price.iloc[0], p.run.iloc[0]
        if not g0 or not p0 or r0 not in rpos: continue
        later = p.iloc[1:]
        def res(row):
            if row.run not in rpos: return np.nan
            return sg * ((row.current_price / p0 - 1) - univ(r0, row.run))
        A = res(later.iloc[-1])
        drop = later[later.gex.abs() < 0.7 * g0]
        B = res(drop.iloc[0]) if len(drop) else A
        out.append(dict(side=side, share=getattr(r, sc), day=r.day, ticker=r.ticker, A=A, B=B,
                        held=len(drop) == 0, exit_early=len(drop) > 0,
                        hold_runs=(later.index.get_loc(drop.index[0]) + 1) if len(drop) else len(later)))
R = pd.DataFrame(out)
R.to_csv("research/surge_intradia_20261203/persistencia_eventos.csv", index=False)

def stat(x, d):
    s = x.groupby(d).mean().dropna(); return f"{s.mean()*100:+.2f}% (t {T.nw_t(s.values, 5):+.1f}, n {len(x)})"
for side in ("CALL", "PUT"):
    for thr in (0.2, 0.3, 0.5):
        e = R[(R.side == side) & (R.share >= thr)]
        if len(e) < 20: continue
        print(f"{side} ≥{thr:.0%}  A fijo 5 sesiones {stat(e.A, e.day)} | B salir si el GEX cae <70 %: {stat(e.B, e.day)} "
              f"| se deshace antes de 5 días: {e.exit_early.mean():.0%}")
        h, u = e[e.held], e[~e.held]
        print(f"      C (mirando el futuro) GEX se mantuvo: {stat(h.A, h.day)}  |  se deshizo: {stat(u.A, u.day)}")

# ---- Interés abierto (OI): separa posiciones reales del efecto mecánico del precio sobre el gamma.
# El OI se actualiza de noche: el de la señal es el del día anterior; la 1ª pasada del día siguiente dice si se abrieron
# posiciones de verdad. Entrada en esa 1ª pasada (operable); salida fija al día +5 o cuando el OI cae < 70 % del confirmado.
oi = pd.read_sql("select * from oi", g)
ts, b = runkey(oi.captured_at_utc); oi["ts"] = ts; oi["run"] = oi.day + "|" + b.astype(str)
for c in ("call_oi", "put_oi"): oi[c] = pd.to_numeric(oi[c], errors="coerce")
OI = {k: v.sort_values("ts") for k, v in oi.groupby(["ticker", "strike"])}
rows = []
for side, sc, st, sg, oc in (("CALL", "c_share", "c_strike", 1, "call_oi"), ("PUT", "p_share", "p_strike", -1, "put_oi")):
    e = f[f[sc] >= 0.2].sort_values("ts").drop_duplicates(["ticker", "day"])
    for r in e.itertuples():
        k = (r.ticker, getattr(r, st)); po, pg = OI.get(k), LV.get(k)
        if po is None or pg is None or r.day not in dpos or dpos[r.day] + 5 >= len(days): continue
        d1, d5 = days[dpos[r.day] + 1], days[dpos[r.day] + 5]
        o0 = po[po.ts <= r.ts + pd.Timedelta(minutes=5)]
        n1 = po[po.day == d1]
        if o0.empty or n1.empty: continue
        oi0, oi1 = o0[oc].iloc[-1], n1[oc].iloc[0]
        pp = pg[(pg.day >= d1) & (pg.day <= d5)]
        if len(pp) < 3 or pp.day.iloc[-1] != d5 or pp.run.iloc[0] not in rpos or pp.run.iloc[-1] not in rpos: continue
        p1, r1 = pp.current_price.iloc[0], pp.run.iloc[0]
        fix = sg * ((pp.current_price.iloc[-1] / p1 - 1) - univ(r1, pp.run.iloc[-1]))
        later = po[(po.day > d1) & (po.day <= d5)]
        bad = later[later[oc] < 0.7 * oi1]
        if len(bad):
            q = pp[pp.ts >= bad.ts.iloc[0]]
            ex = sg * ((q.current_price.iloc[0] / p1 - 1) - univ(r1, q.run.iloc[0])) if len(q) and q.run.iloc[0] in rpos else fix
        else:
            ex = fix
        rows.append(dict(side=side, share=getattr(r, sc), day=r.day, oi_chg=(oi1 - oi0) / max(oi0, 1), oi_add=oi1 - oi0,
                         fix=fix, oi_exit=ex))
O = pd.DataFrame(rows); O.to_csv("research/surge_intradia_20261203/oi_eventos.csv", index=False)
print("\nConfirmación por OI al día siguiente (entrada en la 1ª pasada del día +1):")
for side in ("CALL", "PUT"):
    for thr in (0.2, 0.5):
        e = O[(O.side == side) & (O.share >= thr)]
        conf, noc = e[(e.oi_chg >= 0.25) & (e.oi_add >= 500)], e[~((e.oi_chg >= 0.25) & (e.oi_add >= 500))]
        print(f"{side} ≥{thr:.0%}: OI confirmado ({len(conf)/max(len(e),1):.0%} de {len(e)})  fijo {stat(conf.fix, conf.day)}  "
              f"salir si OI <70 %: {stat(conf.oi_exit, conf.day)}  |  sin confirmar: {stat(noc.fix, noc.day)}")
