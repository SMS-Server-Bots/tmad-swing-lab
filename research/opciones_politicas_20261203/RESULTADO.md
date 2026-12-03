# Matriz de políticas de opciones por estrategia (03/12/2026; propuesta de la revisión de ChatGPT)

Definida antes de mirar: 30/60/90 días × delta 0,30/0,50/0,70 × salida a 5/10/20 sesiones + spread comprado 0,50−0,25.
Black-Scholes con IV = volatilidad realizada × 1,0 (optimista) y × 1,3 (realista tras un evento); sin caída de IV ni
diferencial compra/venta. En % de la prima.

- SOBREEXTENSION (puts): con IV realista ≈ 0 en casi todas (entre −9 % y +2 %); lo mejor, spread o delta 0,70 (+0 a +2 %,
  gana el 53–59 %). Con IV = RV, +2 % a +15 % de media pero mediana ≈ 0.
- SPIKE_FADE y DEBILIDAD (puts): pierden con IV realista (hasta −21 %).
- APALANCADO (calls, n 52): positivo en toda la matriz; con IV realista, delta 0,70 o spread a 60 días y salida a 20
  sesiones: +16 % a +20 % de la prima (gana el 60–62 %); con IV = RV, +25 % a +28 %.
- REBOTE_CALLS (calls): ≈ 0 o negativo incluso con IV = RV (valores hundidos y muy volátiles: el rebote no paga la prima).
Lección: no basta con acertar la dirección; el movimiento esperado tiene que superar lo que cobra la opción. Las señales en
valores muy volátiles no compensan; en megacaps (opciones baratas respecto a la deriva) sí.
