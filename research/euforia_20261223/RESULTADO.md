# Agregados del mercado y cobertura de gamma — 23/12/2026 (noche)

## 1. EUFORIA_CALLS: % de acciones líquidas con CALL SURGE → SPY
Dato definitivo, 148 sesiones (17/04–21/12). Entrada en la apertura siguiente.
- Con la lectura en el 20 % más alto de las 60 anteriores: SPY a 10 sesiones −1,6 %, baja el 84 % (25 días). Con la lectura en el 20 % más bajo: +1,4 % en días sueltos, ≈ 0 en episodios separados.
- **Episodios separados ≥ 10 sesiones: 8; media −2,0 %, bajan 7 de 8**, frente a −0,6 % y 60 % en un día cualquiera (azar p 0,002). Con umbral 70 %: 8 de 8.
- A favor: mismo signo en las tres ventanas; p 0,02 corregida por las 48 pruebas (desplazamiento circular); se mantiene descontando el SPY pasado (t −3,7) y sustitutos de precio (t −2,6).
- **En contra: con umbral 90 % desaparece** (5 episodios, −0,3 %, p 0,68); un solo tramo de 8 meses; hallada mirando; hay 24 sesiones sin dato; parte de octubre lleva etiqueta aproximada.
- Congelada: EUFORIA_CALLS_V1 en `swing_lab/definitivo.py`, umbral 80 %, lecturas desde el 24/12. Éxito: ≥ 10 episodios separados, baja ≥ 65 % y media por debajo de la de cualquier día (~6–9 meses).
- Lecturas del 16, 17 y 18/12: 12,6 %, 24,9 % y 27,7 % (percentil 82, 100 y 100). Son anteriores a congelar la regla: no cuentan. De momento van en contra (SPY 704,91 en la apertura del 17/12 → 728,70 el 22/12).

## 2. Cambio del momentum medio → SPY: descartado
t −3,5 dentro de la muestra, pero su equivalente con precios (RSI medio, correlación 0,88) da +0,14 % (t 0,6) entre dic. 2024 y abr. 2026. Era la reversión del precio en este tramo.

## 3. Cobertura de gamma al cierre: descartada
Velas de 1 minuto, 43 sesiones, ~950 valores. Regla previa: con GEX < 0 el movimiento del día continúa de 15:30 a 16:00. Acciones que se mueven ≥ 1σ: +2,8 pb por sesión con GEX < 0 y +4,5 con GEX > 0; diferencia ≈ 0. ETF con ≥ 2σ: +19 pb de diferencia (t 2,5, 18 sesiones), aislado. Primera media hora → resto del día: nada.

## 4. Agregados por sector (18 ETF, 713 valores): nada
Ninguna variable llega a t 2 a 5, 10 o 20 sesiones.
