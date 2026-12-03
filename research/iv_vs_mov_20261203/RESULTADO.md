# Movimiento previsto por TMAD frente a la IV de las opciones (03/12/2026)

IV ATM (5–45 días y 60–120 días) del mapa de calor diario, 12 sesiones de entrada (10–25/11), ~560 valores/día.
Modelo de volatilidad a 5 cierres con las variables del Scanner, entrenado solo con fechas anteriores (desde julio).
Straddle ATM valorado con la misma IV a los 5 cierres (aísla el movimiento; sin costes).

- Ordenan el movimiento real (rango, media por día): IV 30d 0,78 > modelo TMAD 0,75 > vol20 0,69.
  El mercado de opciones ya descuenta lo que sabe TMAD (y algo más).
- Decil 9 (TMAD prevé más que la IV): realizado/IV 0,96, igual que el resto → no hay opciones «baratas».
- Decil 0 (IV muy por encima de lo previsto): realizado/IV 0,70 y straddle −4,1 % en 5 días frente a ~−1,5 % del
  resto. Pero lo mismo da vol20/IV (0,70): es la prima habitual de IV alta frente a la histórica, no información de TMAD.
- Uso práctico: como FILTRO al comprar opciones, evitar las del decil 0 (caras para lo que se va a mover).
- Muestra: 12 sesiones en un episodio de caída; repetir cuando se suban W49 y siguientes.
