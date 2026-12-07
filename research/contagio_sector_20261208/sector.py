"""Situaciones de SECTOR (idea de Raul: módulo de contagio de ETF), universo con opciones, 2 años de Massive (08/12/2026).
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
print("\nP1 momentum con volumen según régimen (exceso frente a pares con opciones)")
for a, la in ((1, "SPY↑ tranquilo"), (0, "SPY no")):
    for b, lb in ((1, "sector↑ tranquilo"), (0, "sector no")):
        study(f"{la} · {lb}", mom & (SPYREG == a) & (SECREG == b))
r20 = np.log(C / C.shift(20)); er20 = by_sector(r20[ETFS + ["SPY"]].reindex(columns=ETFS + ["SPY"]))
rel = (r20 - er20).where(liq & SECREG.notna()).rank(axis=1, pct=True)
print("\nP2 líder de su sector (tendencia relativa a su ETF en el 20 % alto)")
study("líder · sector alcista tranquilo", (rel >= 0.8) & (SECREG == 1) & liq)
study("líder · sector no tranquilo/bajista", (rel >= 0.8) & (SECREG == 0) & liq)
study("rezagado (20 % bajo) · sector alcista tranquilo", (rel <= 0.2) & (SECREG == 1) & liq)
edz = (np.log(Ce).diff() / v20.shift(1))
EDZ = by_sector(edz[ETFS].reindex(columns=ETFS))
print("\nP3 contagio: día fuerte del ETF y el valor se queda atrás")
up_day = EDZ >= 1.5; dn_day = EDZ <= -1.5
er1 = by_sector(np.log(Ce).diff()[ETFS].reindex(columns=ETFS))
behind = (lr - er1) <= -sig; ahead = (lr - er1) >= sig
study("ETF sube fuerte, valor rezagado · sector tranquilo", up_day & behind & (SECREG == 1) & liq)
study("ETF sube fuerte, valor rezagado · resto", up_day & behind & (SECREG == 0) & liq)
study("ETF cae fuerte, valor aguanta · sector tranquilo", dn_day & ahead & (SECREG == 1) & liq)
study("ETF cae fuerte, valor aguanta · resto", dn_day & ahead & (SECREG == 0) & liq)
print("\nP4 cambio de tendencia del sector: el ETF recupera su media de 50 tras ≥ 20 sesiones por debajo")
below = ~bull
turn = bull & below.shift(1).rolling(20).sum().eq(20)
TURN = by_sector(turn[ETFS].astype(float).reindex(columns=ETFS))
study("valores del sector el día del cambio", (TURN == 1) & liq)
study("   · con momentum propio (20 % mejor tendencia)", (TURN == 1) & (q20 >= 0.8) & liq)
turn_dn = ~bull & bull.shift(1).rolling(20).sum().eq(20)
TD = by_sector(turn_dn[ETFS].astype(float).reindex(columns=ETFS))
study("valores del sector cuando el ETF PIERDE su media tras ≥ 20 sobre ella", (TD == 1) & liq)
