import sys, os, sqlite3, zipfile, tempfile, shutil
sys.path.insert(0, "/home/claude/tmad-swing-lab")
import pandas as pd
from swing_lab import history as H
out = sqlite3.connect("/home/claude/izz/etiquetas.sqlite")
out.execute("create table if not exists done (key text primary key)")
done = {r[0] for r in out.execute("select key from done")}
COLS = ["ticker", "captured_at_utc", "session_type", "category", "side", "current_price", "change_percent", "option_signal",
        "unusual_flow_signal", "otm_call_volume_z", "otm_put_volume_z", "momentum_score", "long_score", "total_gex", "gex_change",
        "iv_z_spread", "rvol", "trend"]
A = sorted([a for a in H._archive_assets() if a["kind"] == "intraday"], key=lambda a: a["key"])
for a in A:
    if a["key"] in done: continue
    td = tempfile.mkdtemp()
    try:
        zp = os.path.join(td, "z.zip"); H._download(a["id"], zp)
        with zipfile.ZipFile(zp) as zf:
            n = [x for x in zf.namelist() if os.path.basename(x).startswith("scanner_intraday") and x.endswith(".sqlite")][0]
            zf.extract(n, td)
        src = sqlite3.connect(os.path.join(td, n))
        have = [r[1] for r in src.execute("pragma table_info(scanner_snapshots)")]
        df = pd.read_sql(f"select {', '.join(c for c in COLS if c in have)} from scanner_snapshots", src); src.close()
        df["day"] = a["key"]
        df.to_sql("s", out, if_exists="append", index=False)
        out.execute("insert into done values (?)", (a["key"],)); out.commit()
        print(a["key"], len(df), flush=True)
    except Exception as e:
        print("fallo", a["key"], type(e).__name__, str(e)[:100], flush=True)
    finally:
        shutil.rmtree(td, ignore_errors=True)
print("FIN", flush=True)
