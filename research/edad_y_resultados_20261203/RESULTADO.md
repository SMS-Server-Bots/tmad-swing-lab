# Movimiento: resultados empresariales y «edad» del valor (03/12/2026, noche)

Petición de Raul (03/12): olvidar la monetización con opciones y centrarse en los movimientos.
Datos: Massive 2 años (25/11/2024–20/11/2026), todo EE. UU.; referencia = valores líquidos de igual volatilidad y tamaño;
entrada en la apertura siguiente; t semanal Newey-West; año 1 / año 2.

## 1. Resultados empresariales (detector propio desde precio y volumen)
Día con el mayor volumen propio (frente al del mercado ese día) en ±25 sesiones, ≥ 1,5×, con hueco ≥ 0,5σ o volumen ≥ 2,5×,
sin terceros viernes; «alta confianza» si se repite a 58–68 sesiones. 7.997 resultados en 2.300 valores. Precisión
imperfecta (megacaps conocidas: 14 de 28) → fechas exactas pendientes de EDGAR (8-K, item 2.02).
- El día de resultados mueve **2,9σ de media (mediana 2,0σ) frente a 0,76σ un día normal**: es el gran movimiento
  previsible en el calendario (la fecha se publica semanas antes), pero la dirección no.
- Antes de resultados: +0,36 % de −10 a −1 sesiones (t 1,9) y +0,59 % incluyendo la reacción (t 3,5, los dos años), con
  mediana −0,2 %: la «prima de resultados» conocida, pequeña y asimétrica. No sirve para movimientos.
- Después, según la reacción (hueco que aguanta / se desinfla / sigue / recupera; clasificación sin mirar el futuro): sin
  deriva en ninguno de los cuatro tipos tras resultados. Tras huecos al alza que se desinflan SIN resultados: −1,4 % (t −3,5).

## 2. Lo importante: la familia «subida que no se sostiene» es un fenómeno de valores JÓVENES
JOVEN = salió a bolsa desde 2025 (aparece ≥ 25 sesiones después del inicio de los datos) o no era líquido hace 135 sesiones
(≥ 5 $ y ≥ 10 M$/día). VETERANO = ya cotizaba y era líquido hace 135 sesiones. (Lectura bajista: negativo = cae frente a pares.)

| Evento | Jóvenes (20 ses.) | 60 ses. | Veteranos (20 ses.) |
|---|---:|---:|---:|
| SOBREEXTENSION (≥ +7 %, volumen ≥ 3×, cierre bajo el VWAP) | **−14,0 %** (t 7,5; n 578; año 1 −7,5 / año 2 −21,0; mediana −10 %) | −19,0 % | −2,0 % (t 1,1) |
| SPIKE_FADE | −7,7 % (t 5,4; n 357) | −10,0 % | −0,2 % |
| DEBILIDAD | −5,4 % (t 3,4; n 986) | −8,1 % | +1,1 % |
| Subida ≥ 7 % con volumen que AGUANTA | −3,0 % (t 2,5) | −5,5 % | ≈ 0 |
| Joven sin evento (base) | −0,4 % (no significativo) | | |

SOBREEXTENSION en jóvenes, robustez: una señal por valor −13,1 %; precio ≥ 10 $ −13,7 %; entrando 1 o 3 días tarde −14,0 % /
−12,8 %; sin el 2 % de extremos −14,7 %; negativa en los 7 trimestres (−7 % a −25 %); 458 valores distintos, los 10 que más
suman aportan el 23 %. En absoluto (laboratorio, cierre a cierre): −16 % de media y −14 % de mediana a 20 sesiones, cae el
69 %; ~21 eventos al mes.
- La primera lectura («sin resultados cae mucho más») era en realidad esto: los valores sin un pico de volumen un trimestre
  antes son sobre todo recién llegados. Entre valores que ya eran líquidos, con o sin resultados caen igual (−2,5 %).
- Fin del lock-up (≈ 124 sesiones desde la salida a bolsa, 1.693 salidas probables): nada claro (n ~100).
- Lectura: valores especulativos sin historia (oleada de salidas a bolsa 2025–26, valores pequeños que se disparan): tras
  una euforia con volumen que no se sostiene, se desinflan. Mecanismo probable: ampliaciones de capital y ventas de
  insiders (por comprobar con EDGAR).
- Ojo: muchos no tienen opciones o tienen préstamo caro. Es una lectura de MOVIMIENTO; la monetización, después.

En papel desde el 04/12 como **SOBREEXT_JOVEN_V1** (swing_lab/spike_fade.py; ledger/sobreext_joven.csv). En la ventana del
laboratorio (330 sesiones): 334 eventos, −14,1 % a 20 sesiones (mediana −10,8 %), frente a −3,9 % del resto de SOBREEXTENSION.

Scripts: detector3.py (fechas), estudio_causal.py (sin mirar el futuro), robustez.py, jovenes.py, jovenes_robustez.py;
estudio.py es la primera versión, con sesgo de supervivencia (se conserva solo como registro).
