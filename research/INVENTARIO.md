# Inventario de hipótesis investigadas (actualizado 22/12/2026)

Método común desde el 03/12: eventos con mecanismo, entrada en la apertura siguiente, referencia de igual volatilidad y
tamaño, dos ventanas (descubrir/confirmar) o dos años, placebo cuando aplica. Detalle en cada carpeta de research/.

> **AUDITORÍA 22/12/2026 (manda sobre la tabla de abajo): `research/auditoria_20261222`.** La foto de cierre llevaba los valores del día anterior en momentum, long_score, option_signal y surge. Se mantienen las bajistas de valores jóvenes (reproducidas de forma independiente). Se retiran o recalculan todas las filas del Scanner; «cerrado» en ellas significa «sin efecto grande», no «sin efecto». La «deriva contraria» tras resultados queda cerrada y CALL_FADE no se repite.

> **Revisión 22/12/2026:** los estudios con la z o la etiqueta de surge/fade de la foto de cierre medían a menudo la etiqueta de otra sesión. Con la definitiva hay un efecto pequeño (CALL − PUT en acciones +0,43 % a 5 sesiones, t 2,4, tres ventanas). Ver `research/surge_definitivo_20261222`. Las filas «CALL/PUT SURGE y FADE», «Etiquetas exactas», «519 parejas», «CALL FADE» y «Valor hundido + CALL SURGE» quedan REABIERTAS.

