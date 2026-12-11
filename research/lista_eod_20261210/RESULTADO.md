# La lista EOD de «lo mejor posicionado para moverse en ≤ 7 días» con 18 meses de datos — 10/12/2026 (madrugada)

Pregunta de Raul (09/12, 23:52): «¿no podemos saber qué es lo mejor posicionado para un movimiento a máx. 7 días vista
(o más si la situación sigue favorable) y tener esa lista EOD?». Esa lista es MOVE_TREND_V1 (en papel desde el 11/11).
Réplica con Massive (barras diarias), universo con opciones y líquido, señales del 20/06/2025 al 04/12/2026
(368 días, 39.985 señales, 19.696 entradas). Scripts: `move_trend_2y.py` (señales y marcas), `analiza.py`, `analiza2.py`.

## 1. MOVE_TREND tal cual pierde
| Versión | Media | Mediana | Gana | t |
|---|---:|---:|---:|---:|
| Ruptura + stop dinámico 2×ATR (pesimista) | −0,83 % | −5,6 % | 30 % | −2,0 |
| Ídem, orden de toques neutro | −0,02 % | −5,4 % | 33 % | −0,5 |
| Mismos valores y lado, aguantar 5 sesiones | −0,29 % | −0,8 % | 48 % | −0,4 |
| Aguantar 7 sesiones | −0,21 % | −1,0 % | 47 % | −0,2 |
| Aguantar 7 con stop de catástrofe 3×ATR | −0,27 % | −1,1 % | 47 % | −0,3 |
| Aguantar 10 sesiones | +0,07 % | −1,0 % | 48 % | +0,1 |
Exceso sobre beta × SPY en el mismo lado: ≈ 0 en todos los plazos. Por trimestre va de +3,4 % (2025 T3, mercado
alcista) a −3,4 % (2026 T3). El stop de 2×ATR en valores de tanto recorrido salta casi siempre (gana el 30 %).
Coincide con lo que ya decía la regla al congelarla (−1,24 % con la secuencia intradía de ago–oct). Los +2,75 % de
noviembre en papel son la caída del mercado (todo cortos).

## 2. Marcas (exceso a 7 sesiones sobre beta × SPY)
Ninguna llega a t 2 salvo una:
- **LARGOS fuera de mercado alcista tranquilo: −2,6 % (t −2,3)**; dentro +0,7 % (t 0,6). Coincide con
  MOMENTUM_REGIMEN: los largos solo tienen sentido con el SPY sobre su media de 50 y volatilidad baja.
- Largos joven + dilución −1,7 % (t −1,6); con resultados en la ventana −1,6 %.
- Cortos: joven + dilución mediana +3,7 % (gana el 60 %) pero media +1,6 % con t 1,1; momentum alto +1,6 % (t 0,7).
  Dirección coherente con lo encontrado a 20 sesiones, sin significación a 7.

## Lectura
A 7 sesiones, en el universo con opciones, elegir «lo que más se va a mover» y ponerse del lado del mercado no tiene
ventaja en 18 meses, ni con las marcas. Lo que sí tiene evidencia (dilución en jóvenes, momentum en mercado tranquilo,
REBOTE_CALLS) actúa a 20–60 sesiones, no a 7. La lista EOD útil es la de esas situaciones, con su plazo.

