# OI nuevo por plazo (payload GEX: 0–7, 8–56, 57+ días) frente al movimiento a 20/40 cierres (03/12/2026)

Fuente nueva (no usada hasta ahora): `raw_intraday` guarda el JSON completo del GEX de ~270–500 valores por día desde
julio, con OI por strike y plazo. Evento: ≥ 300 contratos nuevos y ≥ 10 % del OI del plazo y lado, strike ≥ 2 % OTM.

| Plazo | Lado | Se mueve a favor (20 cierres) | Base líquidos | Base tercio alto de OI |
|---|---|---:|---:|---:|
| 57+ días | CALL | 17 % (n 84) | 21 % | 20 % |
| 57+ días | PUT | 23 % (n 113) | 32 % | 32 % |
| 8–56 días | CALL | 23 % (n 479) | 22 % | 19 % |
| 8–56 días | PUT | 33 % (n 459) | 33 % | 33 % |

A 40 cierres, igual (muestras más pequeñas). El OI nuevo a largo plazo no anticipa movimiento en su dirección; los puts
largos nuevos van seguidos de MENOS caída (coberturas), como en los demás estudios de puts.
Huecos y GEX (H5) y huella previa de OI (H6): ver research/gap_gex_20261203.
