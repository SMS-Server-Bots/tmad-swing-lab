# Inventario de hipótesis investigadas (actualizado 03/12/2026)

Método común desde el 03/12: eventos con mecanismo, entrada en la apertura siguiente, referencia de igual volatilidad y
tamaño, dos ventanas (descubrir/confirmar) o dos años, placebo cuando aplica. Detalle en cada carpeta de research/.

| Familia | Fuente de datos | Resultado | Estado |
|---|---|---|---|
| Subida con volumen que no se sostiene (SPIKE_FADE, SOBREEXTENSION, DEBILIDAD) | Massive 2 años | **Robusto, bajista** (−3 % a −9 % a 20 ses.) | En papel |
| Mapa exhaustivo precio × volumen × VWAP × hueco × tendencia | Massive 2 años | 12 celdas confirman, todas bajistas | Hecho (mapa_2y) |
| Valor hundido + CALL SURGE | Scanner 4 meses | Alcista (+2,4 %), se repite en dos ventanas | En papel (REBOTE_CALLS) |
| CALL FADE | Scanner 4 meses | Bajista (−1,3 %), dos ventanas | En papel |
| Confirmación apalancada (producto apalancado ≥ 3×) | Massive 2 años | Alcista débil (+2,1 %, n 52) | En papel (APALANCADO) |
| OI nuevo concentrado / OI que aguanta con el precio en contra | GEX/OI 4 meses | Pista (24 % vs 8 %) | En papel (OI_NUEVO) |
| Acumulación extrema de GEX en un strike | GEX intradía 4 meses | Contraria (t ~2) | Hipótesis H3/H4 congeladas; falta automatizar |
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