## 3. «Válido hasta que cambie la situación» (Raul, 10/12 00:02) — `hasta_que_cambie.py`
Libro de posiciones (un valor no se reabre mientras está dentro), entrada en la apertura siguiente, salida en la
apertura siguiente al cierre en que cambia la situación, tope 60 sesiones, coste 0,2 %. Reglas fijadas antes de mirar.
| Regla | Salida | n | Media | Mediana | Sesiones | Exceso sobre beta × SPY |
|---|---|---:|---:|---:|---:|---:|
| MOVE_TREND | SPY cruza su media 20 | 5.426 | −0,4 % | −2,2 % | 5 | +0,1 % (t 0,4) |
| MOVE_TREND | el valor cruza su media 10 | 7.808 | −0,1 % | −1,9 % | 2 | +0,1 % |
| MOVE_TREND | lo primero de los dos | 9.610 | −0,4 % | −1,6 % | 1 | −0,1 % |
| MOMENTUM_REGIMEN | se apaga el régimen o cierra bajo su media 20 | 1.281 | +2,5 % | −1,2 % | 7 | +2,3 % (t 1,1) |
| MOMENTUM_REGIMEN | **solo cuando se apaga el régimen** | 1.179 | **+6,2 %** | +0,4 % | 10 | +5,3 % (t 1,8) |
| MOMENTUM_REGIMEN | plazo fijo 20 sesiones (referencia) | 1.211 | +4,2 % | +2,0 % | 20 | +2,7 % (t 1,7) |
| Corto joven + dilución tras fallo | cierra sobre su media 20 o el máximo de la señal | 83 | −1,1 % | +0,8 % | 1 | −0,7 % |
| Corto joven + dilución tras fallo | plazo fijo 20 sesiones (referencia) | 74 | +4,0 % | +8,3 % | 20 | +6,8 % (t 1,7) |

Robustez de MOMENTUM_REGIMEN con salida por régimen: primera mitad (jun 2025–ene 2026) +14,6 % por operación,
segunda mitad (2026) −2,1 %; con plazo fijo 20, +8,2 % y −0,6 %. Sin el 5 % mejor de las operaciones: +1,7 %.
Lo aportan unos pocos valores del auge de 2025 (QURE, IREN, BE, GRAL, AEHR, SNDK…).

Lectura: cuando la «situación» es el precio del propio valor, la salida salta enseguida (1–5 sesiones) y en el peor
momento; cuando es el régimen del mercado, la idea mejora el plazo fijo (+6,2 % frente a +4,2 %), pero todo sale del
segundo semestre de 2025: en 2026 el momentum en mercado tranquilo no ha funcionado ni con salida por régimen ni con
plazo fijo. La forma de la idea es la buena (salir cuando cambia el régimen, no el precio), pero ninguna de las
situaciones que tenemos aguanta en 2025 y en 2026 a la vez.

## 4. Primera hora en los que más se mueven (`primera_hora.py`, 81 sesiones intradía 22/07–03/12/2026)
Decil alto de ATR; dirección = foto del Scanner de las ~10:37 ET frente a la apertura (fotos fuera del rango del día
descartadas); entrada a ese precio. SEGUIR la primera hora pierde: exceso −0,4 % a 1 día (t −4,3), −0,9 % a 3, −1,2 %
a 5. Cuando la primera hora va A FAVOR de la tendencia del SPY, GIRARLA gana +1,6 % a 3 sesiones y +2,1 % a 5
(con costes, t 2,2–2,4; jul–sep +1,4 %, oct–dic +2,9 %; 5 de 6 meses +). Encontrado mirando: hipótesis, no regla.

## 5. Confirmación con 18 meses de barras diarias (`giro_18m.py`; 428 días, 45.672 casos)
Equivalente EOD (girar el movimiento del día desde el cierre, 3/5 sesiones): en total ≈ 0 (a favor de la tendencia
−0,25 % a 5). Por trimestre cambia de signo: 2025 T2–T4 pierde (−1,1 % a −2,3 %: los movimientos continuaban),
2026 T1 y T3 gana (+1,2 % y +2,1 %). El giro de la primera hora es propio del segundo semestre de 2026.

## 6. ¿Se puede saber cuándo toca seguir y cuándo girar? (`adaptativo.py`, `por_regimen.py`)
- Por el resultado reciente de girar (ventanas de 20/40/60 días, solo operaciones cerradas): no; −0,3 % a +0,25 %.
- Por el régimen fijado de antemano (seguir en mercado alcista tranquilo, girar fuera), días a favor de la tendencia:
  tranquilo → seguir +1,1 % a 5 (t 1,6), girar −1,5 % (t −2,2); no tranquilo → girar +0,5 %, seguir −0,9 % (t −1,8).
  Regla combinada +0,75 % por operación a 5 sesiones (t 1,8), pero 1ª mitad +1,5 % y 2ª (2026) 0,0 %.

