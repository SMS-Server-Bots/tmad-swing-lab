# Movimiento implícito (IV del mapa de calor de TMAD) frente al movimiento real — 08/12/2026, noche

Datos: fotos diarias del mapa de calor de opciones (IV por contrato, ~920 valores, sesiones 06/11–03/12, archivos semanales
W46–W49 del bot) + precios de Massive hasta el 07/12.

## Resultados empresariales (implicito.py; piloto, 76 casos del final de la temporada)
Foto de la sesión anterior al anuncio; implícito = 0,8 × IV ATM × √(días/365) del primer vencimiento que cubre la reacción.
- Implícito mediano 10,8 %, real 6,6 %: **real/implícito 0,68 de mediana; solo el 30 % se mueve más de lo implícito.**
- El historial de reacciones del valor frente a su IV no anticipa nada (correlación 0,01).
Las opciones sobrepagan el movimiento de resultados. La prueba de verdad: temporada de enero (~700 casos, calendario ya hecho).

## ¿Cuándo se mueve un valor MÁS de lo que descuenta su IV? (baratas.py; sin resultados en la ventana)
9.827 valor-sesiones (16 sesiones, 931 valores). Volatilidad realizada de los 5 días siguientes / IV ATM a 30 días:
mediana 0,88; más que lo implícito el 41 %. Correlación de rango por sesión con ese cociente:
| Candidata | IC medio (t, 14 sesiones) | Cociente quintil alto vs bajo |
|---|---|---|
| Volatilidad realizada 20 d / IV 30 d | **+0,23 (t 7,3)** | **1,02 vs 0,77** |
| Volatilidad realizada 20 d | +0,21 (t 3,9) | 1,04 vs 0,79 |
| Pendiente (IV corta / IV 30 d) | +0,12 (t 5,0) | 0,99 vs 0,86 |
| Nivel de IV 30 d | +0,12 (t 2,3) | 0,95 vs 0,81 |
| Cambio de OI calls − puts | +0,07 (t 2,7) | 0,93 vs 0,87 |
| Inclinación de gamma (GEX) | −0,03 (t −0,8) | 0,90 vs 0,88 |
Lectura: la IV se queda corta cuando el valor YA viene moviéndose más de lo que la IV dice (la volatilidad persiste); ahí las
opciones salen a precio justo (cociente ~1), y en el resto están caras (0,77–0,88). El GEX no ayuda. Solo 16 sesiones (con la
caída y el rebote de noviembre): confirmar con más semanas.
