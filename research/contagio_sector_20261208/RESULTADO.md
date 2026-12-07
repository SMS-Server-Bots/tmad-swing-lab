# Situaciones de sector (idea del módulo de contagio de ETF de Raul) — 08/12/2026, madrugada

Universo con opciones, 2 años de Massive. Valor → ETF de sector (lista SECTOR_ETFS del bot) por correlación en exceso del SPY
(≥ 0,3), estimada con un año y aplicada al otro (848 de 1.122 acciones). Sector «alcista tranquilo» = ETF sobre su media de
50 y volatilidad de 20 días bajo su mediana de 250.

| Momentum con volumen (20 % mejor tendencia 20 d + volumen 2–3×) | 60 sesiones | Mediana |
|---|---:|---:|
| SPY alcista tranquilo + sector alcista tranquilo | **+6,1 %** (t 3,8; año 1 +4,9 / año 2 +9,4; n 739) | +0,6 % |
| SPY alcista tranquilo, sector no | +1,3 % | −3,2 % |
| SPY no, sector sí | −4,6 % (+4,1 % a 5 ses.) | −7,3 % |
| Ninguno | +1,5 % | −4,7 % |
Robustez del doble régimen: una por valor +6,3 % (t 2,8; absoluto +14,7 % de media, +7,7 % de mediana, sube el 63 %);
10 % mejor tendencia +7,6 %; placebo (tendencia 60–80 %) +0,2 %; solo momentum sin volumen +6,8 % (t 1,9).
**Pero es casi un único tema:** los 10 valores que más suman aportan el 99 % (SNDK, AAOI, BE, IREN, ICHR, FLNC, FORM, AEHR,
UUUU, CIFR); por sector SOXX/SMH/XLK +22 a +27 % y ARKK/ARKF −14 a −16 %; por trimestre +14 % (2026 T1) a −6 % (2026 T2).
Además, todos los valores en doble régimen ya dan +2,5 % (t 4,1): lo que funciona es estar en el sector caliente del momento.
- Contagio clásico (el ETF sube fuerte y el rezagado de ese día se pone al día): NO, en ningún régimen (−0,7 % a +0,3 %).
- Líderes dentro de un sector tranquilo y cambios de tendencia del sector (recupera o pierde su media de 50): nada.
Lectura: la «situación» existe (tema líder con mercado y sector tranquilos), pero en 2 años es casi un episodio (semis/IA):
no se puede confirmar como regla. Se marca en papel: MOMENTUM_REGIMEN_V1 guarda el ETF de sector y su régimen, y el marcador
lo separa (ventana del laboratorio: con sector tranquilo +5,4 % a 20 sesiones, mediana +2,6 %; sin él +0,5 %).
Scripts: sector.py, doble_regimen.py.
