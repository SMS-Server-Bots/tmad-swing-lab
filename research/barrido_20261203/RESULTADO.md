# Barrido sistemático: variables del Scanner + 24 nuevas de OI frente al movimiento posterior (03/12/2026)

Panel: 56.373 valor-días, 78 sesiones (30/07–27/11), 113 variables del Scanner + 24 de OI. 354 pruebas.
Objetivos: dirección a 20 cierres (máx. alza − máx. baja en σ del propio valor), magnitud a 20 cierres, exceso a 5 sesiones.
Filtro: mismo signo y |t| ≥ 1,5 en cada mitad del periodo. Por azar pasarían ~3–5.

- Exceso a 5 sesiones: ninguna variable estable.
- Dirección a 20 cierres: 3 estables (lo que se espera por azar), con IC pequeños (0,02–0,04):
  puts_up_price_up5 (+0,039, t 4,6), calls_up_price_down5 (−0,020), vol_ratio (−0,023).
  Por cuadrantes no son reglas limpias: el signo de los componentes cambia entre mitades.
  Lo único coherente con la idea de Raul: calls con OI subiendo fuerte mientras el precio cae en 5 días →
  dirección +0,21σ mejor que el resto de los que caen, en las DOS mitades, sobre todo porque caen menos después
  (P(baja ≥ 1σ) 25 % frente a 29 % y 45 % frente a 53 %), no porque suban más.
- Magnitud: muchas estables, pero son efecto de medir en σ del propio valor (los valores poco volátiles se mueven
  más en «sus» σ: la volatilidad vuelve a la media). No sirven para elegir opciones sin comparar con la IV.

Límite principal: 78 sesiones con variables. Lo que se confirme tendrá que salir del seguimiento prospectivo.
