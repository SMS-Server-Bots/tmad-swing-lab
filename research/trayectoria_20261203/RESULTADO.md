# Trayectoria, solapamiento, robustez y economía de opciones (03/12/2026, noche; a raíz de la revisión externa de ChatGPT)

**Cuándo ocurre el movimiento** (exceso medio a favor, entrada en la apertura siguiente):
| | 1d | 5d | 10d | 20d | 40d | 60d |
|---|---:|---:|---:|---:|---:|---:|
| SOBREEXTENSION | +0,4 | +2,8 | +5,1 | +8,9 | +9,6 | +11,8 |
| SPIKE_FADE | +0,3 | +0,8 | +1,7 | +3,4 | +3,2 | +4,0 |
| DEBILIDAD | +0,1 | +0,8 | +1,5 | +2,1 | +2,7 | +3,8 |
| APALANCADO | +0,1 | +1,0 | +1,3 | +2,1 | +1,7 | +2,3 |
Gradual, casi todo en las primeras 20 sesiones. Entrar 1 o 3 días más tarde apenas cambia nada (no hay prisa).

**Robustez**: con una sola señal por valor cada 20 sesiones, SOBREEXTENSION −7,8 % (t 7,4), SPIKE −3,2 %, DEBILIDAD −1,7 %.
Solo valores ≥ 10 $: −8,2 %, −2,3 %, −2,3 %. No depende de céntimos ni de repeticiones del mismo valor.

**Solapamiento**: SPIKE y SOBREEXTENSION comparten el 48 % de los eventos; lo propio de SOBREEXTENSION (sin SPIKE ni
DEBILIDAD) da −17 % (n 249); SPIKE sin SOBREEXTENSION −1,9 %; DEBILIDAD sin SOBREEXTENSION −0,8 %. Es UN fenómeno
(subida con volumen que no se sostiene), concentrado en SOBREEXTENSION; las otras dos aportan poco por separado.

**Retorno absoluto** (no frente a pares): SOBREEXTENSION −5,4 % a 20 ses. (cae el 61 %), −11 % a 60; SPIKE −2,5 %;
DEBILIDAD −1,4 %; APALANCADO +4,3 % (sube el 65 %). En la trayectoria, las bajistas tocan antes la barrera en contra
(±1σ de 20 días) tan a menudo como la favorable (≈ 40 % / 40 %): son valores muy volátiles.

**Opciones (aproximación Black-Scholes, sin primas históricas)**: put ATM a 60 días en las bajistas ≈ empate con IV = RV y
PIERDE con la IV realista tras un día así (RV × 1,3–1,6): SOBREEXTENSION −3 % a −7 % de la prima a 20 sesiones, mediana −7 %
a −9 %, gana el 36–40 %. Call ATM a 60 días en APALANCADO: +8 % a +30 % de la prima a 20 sesiones, gana el 53–57 % (n 49).
→ Las bajistas sirven como FILTRO (no comprar calls) o con estructuras que no paguen la IV (corto con cobertura,
spreads), no con puts compradas. APALANCADO es la candidata más clara para calls, con muestra pequeña.
