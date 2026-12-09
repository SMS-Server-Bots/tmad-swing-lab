"""¿Se puede saber en tiempo real si el mercado está premiando SEGUIR o GIRAR los movimientos de los valores que más se
mueven? Régimen = media de los últimos W días ya cerrados de la estrategia «girar» (en contra del movimiento del día,
5 sesiones, exceso sobre beta × SPY). Si es > 0 hoy se gira; si no, se sigue. Solo usa operaciones cerradas antes de hoy."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, "/home/claude/tmad-swing-lab")
from swing_lab.gex_strike_track import nw_t
X = pd.read_csv("giro_18m.csv.gz")
for et, g in (("todos los del decil", X), ("día a favor de la tendencia", X[X.con])):
    for h in (3, 5):
        d = g.groupby("S")[f"f{h}"].mean().dropna()
        follow = -d - 0.004
        print(f"\n{et}, {h} sesiones: girar siempre {d.mean()*100:+.2f} % (t {nw_t(d.values, h-1):+.1f}) | seguir siempre {follow.mean()*100:+.2f} %")
        for W in (20, 40, 60):
            reg = d.shift(h + 1).rolling(W, min_periods=W // 2).mean()      # solo días cuya operación ya cerró
            strat = np.where(reg > 0, d, follow)
            s = pd.Series(strat, index=d.index)[reg.notna()]
            on = (reg[reg.notna()] > 0).mean()
            half = s.index[len(s) // 2]
            print(f"  ventana {W:>2} días: adaptativa {s.mean()*100:+.2f} % por operación (t {nw_t(s.values, h-1):+.1f}; "
                  f"{(s>0).mean()*100:.0f} % días +; gira el {on*100:.0f} % de los días) | 1ª mitad {s[s.index<half].mean()*100:+.2f} % | 2ª {s[s.index>=half].mean()*100:+.2f} %")
