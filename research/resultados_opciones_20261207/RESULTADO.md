# Posicionamiento en opciones antes de los resultados (07/12/2026)

1.486 resultados oficiales (8-K 2.02 de la SEC) de 847 valores del universo TMAD, jul–nov 2026 (dos temporadas). Reacción
media 2,4σ. Datos previos al anuncio: escáner EOD del día anterior y OI de la primera pasada GEX del día anterior frente a
5 sesiones antes. Correlación de rango por temporada (T1 jul–sep, T2 oct–dic).

- **Dirección de la reacción: nada.** Ningún dato del escáner ni del OI tiene el mismo signo y |corr| > 0,08 en las dos.
- Trampa detectada y corregida: con el OI de la mañana del anuncio salía −0,30 / −0,33 (OTM calls − OTM puts). Era falso:
  en anuncios antes de la apertura esa foto ya lleva el precio de después (−0,51); en los de después del cierre, −0,05.
- Tamaño de la reacción: solo el volumen relativo del día previo, débil (+0,11 / +0,07).
- Deriva de 20 sesiones TRAS los resultados, débil y contraria, mismo signo en las dos temporadas: flujo de calls OTM frente
  a puts el día previo −0,08 / −0,12; cambio de OI de calls menos puts −0,11 / −0,12 (n 195). Mucho posicionamiento en calls
  antes de resultados → peor después. Va en la línea de H3 y CALL_FADE; candidata débil, no regla.
Script: posicionamiento.py (eventos.csv con todos los casos).

## Calendario de resultados ene–mar 2027 (calendario.py → ops/calendario_resultados_2027_T1.csv)
Fecha prevista = fecha oficial del mismo trimestre de 2026 (8-K 2.02) + 364 días. Validado prediciendo oct–nov 2026 desde
oct–nov 2025 (774 valores): exacta 52 %, ±3 días 74 %, ±7 días 92 %; misma hora (antes de la apertura / después del cierre)
91 %. 784 valores del universo; el grueso del 25/01 al 28/02. Las empresas confirman fecha 2–4 semanas antes: es provisional.
Siguiente: en la temporada, medir el movimiento implícito (IV por contrato del mapa de calor de TMAD) frente al real.
