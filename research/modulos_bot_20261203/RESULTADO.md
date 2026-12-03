# Calibración de los módulos del bot de alertas y del contagio ETF → acciones (03/12/2026, noche)

**Módulos del bot** (puntuaciones guardadas por el propio bot en feature_observations, 72.052 valor-días, 74 días entre el
20/07 y el 02/12; correlación de rango con el exceso a 5 y 20 sesiones frente a igual volatilidad y tamaño; descubrimiento
hasta el 25/09, confirmación desde el 28/09):
- Ningún módulo acierta en las dos ventanas.
- **Líderes / contagio (relationship_lead_lag_score): falla en las dos a 20 sesiones** (IC −0,052, t −2,8; luego −0,027;
  quintil alto − bajo −1,4 % y −2,0 %): cuando los ETF y líderes relacionados «empujan» al alza, el valor va PEOR.
- Contexto y amplitud sectorial, grafo, fuerza relativa, tendencia y momentum del Scanner, deterioro relacional, GEX por
  plazos y sus cambios, muros: aciertan en una ventana y se dan la vuelta en la otra (dependen del régimen).
- Confirmación apalancada, acumulación de calls/puts, put/call: ≈ 0.

**Contagio con 2 años de Massive** (cada acción asignada cada mes a su ETF más correlacionado entre 24):
- La acción que se queda atrás cuando su ETF sube ≥ 1σ NO alcanza: va −0,7 % peor a 20 sesiones (t −2,9, los dos años).
- La que aguanta cuando su ETF cae: ≈ 0. Inercia sectorial (ETF mejor/peor a 5 días → sus acciones): ≈ 0.
- Con QQQ ≥ +1σ y la acción ≥ 1σ por debajo: −2,3 % a 20 sesiones (t −4,9, n 447); con SPY: 0. Curiosidad.

Conclusión: no hay contagio aprovechable; la debilidad relativa en días buenos persiste (misma familia que SPIKE_FADE).
Para el bot: el módulo de líderes no debería sumar como argumento alcista si se reactivan las alertas.

## Módulos CONECTADOS (conectados.py)
- Fusión simple de todos los módulos con el signo del bot: IC −0,004 (5 ses.) y −0,014 (20 ses.): nada.
- Modelo que aprende las combinaciones y el régimen (GBM, solo con el pasado, embargo): fuera de muestra AL REVÉS
  (IC −0,054 a 5 ses., t −2,2; negativo en sep, oct y nov; quintil alto − bajo −0,8 %). Lo aprendido se invierte.
- Por contexto de mercado (> +10 / < −10): ningún módulo mantiene el signo en las dos mitades dentro del mismo régimen,
  salvo tendencia/momentum del Scanner en días alcistas (+0,026/+0,030 y +0,025/+0,037), con solo 6 días alcistas en la
  2ª mitad. Pista a repasar con más meses; no se pone en papel.
Coherente con el bot en vivo (116 operaciones, +0,11 %/op., t 0,34).
