# La lista EOD de «lo mejor posicionado para moverse en ≤ 7 días» con 18 meses de datos — 10/12/2026 (madrugada)

Pregunta de Raul (09/12, 23:52): «¿no podemos saber qué es lo mejor posicionado para un movimiento a máx. 7 días vista
(o más si la situación sigue favorable) y tener esa lista EOD?». Esa lista es MOVE_TREND_V1 (en papel desde el 11/11).
Réplica con Massive (barras diarias), universo con opciones y líquido, señales del 20/06/2025 al 04/12/2026
(368 días, 39.985 señales, 19.696 entradas). Scripts: `move_trend_2y.py` (señales y marcas), `analiza.py`, `analiza2.py`.

## 1. MOVE_TREND tal cual pierde
| Versión | Media | Mediana | Gana | t |
|---|---:|---:|---:|---:|
| Ruptura + stop dinámico 2×ATR (pesimista) | −0,83 % | −5,6 % | 30 % | −2,0 |
| Ídem, orden de toques neutro | −0,02 % | −5,4 % | 33 % | −0,5 |
| Mismos valores y lado, aguantar 5 sesiones | −0,29 % | −0,8 % | 48 % | −0,4 |
| Aguantar 7 sesiones | −0,21 % | −1,0 % | 47 % | −0,2 |
| Aguantar 7 con stop de catástrofe 3×ATR | −0,27 % | −1,1 % | 47 % | −0,3 |
| Aguantar 10 sesiones | +0,07 % | −1,0 % | 48 % | +0,1 |
Exceso sobre beta × SPY en el mismo lado: ≈ 0 en todos los plazos. Por trimestre va de +3,4 % (2025 T3, mercado
alcista) a −3,4 % (2026 T3). El stop de 2×ATR en valores de tanto recorrido salta casi siempre (gana el 30 %).
Coincide con lo que ya decía la regla al congelarla (−1,24 % con la secuencia intradía de ago–oct). Los +2,75 % de
noviembre en papel son la caída del mercado (todo cortos).

## 2. Marcas (exceso a 7 sesiones sobre beta × SPY)
Ninguna llega a t 2 salvo una:
- **LARGOS fuera de mercado alcista tranquilo: −2,6 % (t −2,3)**; dentro +0,7 % (t 0,6). Coincide con
  MOMENTUM_REGIMEN: los largos solo tienen sentido con el SPY sobre su media de 50 y volatilidad baja.
- Largos joven + dilución −1,7 % (t −1,6); con resultados en la ventana −1,6 %.
- Cortos: joven + dilución mediana +3,7 % (gana el 60 %) pero media +1,6 % con t 1,1; momentum alto +1,6 % (t 0,7).
  Dirección coherente con lo encontrado a 20 sesiones, sin significación a 7.

## Lectura
A 7 sesiones, en el universo con opciones, elegir «lo que más se va a mover» y ponerse del lado del mercado no tiene
ventaja en 18 meses, ni con las marcas. Lo que sí tiene evidencia (dilución en jóvenes, momentum en mercado tranquilo,
REBOTE_CALLS) actúa a 20–60 sesiones, no a 7. La lista EOD útil es la de esas situaciones, con su plazo.
