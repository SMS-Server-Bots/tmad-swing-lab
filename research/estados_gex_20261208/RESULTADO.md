# Estados de varios días y «momentos de mercado» (08/12/2026, madrugada)

Idea de Raul: no buscar un método que funcione siempre, sino situaciones de mercado predecibles («el GEX se calienta + OI»,
cambios de tendencia, regímenes).

## 1. Estados de GEX/OI (estados.py): ninguno confirma
GEX y OI por strike de la primera pasada diaria (~427 valores/día, 92 días). Inclinación de gamma = Σ GEX neto / Σ |GEX|.
Descubrir ≤ 30/09, confirmar ≥ 01/10; dirección (5 y 20 sesiones frente a la misma pasada) y tamaño del movimiento.
- Calentamiento alcista (inclinación sube 3 días + OI de calls + precio plano, n 358): no anticipa subidas (0 a −1 %).
- Calentamiento bajista (puts, n 248): −0,6 % a 5 sesiones en las dos fases, t < 1.
- Gamma muy negativa 3 días (n 910): −1,8 % a 5 sesiones (t −4,0) en el descubrimiento, −0,5 % (t −0,7) en la confirmación.
- Paso a gamma positiva: algo menos de movimiento después (−0,10σ, t −2,8 en la confirmación): lo que dice la teoría, poco.
- Por régimen no se puede validar: en ago–sep el SPY estuvo siempre sobre su media de 50; los días bajistas solo existen en
  oct–nov. Cuatro meses de datos de opciones son dos «momentos de mercado».

## 2. Regímenes con 2 años de Massive, universo con opciones (regimenes.py)
Régimen = SPY sobre/bajo su media de 50 × volatilidad del SPY sobre/bajo su mediana de 250. Mapa de 2 dimensiones por régimen
(275 celdas-régimen), descubrir en el año 1 y confirmar en el año 2: 0 a 5 y 20 sesiones; a 60, 3. El año 1 casi no tiene
días bajistas tras el arranque de los cálculos (solo se comparan bien los regímenes alcistas).

## 3. Situación confirmada: momentum en mercado alcista tranquilo (momentum_regimen.py)
Valor del universo con opciones en el 20 % con mejor tendencia de 20 días + día de volumen 2–3×, con SPY sobre su media de 50
y volatilidad baja: +0,65 % a 5 sesiones, +2,4 % a 20 (t 2,7) y **+3,0 % a 60 (t 4,3; año 1 +3,1 / año 2 +2,9)**; positivo
en 5 de 6 trimestres; una por valor +3,0 % (t 2,9). En absoluto a 60 sesiones +8,4 % de media, +4,4 % de mediana, sube el 56 %.
Matices: mediana frente a pares negativa (lo arrastran pocos ganadores grandes); sin volumen también +3,1 % a 60 pero desigual
(+5,2 / +0,3); con volumen ≥ 3× no funciona (euforia); en volatilidad alta nada y con SPY bajista se da la vuelta (−2,4 %).
Cuadra con la literatura (el momentum funciona tras mercados alcistas y falla en los bajistas).
→ En papel como **MOMENTUM_REGIMEN_V1** (swing_lab/spike_fade.py; se activa solo en su régimen; hoy APAGADO: el SPY está bajo
su media de 50 desde octubre). En la ventana del laboratorio: 546 eventos, +2,0 % a 20 sesiones.
