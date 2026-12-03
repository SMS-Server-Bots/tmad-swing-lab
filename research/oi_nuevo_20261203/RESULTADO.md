# OI nuevo concentrado en un strike OTM: ¿se mueve el valor después? (03/12/2026)

Petición de Raul: detectar las alertas que sí se mueven y por qué, sin umbrales de movimiento en %; la idea es
operar con opciones a ~3 meses (si se mueve se cobra, si no se cierra con poca pérdida).

Datos: OI por strike y por vencimiento de la 1ª foto GEX de cada valor y día, 92 sesiones (22/07–02/12), ~1.220 valores.
El OI de la mañana refleja lo abierto el día anterior → entrada al precio de esa foto.
Evento: strike ≥ 2 % OTM con ≥ 500 contratos nuevos y ≥ 10 % del OI total del lado (calls o puts).
«Se mueve a favor»: el máximo a favor en 20 cierres supera 1σ de 20 días del propio valor (sin % fijo).

Caso CIBR: OI de calls en 110: 1.217 (30/11) → 2.910 (01/12) → 6.038 (02/12). El dinero entró dos días antes del
CALL SURGE visible del 02/12.

| | Eventos | Se mueve a favor | Base (todos los valores) |
|---|---:|---:|---:|
| CALL | 111 (38 días) | 22 % | 22 % |
| PUT | 129 (42 días) | 27 % | 37 % |

Por qué (variables pensadas de antemano; muestras pequeñas, nada significativo):
- Idea de Raul, observable al día +3: precio en contra y OI del strike mantenido → calls 24 % (n 25) frente a 8 % si el
  OI bajó (n 12); puts 47 % (n 17) frente a 27 % (n 15). Va en la dirección que él dice en los dos lados.
- Calls con tendencia de 20 días a favor: 29 % frente a 17 %. Puts con racha de OI (ya subía el día anterior): 32 % frente
  a 24 %; puts más cerca del dinero: 35 % frente a 19 %.
- Tamaño del OI nuevo y vencimiento largo: no distinguen.

Conclusión: el OI nuevo por sí solo no anticipa (igual que la base). La pista a seguir es la de Raul (OI que aguanta
con el precio en contra), con muestra insuficiente → seguimiento prospectivo.
