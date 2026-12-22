# Surge con la etiqueta DEFINITIVA de la app — 22/12/2026 (revisión de toda la línea de surge)

> **Corrección (22/12, tarde; ver `research/auditoria_20261222`):** el CALL − PUT de +0,43 % se apaga por ventanas en la prueba de robustez (+0,75/+0,25/+0,10), con t 1,6 en unidades de volatilidad y 1,4 en mediana: pista débil, no efecto establecido. REBOTE_CALLS se recalculó con el momentum también corregido: +1,5 % a 20 sesiones frente a hundidos sin etiqueta (t 2,3), sensible al corte.
> Medido como operación real (media por día, sin igualar por movimiento), CALL − PUT es +0,04 % (t 0,1): `research/ventaja_20261222`.

## 1. Qué fallaba
- La app guarda un historial por sesión con la etiqueta definitiva (`/api/stock/{t}` → `history[]`). High = z 2–3, Very High ≥ 3, Low ≤ −2.
- La foto de cierre del Scanner no la lleva de forma fiable: del 22/07 al 15/10 recogía el 63 % de los surges de la sesión; después, 5 de 13 (muestra mínima). USO 17/12: definitivo CALL SURGE; en nuestras 7 pasadas solo aparece a las 17:35 y la foto de cierre da z 0,50.
- Del 22/07 al 15/10 la primera pasada del día siguiente coincide al 100 % con la definitiva (1.762 de 1.762); desde el 16/10, 92 % (n 84; 70 % de las que tienen etiqueta, n 20).
- Teníamos sin usar para surge las etiquetas definitivas del 17/04 al 24/07 (~900 valores al día) en `tmad-legacy-scanner-cold-v1` y W30.
- Estudios que usaron la etiqueta/z de la foto (revisar antes de citarlos): alessio, combinaciones, combinatoria (CALL_FADE), deriva/opciones, etiquetas_escaner, eventos_scanner (REBOTE_CALLS), arranque_perfil, opciones_politicas, put_surge, posicionamiento, scanner_filtros, surge_intradia y, en swing_lab/research, surge_test, events, etf_putsurge, gex_activity y calib_touch. Los de precio y volumen con Massive no se ven afectados.

## 2. Resultado (121.668 valor-días, 148 sesiones, entrada en la apertura siguiente)
Exceso frente a valores del mismo día, sin etiqueta, mismo movimiento y mismo tipo. Ventanas: abr–jul (independiente) / jul–oct / oct–dic (etiqueta aproximada).
| Grupo | n | 5 ses. | 10 ses. | 20 ses. |
|---|---:|---|---|---|
| CALL SURGE, acciones | 9.389 | +0,19 % (t 2,2) [+0,2/+0,2/+0,1] | +0,38 % (t 2,4) [+0,5/+0,4/−0,1] | +0,26 % (t 1,5) |
| CALL SURGE, ETF | 1.408 | −0,02 % | −0,25 % (t −1,3) | −0,24 % |
| CALL SURGE y GEX sube > 100 % | 2.499 | +0,47 % (t 0,5) [+0,3/+0,4/+1,3] | +0,64 % (t 1,0) | +0,80 % (t −0,6) |
| PUT SURGE | 10.715 | −0,20 % (t −1,9) [−0,2/−0,1/−0,4] | −0,07 % | +0,05 % |
| PUT SURGE, ETF | 1.366 | −0,45 % (t −2,2) [−0,4/−0,1/−1,3] | −0,17 % | +0,05 % |
| CALL FADE | 3.193 | +0,23 % (t 2,0) | −0,14 % | −0,45 % (t −1,3) [+0,2/−1,8/−1,0] |
| REBOTE_CALLS | 770 | −0,11 % | +0,06 % | +1,60 % (t 1,3) [+0,5/+3,5/+0,6] |

**Acciones, CALL SURGE − PUT SURGE a 5 sesiones: +0,43 % (t 2,4), positivo en las tres ventanas (+0,59/+0,31/+0,25) y en el 61 % de 133 días.** Las medianas de cada grupo son ≈ 0 o negativas.

## 3. Lectura
- Primer indicio direccional del Scanner que sale en tres ventanas, una de ellas sin usar antes. Es pequeño: con ~0,2 % de coste por lado casi desaparece. Sirve como ingrediente o filtro, no como sistema.
- En ETF, lo que suele publicar Alessio, el call surge no aporta.
- CALL_FADE no se repite en abr–jul; REBOTE_CALLS mantiene el signo pero sin significación. Ambas siguen en papel sin cambios.
- Se miraron ~20 grupos: los t individuales no están corregidos.

## 4. Siguiente
- `ops/CAPTURAR_HISTORIAL_DEFINITIVO.ps1` en el VPS: ~30 sesiones definitivas de todo el universo (10/11–21/12) para sustituir la ventana aproximada.
- Hipótesis congelada SURGE_DEF_LS: CALL − PUT en acciones a 5 sesiones > 0 con t ≥ 2 en ≥ 40 sesiones desde el 22/12.
- Sin probar: posicionamiento COT de la CFTC (semanal, público) × call surge en ETF de materias primas y divisas.