## Lectura de la noche
Los valores que más se mueven alternan entre etapas en que el movimiento continúa (2025) y etapas en que se da la vuelta
(2026), y no hemos encontrado una forma de saber de antemano en cuál estamos: ni por el resultado reciente ni por el
régimen del mercado aguanta los dos años. La forma de la idea de Raul (situación de mercado y salida cuando cambia) es
la buena; lo que falta es un indicador de situación que funcione en los dos años. Candidato vivo para seguir en papel
desde hoy: girar la primera hora a favor de la tendencia (funciona en los 4 meses más recientes).

## 7. «Esperar a que arranque y entrar a favor con objetivo en el límite» (Raul, 11/12 11:11)
`arranque_objetivo.py` (18 meses, barras diarias), `arranque_horario.py` (96 sesiones con fotos horarias del Scanner),
`arranque_perfil.py`. Decil alto de ATR; arranque = el precio recorre el 40 % del límite desde el cierre de la señal en
las 5 sesiones siguientes; entrada a favor; objetivo = el límite; stop = vuelta al punto de partida; tope 10 sesiones;
coste 0,2 %. Con esas distancias, un movimiento al azar llega al objetivo el 40 % de las veces y deja 0.
| Versión | Operaciones | Llega al objetivo | Media por operación |
|---|---:|---:|---:|
| Límite 1σ de 5 días, 18 meses (diario) | 37.040 | 41 % | 0,0 % a +0,1 % |
| Límite 5 %, 18 meses (diario; depende del orden dentro del día) | 27.608 | 39–45 % | −0,4 % a +0,2 % |
| Límite 1σ, 96 sesiones con recorrido horario | 6.795 | 41 % | +0,4 % (t 0,9) |
| Límite 5 %, recorrido horario | 8.677 | 36 % | −0,1 % |
| Valores que no se mueven (referencia, diario) | 34.333 | 38 % | −0,2 % |
Con el perfil de opciones a favor del arranque (calls activas si sube, puts si baja) o el GEX positivo: igual (n.s.).
(Primera pasada con barras diarias daba −1,3 % a −2 %: el día de entrada contaba mínimos/máximos que pudieron ser
anteriores a la entrada; corregido.)
Lectura: que el movimiento arranque en una dirección no dice dónde termina; llega al límite como lo haría una moneda.

## 8. «Subirse a la ola» (Raul, 11/12 12:24) — `ola.py`
Mismos arranques de §7, separados según vayan en la dirección del mercado (SPY sobre/bajo su media 20; también con los
últimos 5 días; largos con mercado alcista tranquilo; cortos con mercado bajista).
| Versión (límite 1σ de 5 días) | n | Media | 
|---|---:|---:|
| 18 meses, a favor de la ola | 17.593 | −0,1 % a −0,2 % (t −1,9 a −2,3) |
| 18 meses, en contra de la ola | 19.447 | +0,2 % a +0,3 % |
| 18 meses, largos con ola alcista y mercado tranquilo | 7.406 | +0,5 % a +0,7 % (t ≈ 0) |
| 18 meses, cortos con ola bajista | 6.260 | −0,6 % a −0,7 % |
| 96 sesiones horario, a favor de la ola | 3.051 | −0,1 % |
| 96 sesiones horario, largos con ola alcista y tranquilo | 455 | −1,9 % (t −2,1) |
Con límite 5 %: igual (a favor −0,5 % a +0,1 %; en contra −0,2 % a +0,3 %). Subirse a la ola del mercado en los que más
se mueven no mejora nada a días vista; si acaso empeora (el movimiento con el mercado se pasa y se da la vuelta, como en
GIRO_1H). La ola sí funcionó a escala lenta (semanas, régimen tranquilo, MOMENTUM_REGIMEN) en 2025, no en 2026.
