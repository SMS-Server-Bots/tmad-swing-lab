# Auditoría de todo el research — 22/12/2026

Petición de Raul: «revisa y audita todo el research, porque hemos llegado a conclusiones equivocadas».

## 1. Causa raíz
La foto de cierre del Scanner (16–19 h NY) guarda casi siempre los valores del **día anterior** en momentum, long_score, option_signal, pc_ratio y etiqueta/z de surge. La app publica los definitivos entre las 18 y las 22 h NY (00:00–04:00 Madrid). De 77 días, 65 enteros eran del día anterior, 9 correctos y 3 mixtos. GEX total y precio sí son del día.
Consecuencia: los estudios del Scanner medían una señal con un día de retraso y, en los surges, a menudo la de otra sesión.

Panel corregido: 17/04–18/12, ~147 sesiones, ~900 valores/día. Etiqueta definitiva exacta hasta el 15/10; aproximada después (92 %, y 70 % de las que llevan etiqueta, n 20). Entrada siempre en la apertura siguiente.

## 2. Veredicto por estudio
| Estudio | Dato | Veredicto |
|---|---|---|
| masivo, ideas (SOBREEXT), edad_y_resultados | Massive | **VÁLIDO.** Reescrito desde cero con guarda de splits: SOBREEXT joven −14,1 % a 20 ses. (n 775, t −9,0; 9 de 9 trimestres). Veteranos −1,9 % (t −1,1) |
| secuencias (2º fallo joven) | Massive | **VÁLIDO, algo menor:** −14,7 % (n 266, t −7,8), no −18 %. 2026 T4 va en contra (+7 %) |
| SPIKE joven | Massive | **VÁLIDO, menor:** −4,7 % (t −3,4), no −7,7 % |
| universo_opciones | Massive | **VÁLIDO:** en valores con opciones casi desaparece (SOBREEXT joven −4,0 %, t −1,2; 2º fallo −6,1 %, t −2,2) |
| mapa_2y, deriva (precio), contagio, noche_vs_dia, lista_eod, sec | Massive / SEC | No usan la foto. No se han recalculado |
| gex_residual, oi_nuevo, oi_largo, estados_gex, muros, H3H4 | GEX/OI, primera pasada | No usan los campos desfasados. No se han recalculado |
| movimiento_implicito, iv_vs_mov, venta_prima, MOV_IV | Mapa de calor | No usan los campos desfasados. No se han recalculado |
| surge (surge_test, put_surge, etf_putsurge, eventos, deriva/opciones, alessio, etiquetas) | Foto | **CONCLUSIÓN RETIRADA** y recalculada: ver 3 |
| CORE, momentum, long_score, option_signal, CORE+GEX | Foto | **RECALCULADO:** sin ventaja; ver 3 |
| eventos_scanner (REBOTE_CALLS) | Foto | **RECALCULADO:** pista, no confirmada; ver 3 |
| combinatoria (CALL_FADE) | Foto | **NO SE REPITE** en abr–jul (+0,2 %); t −1,3 |
| resultados_opciones | Foto | **RECALCULADO** (1.432 resultados): dirección nada (corr −0,01 a −0,05). La «deriva contraria» desaparece: cerrada |
| top10, alpha, walkforward | Foto | **RECALCULADO** con un modelo equivalente, no el TOP10 exacto: sin ventaja |
| combinaciones, barrido, scanner_filtros, opciones_politicas, gex_activity, putfade, calib_touch | Foto | **NO CITAR.** No recalculados uno a uno; sus piezas sueltas sí, y no dan ventaja |
| modulos_bot | Puntuaciones del bot | **NO CONCLUYENTE:** heredan el desfase en las que usan momentum u opciones |
| surge_intradia | Pasadas en vivo | Hora válida; hasta el 15/10 las primeras pasadas llevaban la etiqueta de la víspera |

## 3. Resultados corregidos
- **CALL − PUT SURGE a 5 sesiones, acciones:** +0,43 % (t 2,4) de media, pero se apaga: +0,75 / +0,25 / +0,10 % por ventana en la prueba de robustez; en unidades de volatilidad t 1,6; mediana t 1,4. Pista débil, por debajo del coste.
- **PUT SURGE:** −0,20 % a 5 ses. (t −1,9), tres ventanas negativas.
- **Put surge en SPY/QQQ/IWM/DIA con CORE ↑ y 5 días de subida** (tesis de Raul): 10 casos en 9 días. −0,97 % a 3 ses. y −1,25 % a 5; baja el 70 %, frente a −0,35 % / −0,55 % y 60 % sin surge. A favor, muestra insuficiente: antes se dio por cerrada y no debía.
- **REBOTE_CALLS:** frente a valores igual de hundidos sin etiqueta el mismo día, +1,5 % a 20 ses. (n 559, t 2,3; +1,6/+1,2/+2,3). Con el corte en el 5 % o el 20 % se debilita (t 0,5 y 0,2). Sigue en papel.
- **CORE y CORE+GEX «mientras siga siendo favorable»:** en cartera diaria ≈ 0 (CORE ↑ +0,4 pb/día, t 0,1; CORE ↓ +4,2, t 0,7; CORE ↑ y GEX>0 +2,2, t 0,3). El dato por operación «comprar CORE ↓ +1,8 %, t 5,2» era un sesgo: al incluir las operaciones aún abiertas baja a +1,0 % (t 1,7).
- **Modelo walk-forward con precio + Scanner corregido:** IC −0,016 a 5 ses. (t −0,6) y −0,015 a 10 (t −0,4). El Scanner no mejora al precio solo.
- **iv_z (t −4,4 a 1 sesión):** artefacto; el dato se medía tras la apertura en la que se entraba.

## 4. Qué significa «nada»
Efecto mínimo detectable (80 % de potencia) frente al resto de acciones. Por debajo de eso no se puede afirmar que no exista:
| Señal | 5 ses. | 20 ses. |
|---|---:|---:|
| CALL SURGE | 0,44 % | 1,0 % |
| PUT SURGE | 0,71 % | 0,8 % |
| Call Buying | 0,29 % | 0,6 % |
| GEX < 0 | 0,68 % | 2,0 % |
| CORE ↑ / ↓ | ~0,75 % | ~3 % |
| REBOTE_CALLS | 1,2 % | 3,2 % |
Call Buying y surge sueltos: descartado un efecto grande. CORE, GEX y REBOTE a 20 sesiones: abiertos, faltan meses.

## 5. Módulos en papel
- Leen la foto desfasada: TOP10/MAG_SIDE_V1, REBOTE_CALLS_V1, CALL_FADE_V1. Lo prospectivo sigue siendo honesto (se decide con lo que había), pero no mide la señal que decimos medir.
- No la leen: SPIKE_FADE, SOBREEXT(_JOVEN), FALLO_REPETIDO_JOVEN, APALANCADO, MOMENTUM_REGIMEN, H3H4, OI_NUEVO, MOV_IV, MOVE_TREND, GIRO_1H.
- Arreglo propuesto, sin aplicar: una pasada del Scanner después de las 04:30 Madrid o antes de abrir (~14:30), y que el laboratorio lea esa. Toca producción: requiere visto bueno de Raul.

## 6. Límites
Se han mirado decenas de cortes; los t no están corregidos por ello. Ocho meses con pocos regímenes de mercado. Los estudios marcados «no recalculados» se han comprobado solo por el origen y la hora del dato.