| Familia | Fuente de datos | Resultado | Estado |
|---|---|---|---|
| **% de acciones con CALL SURGE a la vez → SPY** (23/12) | Scanner definitivo, 8 meses | 7 de 8 episodios bajan a 10 ses. (−2,0 %; base −0,6 %); con umbral 90 % desaparece | Hipótesis EUFORIA_CALLS_V1 en papel (research/euforia_20261223) |
| Cobertura de gamma al cierre; agregados por sector; momentum medio → SPY (23/12) | Velas 1 min / Scanner / Massive 2 años | Sin efecto | Descartado |
| **COT (especuladores en extremo), solo y con surge contrario** (23/12) | CFTC, 32 mercados, 2 años | Contra el extremo +0,19 % a 20 ses. (t 0,7); con surge contrario −0,15 % (n 66) | Descartado (research/cot_20261223) |
| **20 combinaciones con mecanismo, dato definitivo** (22/12) | Scanner 8 meses | Nada por encima del azar. CALL SURGE con CORE recién ↑: −1,25 % a 20 ses. (llega tarde) | Cerrado (research/ventaja_20261222) |
| **Volatilidad relativa (RV20/IV), acciones** (22/12) | Mapa de calor 5 vencimientos | Lista real 10 + 10: +0,9 % antes de costes | Descartado |
| **Volatilidad relativa, ETF** (22/12) | Mapa de calor 5 vencimientos | +59 % bruto, 4 de 5 vencimientos, t 1,5; hallado mirando | Hipótesis VOL_ETF_V1 en papel |
| Surge definitivo y tamaño del movimiento (22/12) | Scanner 8 meses | +3 % más de movimiento tras CALL SURGE; irrelevante | Cerrado |
| Subida con volumen que no se sostiene (SPIKE_FADE, SOBREEXTENSION, DEBILIDAD) | Massive 2 años | **Robusto, bajista** (−3 % a −9 % a 20 ses.), pero SOLO en valores jóvenes (ver fila de edad) | En papel |
| **Edad del valor × subida que no se sostiene** | Massive 2 años | **Jóvenes (salida a bolsa reciente o líquidos desde hace < 135 ses.): SOBREEXT −14 % (t 7,5), SPIKE −7,7 %, DEBILIDAD −5,4 %, incluso las subidas que aguantan −3 %; veteranos ≈ 0** | En papel (SOBREEXT_JOVEN) |
| Resultados empresariales (detector propio de precio y volumen) | Massive 2 años | Mueven 2,9σ (3,9× un día normal); prima previa +0,6 % (mediana < 0); sin deriva después | Hecho; fechas exactas con EDGAR |
| Fin del lock-up de salidas a bolsa | Massive 2 años | Nada claro (n ~100) | Cerrado |
| Secuencias de varios días (fatiga, acumulación, pocket pivot, rachas) | Massive 2 años | **Segundo fallo en 10 sesiones en jóvenes: −18 % (t 7,8), −23 % a 60**; el resto nada o el mismo fenómeno; ninguna alcista | En papel (FALLO_REPETIDO_JOVEN) |
| **Dilución previa (SEC) × señal de joven** | EDGAR + Massive 2 años | **Con emisión/registro/PIPE en 90 días: SOBREEXT joven −26 % (t 4,1), segundo fallo −33 % (t 11); sin ella −7 % / −9 %**. Es el mecanismo | Marcado en papel (sec_dilution.py) |
| Compras de directivos (formulario 4) | SEC 2024 T4–2026 T3 (17.124 compras) | Nada: todo |t| < 2 salvo CEO/CFO en pequeños (+2,0 % a 20 ses., t 2,0) entre ~25 cortes | Cerrado |
| Tipos de noticia oficial (items de 8-K) | SEC + Massive 2 años | Todo bajista y de financiación: **PIPE (3.02) −6,5 % a 20 ses. (t 7,6), jóvenes −11 %**; acuerdos (1.01) jóvenes −5 %; exclusión de bolsa, auditor, derechos −13 a −15 % a 60; resultados ≈ 0; nada alcista | Hecho |
| **Universo con opciones (desde 07/12 el foco)** | Massive 2 años, 1.283 valores | Familias bajistas casi desaparecen (SOBREEXT −1,8 %); mapa: 0 celdas confirmadas a 5 y 20 sesiones | Hecho |
| Posicionamiento en opciones antes de resultados | SEC + TMAD, 1.486 resultados | Dirección: nada (una correlación de −0,3 era una trampa del precio); deriva 20 ses. tras resultados débilmente contraria al flujo de calls (−0,1) | Candidata débil |
| Etiquetas exactas del escáner con entrada intradía (caso VXX de Alessio) | 93 sesiones intradía | La de VXX (Call Buying + High Call GEX) sale ~22 veces al día: −0,3 % al día siguiente, −1,1 % a 5 ses., sube el 37 %; ninguna etiqueta tiene ventaja | Cerrado |
| Estados de GEX/OI de varios días (calentamiento, cambios de gamma) | GEX/OI por strike 92 días | Ninguno confirma; régimen no validable con 4 meses | Cerrado (por ahora) |
| **Momentum en mercado alcista tranquilo** (universo con opciones) | Massive 2 años | Fuerte 20 d + volumen 2–3× con SPY↑ y vol baja: +2,4 % a 20 ses., **+3,0 % a 60 (t 4,3, los dos años)**; fuera del régimen no funciona | En papel (MOMENTUM_REGIMEN, hoy apagado) |
| Régimen del SECTOR (módulo de contagio) | Massive 2 años, universo con opciones | Momentum con SPY y sector alcistas tranquilos +6,1 % a 60 ses. (mediana +0,6 %), pero el 99 % lo aportan 10 valores de semis/IA; contagio de rezagados: no | Marcado en papel (sector en MOMENTUM_REGIMEN) |
| Movimiento implícito frente a real (IV del mapa de calor) | 16 sesiones, 931 valores; 76 resultados | Resultados: real = 0,68 × implícito (opciones caras); fuera de resultados la realizada reciente / IV anticipa si se moverá más de lo implícito (IC +0,23, t 7,3): ahí las opciones salen a precio justo, en el resto caras; el GEX no ayuda | En papel (MOV_IV_V1); resultados: repetir en enero |
| **Lista EOD a ≤ 7 días (MOVE_TREND: decil de ATR a favor del SPY)** | Massive 18 meses, universo con opciones (39.985 señales) | Con ruptura + stop 2×ATR −0,8 % (t −2,0); aguantando 5/7/10 sesiones ≈ 0; exceso sobre beta × SPY ≈ 0; de +3,4 % a −3,4 % según el trimestre. Única marca significativa: largos fuera de mercado alcista tranquilo −2,6 % (t −2,3). Lo que funciona actúa a 20–60 sesiones | Sin ventaja a 7 días (research/lista_eod_20261210) |
| **Vender opciones caras (straddle / iron fly semanal)** | Mapa de calor 18 ses. (5.031 ventas) + 50 resultados | Pierde: iron fly −25 % del capital en riesgo por operación con 5 % de costes; todo lo pierde la caída del 20/11 (−51 %), las sesiones tranquilas +3,5 %. El quintil «caro» y el filtro de desplome no lo arreglan. Resultados: gana el 62 %, mediana +16 %, media ≈ 0 (n 50). Todo el periodo en régimen apagado | Resultados: temporada de enero; venta en régimen tranquilo: sin datos aún (research/venta_prima_20261209) |
| Mapa exhaustivo precio × volumen × VWAP × hueco × tendencia | Massive 2 años | 12 celdas confirman, todas bajistas | Hecho (mapa_2y) |
| Valor hundido + CALL SURGE | Scanner 4 meses | Alcista (+2,4 %), se repite en dos ventanas | En papel (REBOTE_CALLS) |
| CALL FADE | Scanner 4 meses | Bajista (−1,3 %), dos ventanas | En papel |
| Confirmación apalancada (producto apalancado ≥ 3×) | Massive 2 años | Alcista débil (+2,1 %, n 52) | En papel (APALANCADO) |
| OI nuevo concentrado / OI que aguanta con el precio en contra | GEX/OI 4 meses | Pista (24 % vs 8 %) | En papel (OI_NUEVO) |
| Acumulación extrema de GEX en un strike | GEX intradía 4 meses | Contraria (t ~2 con todas las pasadas; ~1,3–1,6 solo en la 1ª) | En papel como H3H4_V1 desde el 04/12 (swing_lab/gex_strike_track.py) |
| CALL/PUT SURGE y FADE, sueltos, seguidos, en distintos momentos | Scanner | Nada (salvo los anteriores) | Cerrado |
| Tendencia CORE, momentum, long score, option_signal, Very High GEX | Scanner | Nada / depende del régimen | Cerrado |
| Muros del GEX, asimetría de muros, pinning semanal, huecos con GEX | Scanner / GEX | Nada | Cerrado |
| Persistencia del GEX por strike | GEX intradía | Mecánico (efecto precio) | Cerrado |
| OI por plazos (57+ días), huella previa de OI en grandes movimientos | GEX/OI | Nada (99 % sin huella) | Cerrado |
| IV frente a movimiento previsto | Mapa de calor 12 ses. | La IV ya lo descuenta; filtro de opciones caras | Repetir con más semanas |
| 519 parejas de condiciones del Scanner | Scanner 4 meses | Azar salvo REBOTE y CALL FADE | Cerrado |
| Módulos del bot (puntuaciones) solos, conectados y por régimen | feature_observations 4 meses | Ninguno estable; el modelo se invierte | Cerrado hasta tener 6–8 meses |
| Lógica de módulos: sobreextensión CORE, apalancados, asimetría, signos/perfil GEX, flujo | Massive / bot | Sobreextensión y apalancados sí; resto depende del régimen | En papel / cerrado |
| Contagio ETF → acciones, inercia sectorial | Massive 2 años | No existe; el rezagado sigue rezagado | Cerrado |
| Reversión a corto, capitulación, martillos, retrocesos en tendencia | Massive 2 años | Sin contrapartida alcista | Cerrado |
| TOP10 (GBM, V2 por exceso), régimen de mercado, liquidez, ETF put surge | Varios | Nada | Cerrado |
| Publicaciones de Alessio | X + precios | Sin selección mejor que la señal genérica | Cerrado |

