"""Ideas de investigación sacadas de la LÓGICA de los módulos del bot (03/12/2026, fijadas antes de mirar).
T1 CORE «sobreextensión/FOMO» (scanner_intelligence._overextension: día ≥ +7 %, RVOL ≥ 3, lejos del VWAP): el bot la usa solo como
   penalización. Con la lección de SPIKE_FADE: ¿importa dónde cierra frente al VWAP del día? (Massive trae el VWAP diario, 2 años)
   T1a día ≥ +7 % y volumen ≥ 3×, cierre POR DEBAJO del VWAP del día → BAJA
   T1b igual, cierre ≥ 5 % por ENCIMA del VWAP (sigue extendido) → ¿?
T2 Confirmación apalancada (relational_features._leveraged_confirmation), al revés: euforia minorista.
   T2a el producto apalancado ALCISTA de un valor/índice negocia ≥ 3× su volumen y el subyacente sube ≥ 1σ → el subyacente BAJA después
   T2b el producto INVERSO negocia ≥ 3× y el subyacente cae ≤ −1σ (pánico minorista) → el subyacente SUBE después
T3 Asimetría de muros del GEX (gex_intelligence._wall_asymmetry): recorrido hasta el muro de calls / riesgo hasta el muro de puts.
   Cuanto mayor, mejor para largos (lectura del bot). Universo TMAD, 4 meses.
Signo + = a favor de la lectura indicada. Referencia de igual volatilidad y tamaño, entrada en la apertura siguiente."""
import sys, sqlite3
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *
VW = m.pivot(index="date", columns="ticker", values="vw").sort_index().reindex(index=C.index, columns=C.columns)
day = C / C.shift(1) - 1
print("T1 sobreextensión del CORE (2 años)")
ext = (day >= 0.07) & (vr >= 3) & liq
study("  T1a día ≥ +7 %, vol ≥ 3×, cierre BAJO el VWAP → baja", ext & (C < VW), -1)
study("  T1b igual, cierre ≥ 5 % SOBRE el VWAP → baja", ext & (C >= VW * 1.05), -1)
study("  T1c igual, cierre entre VWAP y +5 % → baja", ext & (C >= VW) & (C < VW * 1.05), -1)
print("\nT2 productos apalancados (2 años)")
BULL = {"TSLA": ["TSLL"], "NVDA": ["NVDL"], "AAPL": ["AAPU"], "GOOGL": ["GGLL"], "AMZN": ["AMZU"], "MSFT": ["MSFU"],
        "META": ["METU"], "NFLX": ["NFLU"], "AMD": ["AMDL"], "COIN": ["CONL"], "MSTR": ["MSTU", "MSTX"],
        "QQQ": ["TQQQ", "QLD"], "SPY": ["UPRO", "SPXL"], "IWM": ["TNA", "UWM"], "DIA": ["UDOW"], "SMH": ["SOXL"],
        "XLF": ["FAS"], "XBI": ["LABU"], "XLE": ["ERX"], "GDX": ["NUGT"], "TLT": ["TMF"], "KRE": ["DPST"], "XRT": ["RETL"]}
BEAR = {"TSLA": ["TSLQ", "TSLS"], "NVDA": ["NVDS", "NVDQ"], "AAPL": ["AAPD"], "GOOGL": ["GGLS"], "AMZN": ["AMZD"],
        "MSFT": ["MSFD"], "META": ["METD"], "NFLX": ["NFLD"], "AMD": ["AMDS"], "MSTR": ["MSTZ"], "QQQ": ["SQQQ", "QID"],
        "SPY": ["SPXS", "SPXU", "SH"], "IWM": ["TZA", "TWM"], "DIA": ["SDOW", "DXD"], "SMH": ["SOXS"], "XLF": ["FAZ"],
        "XBI": ["LABD"], "XLE": ["ERY"], "GDX": ["DUST"], "TLT": ["TMV", "TBT"]}
liq_any = (C.shift(1) >= 5) & sig.notna()
def prod_cond(mapping, vthr, zcond):
    out = pd.DataFrame(False, index=C.index, columns=C.columns)
    for par, prods in mapping.items():
        if par not in C.columns: continue
        spike = None
        for p in prods:
            if p in vr.columns:
                s = vr[p] >= vthr
                spike = s if spike is None else (spike | s)
        if spike is None: continue
        out[par] = spike.fillna(False) & zcond[par].fillna(False) & liq_any[par].fillna(False)
    return out
study("  T2a apalancado alcista ≥ 3× + subyacente ≥ +1σ → baja", prod_cond(BULL, 3, dz >= 1), -1)
study("     control: subyacente ≥ +1σ sin volumen raro en el apalancado (< 1,5×)", prod_cond({k: v for k, v in BULL.items()}, 0, dz >= 1) & ~prod_cond(BULL, 1.5, dz >= 1), -1)
study("  T2b inverso ≥ 3× + subyacente ≤ −1σ → sube", prod_cond(BEAR, 3, dz <= -1), 1)
study("     control: subyacente ≤ −1σ sin volumen raro en el inverso (< 1,5×)", prod_cond(BEAR, 0, dz <= -1) & ~prod_cond(BEAR, 1.5, dz <= -1), 1)
print("\nT3 asimetría de muros del GEX (universo TMAD, 4 meses)")
o = pd.read_sql("select snapshot_date, ticker, put_wall_pct, call_wall_pct, is_canonical_daily_close, observed_at_utc from obs",
                sqlite3.connect("/home/claude/izz/adaptive/modulos.sqlite"))
o["is_canonical_daily_close"] = pd.to_numeric(o.is_canonical_daily_close, errors="coerce").fillna(0)
o = o.sort_values(["is_canonical_daily_close", "observed_at_utc"]).groupby(["snapshot_date", "ticker"]).tail(1)
for c in ("put_wall_pct", "call_wall_pct"): o[c] = pd.to_numeric(o[c], errors="coerce")
o = o[(o.call_wall_pct > 0) & (o.put_wall_pct < 0)]
o["ratio"] = np.log(o.call_wall_pct / (-o.put_wall_pct))
R = o.pivot_table(index="snapshot_date", columns="ticker", values="ratio").reindex(index=C.index, columns=C.columns)
qr = R.rank(axis=1, pct=True)
study("  T3 recorrido/riesgo en el 20 % más alto → sube", (qr >= 0.8) & liq, 1)
study("     recorrido/riesgo en el 20 % más bajo → sube", (qr <= 0.2) & liq, 1)
