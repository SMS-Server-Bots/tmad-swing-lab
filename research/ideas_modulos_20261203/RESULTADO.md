# Ideas sacadas de la LÓGICA de los módulos del bot (03/12/2026, noche)

Los módulos no funcionan como puntuaciones, pero su lógica se puede convertir en eventos comprobables con 2 años de Massive.

**T1 — Sobreextensión del CORE (scanner_intelligence._overextension) + dónde cierra frente al VWAP del día**
El bot usa «día ≥ +7 %, RVOL ≥ 3, lejos del VWAP» solo como penalización para entrar largo. Como evento bajista:
| Día ≥ +7 % con volumen ≥ 3× y… | n | 20 sesiones | 60 sesiones | Mediana 20 | Año 1 / Año 2 (20) |
|---|---:|---:|---:|---:|---:|
| **cierre por DEBAJO del VWAP** | 1.220 | **−8,9 %** (t 7,9) | **−11,8 %** (t 8,2) | −5,3 % | −6,9 % / −10,6 % |
| cierre ≥ 5 % por encima del VWAP | 454 | −6,3 % | −13,2 % | −5,9 % | |
| cierre entre el VWAP y +5 % | 2.043 | ≈ 0 | ≈ 0 | | |
- Negativo en los 8 trimestres (−3 % a −13 %); aciertos 64 %; sin extremos −9,3 %.
- Por tamaño: 10–30 M$/día −13,5 %, 30–150 M$/día −7,1 %, > 150 M$/día ≈ −1,9 % (no significativo).
- Añade a SPIKE_FADE: fuera de sus eventos, −12,9 % (n 636). Versión amplia (subida ≥ 1σ, volumen ≥ 2×, cierre bajo el
  VWAP): −2,1 % a 20 (t 5,0), n 4.271.
- En papel como SOBREEXTENSION_V1 (lectura bajista; ojo: valores medianos/pequeños, préstamo y primas caras).

**T2 — Confirmación apalancada (relational_features._leveraged_confirmation)**
- El producto apalancado ALCISTA (TSLL, NVDL, TQQQ, SOXL…) negocia ≥ 3× y el subyacente sube ≥ 1σ: el subyacente va
  +2,1 % mejor a 20 sesiones (n 52, aciertos 65 %, los dos años; solo acciones +2,1 %, t 3,3, n 33). Se apaga a 40–60.
  Con umbral 2×: +1,6 % (n 161). Evidencia débil pero alcista y en megacaps. En papel como APALANCADO_V1.
- El inverso negocia ≥ 3× con el subyacente cayendo: no hay rebote (−1,0 % a 20).

**T3 — Asimetría de muros del GEX (gex_intelligence._wall_asymmetry)**: recorrido/riesgo alto o bajo ≈ igual. Nada.
