"""Dilución previa según la SEC (EDGAR) para las señales de valores jóvenes (05/12/2026; research/sec_20261205).

Estudio 2 años: SOBREEXTENSION en joven con emisión/registro/PIPE en los 90 días ANTES → −26 % a 20 sesiones (t 4,1;
mediana −31 %; cae el 80 %) frente a −7 % sin ellos; segundo fallo en joven → −33 % (t 11; cae el 89 %) frente a −9 %.
  Emisión efectiva: 424B1/424B4/424B5/424B7. Registro: S-1, F-1, S-3, F-3 (y /A). PIPE: 8-K con item 3.02.
Fuente: base completa en <WorkDir>/edgar/edgar_filings.csv.gz (descarga de ops/edgar_filings_fetch.py; si falta, se baja de
la release «edgar-filings») + consulta diaria a data.sec.gov SOLO de los valores con señal reciente. La SEC exige un
User-Agent con contacto: variable de entorno SEC_USER_AGENT (en Windows también se lee de la del usuario). Sin ella, o si
la SEC no responde, se usa solo la base y no se rompe nada.
"""
from __future__ import annotations

import json
import os
import subprocess
import time
import urllib.request

import pandas as pd

EFF = {"424B1", "424B4", "424B5", "424B7"}
REG = {"S-1", "S-1/A", "F-1", "F-1/A", "S-3", "S-3/A", "F-3", "F-3/A"}
DAYS_PRE = 90
EDGAR_DIR = "edgar"
BASE = os.path.join(EDGAR_DIR, "edgar_filings.csv.gz")
RECENT = os.path.join(EDGAR_DIR, "edgar_recientes.csv")


def _ua() -> str | None:
    ua = os.environ.get("SEC_USER_AGENT")
    if not ua and os.name == "nt":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                ua = winreg.QueryValueEx(k, "SEC_USER_AGENT")[0]
        except OSError:
            ua = None
    return ua or None


def _get(url: str, ua: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept-Encoding": "identity"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def _ensure_base() -> None:
    if os.path.exists(BASE):
        return
    os.makedirs(EDGAR_DIR, exist_ok=True)
    r = subprocess.run(["gh", "release", "download", "edgar-filings", "--repo", "SMS-Server-Bots/tmad-swing-lab",
                        "-p", "edgar_filings.csv.gz", "-D", EDGAR_DIR, "--clobber"], capture_output=True, text=True)
    if r.returncode != 0:
        print(f"DILUCIÓN: sin base EDGAR ({r.stderr.strip()[:120]})")


def refresh(tickers: list[str]) -> str:
    """Actualiza las presentaciones recientes de esos valores desde data.sec.gov (pocas peticiones)."""
    ua = _ua()
    if not ua:
        return "sin SEC_USER_AGENT: solo la base descargada"
    os.makedirs(EDGAR_DIR, exist_ok=True)
    try:
        m = json.loads(_get("https://www.sec.gov/files/company_tickers.json", ua))
    except Exception as ex:
        return f"SEC no responde ({type(ex).__name__}): solo la base"
    cik = {v["ticker"].upper(): int(v["cik_str"]) for v in m.values()}
    rows, ok, miss = [], 0, 0
    for t in sorted(set(tickers)):
        c = cik.get(t) or cik.get(t.replace(".", "-"))
        if not c:
            miss += 1; continue
        try:
            b = json.loads(_get(f"https://data.sec.gov/submissions/CIK{c:010d}.json", ua)).get("filings", {}).get("recent", {})
            for k in range(len(b.get("form", []))):
                form = b["form"][k]
                if form in EFF or form in REG or form in ("8-K", "8-K/A"):
                    rows.append(dict(ticker=t, cik=c, form=form, filing_date=b["filingDate"][k],
                                     items=(b.get("items") or [""] * (k + 1))[k]))
            ok += 1
        except Exception:
            miss += 1
        time.sleep(0.2)
    if rows:
        new = pd.DataFrame(rows)
        old = pd.read_csv(RECENT, dtype=str) if os.path.exists(RECENT) else pd.DataFrame(columns=new.columns)
        pd.concat([old, new.astype(str)]).drop_duplicates(["ticker", "form", "filing_date", "items"]).to_csv(RECENT, index=False)
    return f"SEC consultada: {ok} valores al día, {miss} sin datos"


def filings() -> tuple[pd.DataFrame, set]:
    """Presentaciones de dilución y conjunto de valores que la SEC cubre (con o sin dilución)."""
    _ensure_base()
    parts = [pd.read_csv(p, dtype=str, usecols=["ticker", "form", "filing_date", "items"]) for p in (BASE, RECENT) if os.path.exists(p)]
    if not parts:
        return pd.DataFrame(columns=["ticker", "form", "filing_date", "items", "kind", "d"]), set()
    f = pd.concat(parts).drop_duplicates()
    covered = set(f.ticker)
    f["kind"] = None
    f.loc[f.form.isin(EFF), "kind"] = "emisión"
    f.loc[f.form.isin(REG), "kind"] = "registro"
    f.loc[f.form.isin(["8-K", "8-K/A"]) & f["items"].fillna("").str.contains("3.02", regex=False), "kind"] = "PIPE"
    f = f[f.kind.notna()].copy()
    f["d"] = pd.to_datetime(f.filing_date)
    return f, covered


def annotate(R: pd.DataFrame, f: pd.DataFrame, covered: set) -> pd.DataFrame:
    """Añade dilucion_90d (sí/no/sin datos) y su tipo a cada señal (date, ticker)."""
    R = R.copy()
    G = {t: g for t, g in f.groupby("ticker")}
    out, kinds = [], []
    for d, t in zip(R.date, R.ticker):
        g = G.get(t)
        if g is None:
            out.append("no" if t in covered else "sin datos"); kinds.append(""); continue
        dd = pd.Timestamp(d)
        w = g[(g.d > dd - pd.Timedelta(days=DAYS_PRE)) & (g.d < dd)]
        out.append("sí" if len(w) else "no"); kinds.append(", ".join(sorted(set(w.kind))))
    R["dilucion_90d"], R["dilucion_tipo"] = out, kinds
    return R


def split_scoreboard(R: pd.DataFrame, version: str) -> str:
    lines = [f"### {version}: según dilución previa (SEC, 90 días)", "",
             "| Modo | Dilución previa | Cerrados | Exceso medio 20 ses. | Mediana | Aciertos | Abiertos |",
             "|---|---|---:|---:|---:|---:|---:|"]
    for mode in ("PROSPECTIVE", "HISTORICAL"):
        for v in ("sí", "no", "sin datos"):
            x = R[(R["mode"] == mode) & (R.dilucion_90d == v)]
            c = x[x.status == "CERRADO"]
            if not len(x):
                continue
            lines.append(f"| {mode} | {v} | {len(c)} | " + (f"{c.excess20.mean()*100:+.2f} % | {c.excess20.median()*100:+.2f} % | "
                         f"{(c.excess20 < 0).mean()*100:.0f} % |" if len(c) else "— | — | — |") + f" {int((x.status != 'CERRADO').sum())} |")
    lines += ["", "Estudio: con dilución previa −26 % (SOBREEXT joven) y −33 % (segundo fallo joven); sin ella −7 % y −9 %."]
    return "\n".join(lines)
