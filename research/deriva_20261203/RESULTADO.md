# Subidas fuertes con volumen: qué pasa después (03/12/2026) — PRIMER EFECTO ROBUSTO

Datos: Massive grouped daily, todo EE. UU., 11/2024–11/2026 (2 años, dos regímenes). Valores con precio ≥ 5 $ y
≥ 10 M$/día. Evento: día ≥ 3σ con volumen ≥ 3× la media de 20 días. Entrada al cierre del día de reacción.

| Grupo (a 20 sesiones) | n | Frente a todos | Frente a igual volatilidad y tamaño | t | Año 1 | Año 2 | Mediana |
|---|---:|---:|---:|---:|---:|---:|---:|
| Subida, cierre DÉBIL (< 70 % del rango) | 888 | −3,3 % | **−3,2 %** | **−5,2** | −2,4 % | −3,9 % | −2,0 % |
| Subida, cierre fuerte | 1.540 | −0,8 % | −0,7 % | −0,7 | | | |
| Placebo: subida ≥ 3σ SIN volumen | 2.580 | −0,3 % | −0,1 % | −0,2 | | | |
| Bajada con cierre en mínimos | 2.021 | | −0,5 % | −2,0 | +0,4 % | −1,4 % | −0,1 % |

- Recortando el 2 % de extremos sigue igual (−4,2 %, t −5,8). Por tamaño: 10–30 M$/día −9 %, 30–150 M$/día −3,8 %,
  > 150 M$/día ≈ 0 (no funciona en los grandes).
- Para opciones bajistas: cae ≥ 1σ en 20 cierres el 26 % frente al 21 % de un valor cualquiera.
- Con TMAD (desde 30/07): dentro del universo TMAD también (−4,2 %, n 47); con CALL SURGE ese día −13,7 % (n 8,
  anecdótico; coherente con el resto de efectos contrarios del flujo extremo).
- Lectura: subidas con mucho volumen que no consiguen cerrar arriba = alguien vende en la subida; el valor se desinfla.
- Las bajadas con volumen no siguen bajando de forma fiable (la media sale por unos pocos casos extremos).

En papel como SPIKE_FADE_V1 (swing_lab/spike_fade.py) desde el 04/12; reglas congeladas.
