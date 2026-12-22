# PUT SURGE — 11/12/2026 (a raíz del tuit de Alessio y de la idea de Raul)

> **Corrección 22/12/2026:** este estudio usa la z de la foto de cierre, no el estado nocturno que publica Alessio. Ver `research/surge_nocturno_20261222`.

## 1. Índices y amplitud (`put_surge.py`, 84 sesiones del Scanner, 22/07–27/11)
PUT SURGE en SPY/QQQ/DIA/IWM: ~6–9 días cada uno, después sin dirección común. Tras una caída > 1 % del SPY, mucha
amplitud de put surge fue seguida de rebote (+1,7 % a 5 sesiones frente a −0,6 %; 5 contra 5 días). Amplitud alta en
días sin caída: el SPY bajó al día siguiente 8 de 9 veces (−0,4 %). Todo con muy pocos casos.

## 2. Valor a valor: put surge SIN movimiento del precio (`sin_movimiento.py`, 87 sesiones, 68.928 valor-días)
Exceso sobre beta × SPY desde el cierre. Referencia ≈ 0.
| Grupo | n | 1 ses. | 3 ses. | 5 ses. | 10 ses. |
|---|---:|---:|---:|---:|---:|
| Put surge (z ≥ 2) sin movimiento (|z día| < 0,5) | 2.499 | −0,24 % | −0,42 % (t −1,6) | −0,29 % | −0,88 % |
| … con z ≥ 3 | 1.163 | −0,25 % | **−0,62 % (t −2,6)** | −0,42 % (t −2,1) | −1,02 % (t −1,7) |
| Put surge tras caída (≤ −1σ) | 1.197 | −0,18 % | −0,62 % (t −0,6) | −1,04 % (t +0,2) | −1,45 % |
| Call surge sin movimiento (espejo) | 2.785 | +0,13 % | +0,06 % | −0,03 % | +0,36 % |
No anticipa movimientos más grandes (magnitud 0,74 frente a 0,77; caída ≥ 2σ en 5 sesiones 3,7 % frente a 2,7 %).
Por mes (5 sesiones): jul −0,9 %, ago +0,8 %, sep −0,5 %, oct −2,1 %, nov −0,6 %, dic 0,0 %.

## 3. Vencimiento corto con el mapa de calor (`corto_plazo.py`, 19 sesiones 06/11–03/12, 12 evaluables)
Puts OTM a ≤ 7 días ≥ 3 × su mediana y ≥ 500 contratos, sin movimiento: 173 casos, +2,3 % a 5 sesiones frente a +1,2 %
de referencia (subieron más que el mercado). Muestra demasiado corta y dentro de la caída y el rebote de noviembre.

## Lectura
La intuición va en la dirección correcta: un put surge fuerte sin que el precio se haya movido va seguido de algo peor que
el mercado (−0,6 % a 3 sesiones con z ≥ 3), pero el efecto es pequeño, no anticipa caídas grandes y no sale todos los
meses. Lo de vencimiento corto no se puede medir todavía (19 sesiones). Candidato para seguir en papel.

## 4. Espejo con CALL SURGE (`call_surge.py`, `corto_plazo.py call`)
| Grupo | n | 1 ses. | 3 ses. | 5 ses. | 10 ses. |
|---|---:|---:|---:|---:|---:|
| Call surge sin movimiento | 2.785 | +0,13 % (t 1,2) | +0,06 % | −0,03 % | +0,36 % |
| … con z ≥ 3 | 1.195 | +0,12 % | +0,10 % | 0,00 % | +0,44 % |
| … y puts sin surge | 2.385 | +0,18 % (t 1,5) | +0,08 % | −0,02 % | +0,58 % |
| Call surge tras subida | 1.158 | +0,05 % | +0,13 % | +0,14 % | +1,24 % (t 1,0) |
| Call surge tras caída | 991 | +0,20 % | +0,26 % | +0,54 % | −0,48 % |
Referencia ≈ −0,1 %. Nada con t ≥ 2; tampoco más subidas grandes (≥ 2σ en 5 sesiones: 3,2 % frente a 3,4 %).
Vencimiento corto (19 sesiones): calls OTM ≤ 7 días anómalas sin movimiento +0,8 % a 5 sesiones frente a +1,2 % de
referencia (208 casos): nada. Asimetría: la compra de puts sin movimiento lleva algo de información (pequeña); la de calls,
no. La única pista alcista con calls sigue siendo REBOTE_CALLS (call surge en valores hundidos, +2,4 % a 20 sesiones).
