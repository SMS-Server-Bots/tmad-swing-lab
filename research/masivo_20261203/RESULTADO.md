# Eventos con mecanismo sobre 2 años de Massive (03/12/2026, noche)

Mismo método que deriva_20261203 (referencia de igual volatilidad y tamaño, t semanal NW, año 1 / año 2).

**Lo que se confirma: la debilidad en días de subida con volumen anticipa caídas, y dura hasta 3 meses**
- SPIKE_FADE_V1 a largo plazo: −3,2 % (20 ses.), −2,9 % (40), **−3,7 % (60; t 4,0; los dos años; mediana −2,9 %)**.
  Entrando en la apertura siguiente es incluso algo mejor (−4,0 % a 60). Sirve para puts a ~3 meses.
- Mapa de las subidas ≥ 1σ con volumen ≥ 2× (17.038): con cierre FUERTE, ≈ 0 en todos los quintiles de tendencia; con
  cierre DÉBIL, negativo en los extremos: hundidos −4,7 % (año 1 −3,7 %, año 2 −5,4 %) y muy fuertes −2,2 %.
- Hundidos + subida con volumen y cierre débil (rebote fallido): −4,2 % a 20 ses., **−8,9 % a 60 (t 6,4; mediana −8 %)**.
- «Capitulación con giro» (hundido + subida ≥ 1σ con volumen ≥ 2×): −3,0 % a 20, −4,8 % a 60 → los rebotes con volumen
  en valores hundidos se venden.
- Valores fuertes con una caída ≥ 1σ y volumen BAJO: −2,1 % a 20, −4,1 % a 40 (los dos años, no concentrado en pocos
  días). Con volumen normal o alto, ≈ 0. Curioso; se anota, no se sigue.
- En 2025–26 no hay reversión a corto: los perdedores de 1 semana/1 mes siguen perdiendo (−0,8 % a 20 ses.).

**Lo que no aparece: contrapartida alcista**
- Martillo en hundidos (+1,9 %, t 1,6), bajada con volumen que recupera (+1,1 %, t 1,0), retroceso tranquilo en tendencia,
  giro de hueco bajista, subidas con cierre fuerte: nada significativo.
- Cola derecha a 3 meses: tras subidas ≥ 3σ con cierre fuerte, P(sube ≥ 1σ) 38 % frente a 30 %, pero también P(baja ≥ 1σ)
  23 % frente a 18 %: es más volatilidad en los dos sentidos (lo que la IV ya suele cobrar tras una noticia).

En papel desde el 04/12: SPIKE_FADE_V1 y DEBILIDAD_V1 (swing_lab/spike_fade.py; DEBILIDAD = subida ≥ 1σ, volumen ≥ 2×,
cierre < 70 % del rango, en el 20 % más hundido o más fuerte, sin los de SPIKE_FADE; histórico −2,0 % a 20 ses., t 3,6).
