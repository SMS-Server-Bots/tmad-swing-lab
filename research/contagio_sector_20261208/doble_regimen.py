"""Robustez de P1 (doble régimen). Base: situaciones de SECTOR (idea de Raul: módulo de contagio de ETF), universo con opciones, 2 años de Massive (08/12/2026).
Mapa valor → ETF de sector (lista SECTOR_ETFS del bot): el ETF cuya rentabilidad en exceso del SPY más correlaciona con la del
valor (≥ 0,3); estimado con el año 1 y aplicado al año 2 y viceversa (sin mirar el mismo periodo).
Régimen del sector (sabido ese día): ETF sobre su media de 50 y volatilidad de 20 días bajo su mediana de 250 = «alcista tranquilo».
P1 momentum (20 % mejor tendencia 20 d + volumen 2–3×) según régimen del SPY × régimen del sector
P2 líder del sector (tendencia 20 d del valor − la de su ETF en el 20 % alto) en sector alcista tranquilo
P3 contagio: el ETF sube ≥ 1,5σ en el día y el valor se queda ≥ 1σ propio por detrás → ¿se pone al día? (y espejo a la baja)
P4 cambio de tendencia del sector: el ETF cierra sobre su media de 50 tras ≥ 20 sesiones por debajo → sus valores, 20/60 sesiones."""
import sys
sys.path.insert(0, "research/universo_opciones_20261207")
from motor_u import *
import motor as M
import motor_u as MU
SECTOR_ETFS = ["XLK", "XLF", "XLE", "XLV", "XLY", "XLP", "XLI", "XLB", "XLU", "XLRE", "XLC", "SMH", "SOXX", "IGV", "HACK", "CIBR",
               "KBE", "KRE", "XBI", "IBB", "OIH", "XOP", "XRT", "XHB", "ITB", "JETS", "ITA", "XAR", "XME", "SLX", "GDX", "GDXJ",
               "TAN", "ARKK", "ARKG", "ARKF", "BOTZ", "ROBO", "URA", "COPX", "LIT", "REMX", "MJ"]
ETFS = [e for e in SECTOR_ETFS if e in C.columns]
import sqlite3
cat = pd.read_sql("select ticker, category from snap", sqlite3.connect("/home/claude/hc/eod.sqlite")).drop_duplicates("ticker").set_index("ticker").category
stocks = [t for t in MU.UNI if t in C.columns and cat.get(t) == "Stocks"]
ex = lr.sub(lr["SPY"], axis=0)
y1 = C.index < "2025-11-25"
def mapping(mask):
    E_ = ex.loc[mask, ETFS]; S_ = ex.loc[mask, stocks]
    Z = lambda D: (D - D.mean()) / D.std()
    corr = (Z(S_).fillna(0).T @ Z(E_).fillna(0)) / (S_.notna().sum().values[:, None] - 1).clip(1)
    best = corr.idxmax(axis=1); val = corr.max(axis=1)
    return best.where(val >= 0.3)
map_for_y2 = mapping(y1); map_for_y1 = mapping(~y1)
print("valores con ETF asignado (mapa del año 1):", int(map_for_y2.notna().sum()), "de", len(stocks), "|", map_for_y2.value_counts().head(8).to_dict())
SEC = pd.DataFrame(np.nan, index=C.index, columns=C.columns, dtype=object)
for t in stocks:
    SEC.loc[y1, t] = map_for_y1.get(t); SEC.loc[~y1, t] = map_for_y2.get(t)
# regímenes de los ETF
Ce = C[ETFS + ["SPY"]]
v20 = np.log(Ce).diff().rolling(20).std(); medv = v20.rolling(250, min_periods=120).median()
bull = Ce > Ce.rolling(50).mean(); calm = v20 < medv
REGE = (bull & calm).where(medv.notna())                       # alcista tranquilo
def by_sector(Rdf):
    out = pd.DataFrame(np.nan, index=C.index, columns=C.columns)
    for e in ETFS:
        cols = [t for t in stocks if (SEC[t] == e).any()]
        if not cols: continue
        msk = (SEC[cols] == e)
        out[cols] = out[cols].where(~msk, pd.DataFrame(np.broadcast_to(Rdf[e].values[:, None], (len(C.index), len(cols))), index=C.index, columns=cols))
    return out
SECREG = by_sector(REGE.astype(float))                          # 1 = sector alcista tranquilo, 0 = no, NaN = sin ETF
SPYREG = pd.DataFrame(np.broadcast_to(REGE["SPY"].values[:, None], C.shape), index=C.index, columns=C.columns)
q20 = np.log(C / C.shift(20)).where(liq).rank(axis=1, pct=True)
mom = (q20 >= 0.8) & (vr >= 2) & (vr < 3) & liq

BOTH = (SPYREG == 1) & (SECREG == 1)
print("\nRobustez: momentum con volumen con SPY y sector alcistas tranquilos")
rows, _ = study("base (20 % mejor tendencia + volumen 2–3×)", mom & BOTH)
study("solo momentum (sin condición de volumen)", (q20 >= 0.8) & liq & BOTH)
study("momentum + volumen ≥ 2×", (q20 >= 0.8) & (vr >= 2) & liq & BOTH)
study("momentum + volumen ≥ 3× (euforia)", (q20 >= 0.8) & (vr >= 3) & liq & BOTH)
study("10 % mejor tendencia + volumen 2–3×", (q20 >= 0.9) & (vr >= 2) & (vr < 3) & liq & BOTH)
study("tendencia 60–80 % + volumen 2–3× (placebo)", (q20 >= 0.6) & (q20 < 0.8) & (vr >= 2) & (vr < 3) & liq & BOTH)
study("todos los valores en doble régimen (base)", liq & BOTH & pd.DataFrame(np.broadcast_to((np.arange(len(C.index)) % 5 == 0)[:, None], C.shape), index=C.index, columns=C.columns))
ev = (mom & BOTH).fillna(False); st = ev.stack(); st = st[st]
keep = pd.DataFrame(False, index=C.index, columns=C.columns); last = {}; pos = {d: i for i, d in enumerate(C.index)}
for d, t in st.index:
    if t not in last or pos[d] - last[t] >= 20: keep.at[d, t] = True; last[t] = pos[d]
r1, _ = study("una por valor cada 20 sesiones", keep)
rr = np.array([(C.shift(-60) / O.shift(-1) - 1).at[d, t] for d, t in zip(r1.date, r1.ticker)]); rr = rr[np.isfinite(rr)]
print(f"absoluto 60 ses. (una por valor): media {rr.mean()*100:+.1f} %, mediana {np.median(rr)*100:+.1f} %, sube {np.mean(rr>0)*100:.0f} % (n {len(rr)})")
r = rows.dropna(subset=["x60"]).copy(); r["q"] = pd.to_datetime(r.date).dt.to_period("Q")
print("por trimestre (60 ses.):"); print(r.groupby("q").x60.agg(["count", "mean", "median"]).assign(mean=lambda d: (d["mean"]*100).round(1), median=lambda d: (d["median"]*100).round(1)).T.to_string())
r["sector"] = [SEC.at[d, t] for d, t in zip(r.date, r.ticker)]
g = r.groupby("sector").x60.agg(["count", "mean"]).sort_values("count", ascending=False)
print("por sector (60 ses.):", ", ".join(f"{k} {int(v['count'])}: {v['mean']*100:+.1f}%" for k, v in g.head(10).iterrows()))
top = r.groupby("ticker").x60.sum().sort_values(ascending=False)
print("10 valores que más suman:", f"{top.head(10).sum()/r.x60.sum()*100:.0f} %", list(top.head(10).index))
