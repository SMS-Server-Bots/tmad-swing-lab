# Búsqueda de ventaja con el dato corregido — 22/12/2026 (noche)

## 1. Combinaciones con mecanismo (20, fijadas antes de mirar; 147 sesiones)
Acumulación, distribución, surge contra el precio, surge con giro de CORE o de GEX, todo alineado, mejora fuerte de momentum o long score. Exceso frente a mismo día, movimiento y volatilidad.
- De 60 pruebas, ninguna cumple el listón (tres ventanas y |t| ≥ 2,5) salvo una: **CALL SURGE el día que CORE pasa a ↑: −1,25 % a 20 ses.** (n 324, t −2,9; −1,5/−0,7/−2,4). Con 60 pruebas cabe esperar una así por azar. Lectura: cuando todo se enciende a la vez, llega tarde.
- CALL SURGE en hundidos: +1,8 % a 20 ses. (t 2,4; +1,5/+2,5/+1,0). Sigue siendo la mejor pista alcista.
- «Todo alineado» ↑ o ↓: nada.

## 2. ¿El surge anticipa CUÁNTO se mueve?
Casi nada: tras CALL SURGE el movimiento a 3 ses. es un 3 % mayor de lo normal (t 2,8). PUT SURGE: 0.

## 3. Volatilidad relativa: comprar opciones donde la volatilidad reciente supera a la IV y vender donde es menor
Straddle semanal al dinero, 23 sesiones de entrada, 5 vencimientos con muestra. Precios teóricos (IV de la foto), no ejecuciones.
- Primera pasada: +21 % a +27 % entre deciles. **Era en parte error de medida:** la misma IV elegía y ponía precio. Con señal en D y precio en D+1 baja a +10,6 % en deciles.
- **Acciones líquidas, lista real de 10 + 10: +0,9 %** (permutación p 0,46); con costes, negativo. **Descartado.**
- Un modelo de volatilidad entrenado con dos años de precios no bate a la IV (corr. diaria 0,80 frente a 0,82).
- **ETF, 5 + 5: +59 %** (permutación p < 0,002), 4 de 5 vencimientos a favor (+195/+43/−47/+64/+44 %), t por vencimiento 1,5; sin productos VIX ni EWZ +40 %, t 1,4; una operación por valor y vencimiento +29 %, t 1,1. Hallado mirando: hipótesis, no resultado.

## 4. Comprobación de fechas del mapa de calor
La foto «diaria» de la sesión D trae como `spot` el cierre de D−1, pero volumen, OI, GEX e IV son de D (OI idéntico al de la foto de las 15:45, corr. de volumen 0,996). Los estudios de IV no están desfasados. No usar ese `spot` ni la marca `otm`.

## 5. CALL − PUT SURGE como operación real
Media por día, sin igualar por movimiento: **+0,04 % a 5 ses.** (137 días, t 0,1). El +0,43 % salía del ajuste y de dar más peso a días con muchas señales. Queda como nada operable.

## 6. Hipótesis congeladas desde el 22/12/2026
- `swing_lab/definitivo.py`: REBOTE_CALLS_DEF_V2, SURGE_DEF_LS_V1, PUT_SURGE_INDICES_V1. Empiezan cuando se despliegue la 6.2.80.
- **VOL_ETF_V1:** ETF con OI ≥ 200 en el straddle; log(RV20/IV30) de la foto D; 5 más altos comprados y 5 más bajos vendidos, straddle al dinero de 4–11 días al cierre de D+1, a vencimiento. Éxito: ≥ 12 vencimientos semanales nuevos, media > 10 % (margen para costes) y t ≥ 2. Se recalcula con los ZIP semanales (volrel3.py + volrel_etf.py). La pata vendida tiene riesgo ilimitado: solo papel.
- **COT × surge en ETF:** datos pendientes (`ops/CAPTURAR_COT_CFTC.ps1`). Hipótesis: especuladores en extremo (percentil ≤ 10 o ≥ 90 de 3 años) y surge en sentido contrario → el precio va contra los especuladores a 20 sesiones.
