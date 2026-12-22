import subprocess,zipfile,sqlite3,os,sys,pandas as pd
L=[l.split() for l in open('zips.txt')]; k=int(sys.argv[1]); os.makedirs('pas',exist_ok=True); R='SMS-Server-Bots/tmad-dual-bot'
for a,n in L[k::2]:
    o=f'pas/{n[:-4]}.pkl'
    if os.path.exists(o): continue
    try:
        z=f'/tmp/z{k}.zip'; subprocess.run(f'gh api -H "Accept: application/octet-stream" repos/{R}/releases/assets/{a} > {z}',shell=True,check=True)
        Z=zipfile.ZipFile(z); m=[x for x in Z.namelist() if 'scanner_intraday' in x][0]; open(f'/tmp/s{k}.db','wb').write(Z.read(m))
        c=sqlite3.connect(f'/tmp/s{k}.db'); cols=[r[1] for r in c.execute('pragma table_info(scanner_snapshots)')]
        w=[x for x in ['ticker','captured_at_utc','snapshot_date','session_type','current_price','change_percent','otm_call_volume_z','otm_put_volume_z','unusual_flow_signal','momentum_score','gex_change','total_gex','rvol'] if x in cols]
        pd.read_sql(f"select {','.join(w)} from scanner_snapshots",c).to_pickle(o); c.close()
    except Exception as e: print(n,type(e).__name__,e)
