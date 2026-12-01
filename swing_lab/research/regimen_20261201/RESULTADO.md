# Módulo de régimen de mercado — primera prueba (01/12/2026)

Datos: Massive grouped daily 25/11/2024–20/11/2026 (499 sesiones, todo el mercado) e índice Nasdaq-100 desde 02/2023.
9 reglas clásicas fijadas antes de ver resultados (`regimen.py`); largo si la regla dice sí, corto si no; entrada en la
apertura siguiente, salida a 5 sesiones; 345 días evaluables (07/2025–11/2026).

- **SPY:** ninguna regla con t ≥ 2. Las mejores: reversión 5 sesiones (t 1,8; mitades +0,38 / +0,09 %), crédito HYG/LQD
  (t 1,7, pero −0,10 / +0,59 por mitades), comprar caídas en tendencia (t 1,4).
- **Cesta de más movimiento** (decil superior de volatilidad, solo acciones del universo TMAD): ninguna con t ≥ 2;
  la reversión es la más estable (+0,59 % a 5 s, t 1,1, mitades +0,41 / +0,76).
- Aviso de datos: sin filtrar, la cesta se llenaba de ETF apalancados de una acción (NBIL, LITX…) que se deprecian solos
  (−1,15 % cada 5 sesiones). Hay que limitar siempre al universo de acciones.
- **Comprobación con más historia (`regimen_ndx.py`, Nasdaq-100):** en 09/2023–06/2025, periodo no usado para elegir,
  la reversión no funciona (−0,06 % a 5 s, t −0,3) y comprar caídas en tendencia tampoco (−0,21 %, t −1,1).

**Conclusión:** con reglas de mercado sencillas tampoco se anticipa la dirección. No se añade ninguna estrategia de
régimen al laboratorio.