## Revisión externa (ChatGPT, 03/12) — incorporada
- Trayectoria, solapamiento, robustez y opciones aproximadas: hecho (research/trayectoria_20261203). Las tres bajistas son
  un mismo fenómeno; con puts compradas no compensa la IV; APALANCADO es la más prometedora para calls.
- GEX residual: hecho (research/gex_residual_20261203): el 76 % del cambio del GEX es mecánico y el OI nuevo tampoco anticipa.
- Matriz de políticas de opciones: hecho (research/opciones_politicas_20261203): puts en las bajistas ≈ 0 con IV realista;
  calls en APALANCADO positivas en toda la matriz.
- Edad y resultados: hecho (research/edad_y_resultados_20261203). La familia bajista es de valores jóvenes.
- Scripts para el VPS: ops/edgar_filings_fetch.py (4.938 valores: dilución, 8-K y fechas de resultados) y
  ops/sec_insider_fetch.py (compras/ventas de directivos, formularios 3/4/5): candidata alcista documentada.
- Por hacer: dilución y catalizadores con EDGAR (S-1/S-3/424B/8-K, desde el VPS), economía real de opciones en papel con la IV por
  contrato del mapa de calor, secuencias de varios días (fatiga), modelo condicionado al evento.
- No viable con nuestros datos: flujo firmado (compras/ventas, aperturas/cierres) y perfil de volumen por nivel de precio
  en 2 años (requieren datos de pago).

## Pendiente (no probado aún)
- Resultados empresariales: detectar fechas con la IV por contrato y medir si el posicionamiento previo anticipa la reacción (temporada de enero).
- Estructura de vencimientos del GEX (alineación/conflicto por plazos, «LONG_INSTITUTIONAL_POSITIONING»): hay que extraer top_expirations.
- Sesgo de IV call/put por contrato (Cremers-Weinbaum) cuando haya ≥ 2 meses de mapa de calor.
- Estacionalidad (semana de vencimiento mensual, fin de mes) y momento de entrada intradía.
- Repetir módulos conectados y por régimen con 6–8 meses (varios giros de mercado).
