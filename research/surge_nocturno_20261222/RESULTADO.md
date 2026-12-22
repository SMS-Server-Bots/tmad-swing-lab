# Surge nocturno y calls a más de 20 días — 22/12/2026

## 1. Corrección: medíamos el surge a otra hora
- El surge que publica Alessio antes de abrir es el estado que la app recalcula por la noche. Tras la apertura se borra: DIA 11/12, z de puts 2,89 («High Put GEX») a las 15:41 de Madrid y −0,57 a las 16:41.
- Hasta el 15/10 la app no actualizaba la z durante el día (todas las pasadas iguales). Desde el 16/10 sí. El bot no pasa el Scanner entre la noche y las 15:35, así que desde entonces solo quedan restos en la primera pasada.
- `research/put_surge_20261211` usaba la foto de cierre: antes del 16/10 entraba una sesión tarde y después medía el surge del día en curso, no el nocturno.
- El mapa de calor diario (12:10 de Madrid) sí guarda ese estado por contrato: sesión 10/12, cambio de GEX de puts SPY +1.236 M (797 M a ≤ 1 día), QQQ +711 M (395 M), DIA +32 M.

## 2. PUT SURGE nocturno, entrada en la apertura (`noct*.py`, 70 sesiones)
Exceso frente a valores del mismo día, sin surge y con el mismo movimiento la víspera (n 4.041):
| Mismo día | 1 ses. | 3 ses. | 5 ses. |
|---:|---:|---:|---:|
| −0,15 % (t −2,8) | −0,19 % (t −2,2) | −0,25 % (t −2,2) | −0,08 % |
A 3 sesiones, negativo en los 6 meses. Tamaño similar a los costes: no opera solo. CALL SURGE nocturno: nada. «En todo el mercado» → SPY: nada (casi todo es la caída de la víspera).

## 3. CALLS a > 20 días, volumen ≥ 5 × su mediana y ≥ 500 contratos, precio quieto, puts largas normales
Hallado mirando ~10 grupos; 19 sesiones evaluables (182 casos, 139 valores). Controles del mismo día.
| Medida (5 sesiones) | Señal | Control | p |
|---|---:|---:|---:|
| Desde el cierre: sube ≥ 1σ | 14,8 % | 8,4 % | 0,0015 |
| … sesiones ≤ 03/12 / ≥ 04/12 | 14,2 / 16,4 % | 8,6 / 7,8 % | |
| Desde la apertura siguiente: cierra ≥ 1σ | 12,1 % | 9,1 % | 0,10 |
| Desde la apertura: toca +1σ | 33,0 % | 26,4 % | 0,014 |
Aguanta sin resultados, una vez por valor y con volatilidad baja; con 3–5× no aparece; con puts tampoco. La media del exceso desde la apertura no se distingue del control (1,61 % / 1,31 %; p 0,29).
p sin corregir por el número de grupos mirados.

## 4. Hipótesis congeladas (datos desde la sesión 22/12)
- **CALLS_LARGAS_5X:** definición de §3, entrada en la apertura siguiente. Éxito: toca +1σ√5 en 5 sesiones más que los controles del mismo día, con p < 0,05 y ≥ 200 casos nuevos.
- **PUT_NOCTURNO:** z ≥ 2 antes de abrir. Éxito: exceso a 3 sesiones < 0 con t ≤ −2 en ≥ 40 sesiones nuevas. Necesita una pasada del Scanner antes de la apertura.
