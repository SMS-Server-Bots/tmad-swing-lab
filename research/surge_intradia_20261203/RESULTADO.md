# SURGE y acumulación de GEX en un strike, vistos durante la sesión (03/12/2026)

Motivo: CIBR 02/12. Alessio: CALL SURGE y +1 M de GEX en 110 C (18/12), «pumping after hours».
Nuestros datos lo tenían en la primera pasada (15:43 Madrid): otm_call_volume_z 3,56; el strike 110 pasó de
0,75 M a 1,54 M de GEX (+0,79 M, 26 % del GEX absoluto del ticker, 9,7 % fuera de dinero). El bot de alertas
lanzó CIBR largo a las 16:37 a 100,31.

Datos: 92 sesiones intradía (22/07–02/12) desde GitHub, todas las pasadas y todos los tickers ≥ 3 $.
Entrada al precio de la foto en que se ve la señal. Exceso sobre la media del universo de la misma pasada.

1. **CALL/PUT SURGE intradía (z ≥ 2…5, todo el día o antes de las 17:00): nada.** Mejor caso CALL z ≥ 5,
   +0,51 % al cierre siguiente (t 1,6). Con z ≥ 4 hay ~25 casos al día: el surge es frecuente, no raro.
2. **Un strike OTM con ≥ 50 % del GEX absoluto del ticker: funciona AL REVÉS de la lectura «smart money».**
   - Calls: −1,0 % al cierre siguiente (t −2,4), −2,3 % a 5 sesiones (t −3,3); negativo en las dos mitades.
   - Puts: el valor SUBE +0,9 % al día siguiente y +2,0 % a 5 sesiones.
   - Controlando por el movimiento previo (decil de retorno desde el cierre anterior): calls −0,95 % (t −2,1)
     y −1,7 % a 5 (t −2,0); puts +1,1 % (t 2,0) y +3,1 % a 5 (t 2,1). Sigue ahí, pero con ~50 combinaciones
     probadas un t ≈ 2 puede ser azar.
   - Lectura probable: acumulación extrema en un strike = especulación concentrada que luego se deshace.
     Los casos tipo CIBR que se publican son los que salieron bien (sesgo de supervivencia).

## Hipótesis congelada (H3/H4) para sesiones POSTERIORES al 02/12/2026
Evento: primera pasada GEX del día en que un strike OTM (≥ 3 %) suma (calls) o resta (puts) ≥ 50 % del GEX
absoluto del ticker (precio ≥ 3 $). Entrada: precio de esa foto.
- H3: CALL → exceso negativo al cierre siguiente y a 5 sesiones.
- H4: PUT → exceso positivo al cierre siguiente y a 5 sesiones.
Revisión con ≥ 40 sesiones nuevas; éxito si t ≥ 2 en la dirección prevista, sin tocar umbrales.
Script: `gex_strike.py` (cambiar solo el filtro de fechas).
