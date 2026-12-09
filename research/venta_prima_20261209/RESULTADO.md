# ¿Deja dinero vender opciones cuando están caras? — 09/12/2026, noche

Pregunta de Raul: «cobrar cuando las opciones están caras y evitar lo que se va a hundir».
Datos: fotos diarias del mapa de calor de TMAD (IV por contrato y strike, W46–W49; entradas 09/11–03/12, 18 sesiones)
y cierres de Massive hasta el 07/12. Script: `venta_prima.py`; operaciones simuladas en `simulacion.csv`.

## Método
Para cada valor y sesión S: vencimiento más cercano de 4–10 días, strike ATM, alas en el strike más cercano a
±2 × movimiento implícito (0,8 × IV × √(días/365)). Cada pata con Black-Scholes y su propia IV (incluye el skew).
Venta al cierre de S y liquidación al vencimiento. Straddle corto (riesgo ilimitado; resultado en % del crédito) e
iron fly corto (riesgo limitado; resultado en % de la pérdida máxima = capital en riesgo). Costes: 0 %, 5 % y 10 % del
valor de las patas al entrar. OI ATM ≥ 100, precio ≥ 5 $. Sin resultados entre S y el vencimiento (muestra A) o
justo antes de resultados (muestra B). «Riesgo de desplome» = valor JOVEN o con dilución SEC en los 90 días previos.

## Resultados (iron fly, coste 5 %; media por operación sobre el capital en riesgo)
| Muestra | n | Media | Mediana | Gana | Sesiones + |
|---|---:|---:|---:|---:|---:|
| A) Sin resultados, todos | 5.031 | −25 % | −26 % | 37 % | 7/18 |
| A1) Quintil más caro (RV20/IV bajo) | 1.015 | −20 % | −17 % | 39 % | 8/18 |
| A2) A1 sin riesgo de desplome | 847 | −19 % | −16 % | 40 % | 9/18 |
| A3) Quintil a precio justo (RV20/IV alto) | 1.009 | −30 % | −33 % | 33 % | 5/18 |
| A5) Entradas 09/11–16/11 (vencen en la caída) | 2.688 | −51 % | −66 % | 19 % | 1/6 |
| A6) Entradas 17/11–03/12 | 2.343 | +3,5 % | +10,5 % | 57 % | 6/12 |
| B) Resultados, todos | 50 | +0,8 % | +16 % | 62 % | 4/10 |
| B1) Resultados sin riesgo de desplome | 36 | −0,1 % | +14 % | 61 % | 5/9 |

Sin costes el cuadro es parecido (A: −22 %; A6: +8 %; B: +6 %). Movimiento real / implícito por sesión (mediana de
|R| / σ√T; lo justo es 0,67): 1,2–1,65 en las entradas del 10 al 16/11 y 0,36–0,93 en el resto.

## Lectura
- Vender prima semanal en estas 4 semanas **perdió dinero**, también con riesgo limitado y también en el quintil
  «caro». Todo lo pierde la semana de la caída del 20/11: las ventas del 10–16/11 perdieron la mitad del capital en
  riesgo; las 12 sesiones tranquilas ganaron poco (+3,5 % con costes), no lo suficiente para compensar.
- El cociente 0,77 de MOV_IV (realizada 5 d / IV 30 d) no se traduce en beneficio vendiendo semanales: la opción
  semanal tiene su propia IV y el resultado lo deciden las colas.
- El filtro de desplome (jóvenes/dilución) apenas cambia nada dentro del universo de opciones (A1 → A2: +1 punto).
- Resultados: gana el 62 % de las veces y la mediana es +16 %, pero la media queda en ~0 con costes y solo 50 casos.
  Es la única versión que no pierde; la prueba de verdad es enero (~700 casos).
- Todo el periodo fue de régimen APAGADO (SPY bajo su media de 50 y volatilidad 20 d ≈ 2× su mediana anual). Vender
  prima en mercado nervioso es justo lo que falla; la versión clásica es vender en mercado tranquilo, y eso no se puede
  probar todavía: no hay IV por strike de ninguna época tranquila. Las semanas nuevas del mapa de calor se archivan
  (`2026-Wxx.zip` en las releases `tmad-data-archive-*` del bot, con `flow_2026-Wxx.sqlite`), así que este script se puede repetir cuando haya más semanas y otro régimen.
