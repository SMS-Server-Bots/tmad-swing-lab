# Búsqueda sistemática de parejas de condiciones del Scanner, con validación (03/12/2026, noche)

33 condiciones binarias (Scanner + precio/volumen), 519 combinaciones (solas y parejas) con ≥ 60 casos.
Descubrimiento 22/07–25/09/2026; confirmación 28/09–13/11 (5 ses.) y 28/09–22/10 (20 ses.). Solo se miran en
confirmación las 20 mejores del descubrimiento. Referencia de igual volatilidad y tamaño; entrada en la apertura siguiente.

- 5 sesiones: confirma 1 de 20 (long_score ≥ 80 + volumen ≥ 2× → peor). Es lo que daría el azar.
- 20 sesiones: el signo se repite en 10 de 20 (azar). Ninguna combinación nueva fiable.
- Dos familias se repiten en las dos ventanas:
  1) valor hundido + interés comprador (CALL SURGE, Call Buying) → rebote: confirmación +4,6 % (CALL SURGE) y +2,0 %
     (Call Buying). Ya en papel como REBOTE_CALLS_V1.
  2) CALL FADE (volumen de calls OTM hundido, z ≤ −2) → peor a 20 sesiones: −0,8 % (descubrimiento) y −2,2 %
     (confirmación), 3 de 4 meses negativos, repartido en 775 valores. Histórico con la regla: −1,3 % (t −3,1, mediana
     −1,3 %, aciertos 56 %). En papel como CALL_FADE_V1 (swing_lab/rebound.py), lectura bajista / filtro para no comprar calls.
