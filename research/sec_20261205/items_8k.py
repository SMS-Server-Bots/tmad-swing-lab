"""¿Qué noticia oficial va seguida de movimiento? Cada item de 8-K (y 13D de activistas), entrada en la apertura siguiente a
la presentación, exceso frente a pares. Exigencia por la cantidad de pruebas: |t| ≥ 3 y mismo signo los dos años."""
import sys
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *
f = pd.read_csv("/home/claude/sec_data/edgar_filings.csv.gz", dtype=str)
f = f[f.ticker.isin(C.columns)].copy(); f["fd"] = pd.to_datetime(f.filing_date)
cal = pd.to_datetime(pd.Series(C.index)).values
X = pd.read_pickle("/home/claude/izz/edad.pkl"); J, VET = X["JOVEN"], X["VET"]
def cond_of(df):
    c = pd.DataFrame(False, index=C.index, columns=C.columns)
    pos = np.searchsorted(cal, df.fd.values.astype("datetime64[ns]"))
    for p_, t in zip(pos, df.ticker):
        if p_ < len(C.index): c.iat[p_, C.columns.get_loc(t)] = True
    return c & liq
NAMES = {"1.01": "acuerdo importante", "1.02": "fin de acuerdo", "1.03": "quiebra", "2.01": "compra/venta de activos completada",
         "2.02": "resultados", "2.03": "nueva deuda", "2.04": "aceleración de deuda", "2.05": "reestructuración/despidos",
         "2.06": "deterioro de activos", "3.01": "aviso de exclusión de bolsa", "3.02": "venta de acciones no registrada (PIPE)",
         "3.03": "cambio de derechos de accionistas", "4.01": "cambio de auditor", "4.02": "no fiarse de cuentas anteriores",
         "5.01": "cambio de control", "5.02": "salida/entrada de directivos", "5.03": "cambio de estatutos (p. ej. contrasplit)",
         "5.07": "votación de la junta", "7.01": "Reg FD (presentación)", "8.01": "otros hechos"}
k8 = f[f.form == "8-K"].copy(); k8["items"] = k8["items"].fillna("")
rows = []
for it, name in NAMES.items():
    sub = k8[k8["items"].str.split(",").apply(lambda xs: it in xs)]
    if len(sub) < 50: continue
    c = cond_of(sub)
    for grp, g in (("todos", None), ("jóvenes", J), ("veteranos", VET)):
        cc = c if g is None else c & g
        R, s = study(f"8-K {it} {name} · {grp}", cc, show=False)
        rows.append(dict(evento=f"8-K {it} {name}", grupo=grp, n=len(R), **{f"{k}_{h}": v for h, tup in s.items() for k, v in zip(("m", "t", "a1", "a2", "med"), tup)}))
for form, name in (("SC 13D", "participación activista (13D)"), ("SC 13G", "participación pasiva (13G)")):
    sub = f[f.form == form]
    c = cond_of(sub)
    for grp, g in (("todos", None), ("jóvenes", J), ("veteranos", VET)):
        R, s = study(f"{name} · {grp}", c if g is None else c & g, show=False)
        rows.append(dict(evento=name, grupo=grp, n=len(R), **{f"{k}_{h}": v for h, tup in s.items() for k, v in zip(("m", "t", "a1", "a2", "med"), tup)}))
T = pd.DataFrame(rows)
T.to_csv("research/sec_20261205/items_8k.csv", index=False)
pd.set_option("display.width", 250)
for h in (5, 20, 60):
    ok = T[(T[f"t_{h}"].abs() >= 3) & (np.sign(T[f"a1_{h}"]) == np.sign(T[f"a2_{h}"]))]
    print(f"\n== Pasan a {h} sesiones (|t| ≥ 3 y mismo signo los dos años) ==")
    for r in ok.itertuples():
        print(f"{r.evento:<46} {r.grupo:<10} n {r.n:>6} | {getattr(r, f'm_{h}')*100:+6.2f} % (t {getattr(r, f't_{h}'):+.1f}; "
              f"{getattr(r, f'a1_{h}')*100:+.1f}/{getattr(r, f'a2_{h}')*100:+.1f}; mediana {getattr(r, f'med_{h}')*100:+.2f})")
print("\nTodas (20 sesiones):")
print(T[["evento", "grupo", "n", "m_20", "t_20", "a1_20", "a2_20"]].assign(m_20=lambda d: (d.m_20*100).round(2), a1_20=lambda d: (d.a1_20*100).round(1),
      a2_20=lambda d: (d.a2_20*100).round(1), t_20=lambda d: d.t_20.round(1)).to_string(index=False))
