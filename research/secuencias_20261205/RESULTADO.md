# Secuencias de varios días («fatiga», propuesta de la revisión de ChatGPT) — 05/12/2026

Massive 2 años, exceso frente a pares de igual volatilidad y tamaño, entrada en la apertura siguiente. Ocho secuencias
definidas antes de mirar (ver secuencias.py), cada una en todos, jóvenes y veteranos.

- **Segundo fallo** (subida ≥ 1σ con volumen ≥ 2× y cierre bajo el VWAP, con otra igual en las 10 sesiones previas):
  −11,7 % a 20 sesiones (t 7,6; los dos años). **En jóvenes −18,3 % (t 7,8; año 1 −13,6 / año 2 −22,4; mediana −12 %) y
  −23 % a 60**; en veteranos nada (+2 %). El primer fallo en jóvenes solo da −2,6 %: lo que cuenta es la repetición.
  Sin ninguna SOBREEXTENSION alrededor sigue dando −7,9 % (t 3,6; n 63): aporta algo propio.
  Robustez: una por valor −18 %; precio ≥ 10 $ −17,5 %; entrando 2 días tarde −17,9 %; sin extremos −18,7 %; los 6
  trimestres (−12 % a −29 %); 162 valores, los 10 que más suman el 30 %. Absoluto: −20 % de media, −16 % de mediana, cae el 68 %.
  → En papel como **FALLO_REPETIDO_JOVEN_V1** (swing_lab/spike_fade.py; ventana del laboratorio: 111 eventos, −14 %, t −6,8).
- **Acumulación** (20 días con volumen alcista ≥ 2× el bajista y precio plano), que debía ser alcista: −2,2 % (t 8,9) y en
  jóvenes −4,2 % (−8,7 % a 60); casi todo por fallos cercanos: sin ellos −0,8 % a −1,2 %. Es el mismo fenómeno; descartada.
- Agotamiento alcista, capitulación agotada, pocket pivot, distribución, rachas de 5: nada (|t| < 3 o signo distinto por año).
- Ninguna secuencia alcista funciona. Sigue sin aparecer el lado alcista en precio y volumen.
