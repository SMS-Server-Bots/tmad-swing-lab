# SEC (EDGAR): dilución y caídas de los valores jóvenes — 05/12/2026

Datos: presentaciones de 3.229 empresas (09/2024–12/2026; ops/edgar_filings_fetch.py en el VPS, release `edgar-filings`).
Emisión efectiva: 424B1/424B4/424B5/424B7. Registro: S-1, F-1, S-3, F-3 (y /A). PIPE: 8-K con item 3.02.
ANTES = 90 días naturales previos a la señal (se conoce ese día). DESPUÉS = 30 días siguientes (mecanismo).

**El mecanismo de las caídas de los jóvenes es la dilución.**
- Tenían emisión/registro/PIPE en los 90 días previos: SOBREEXTENSION en joven 45 %, segundo fallo en joven 49 %; frente
  a 17 % de un día cualquiera de un joven y 14 % de una SOBREEXTENSION en veterano. Un tercio emite en el mes siguiente
  (control: 8 %): aprovechan la subida con volumen para colocar acciones.

| Exceso a 20 sesiones frente a pares | Con dilución previa | Sin ella |
|---|---|---|
| SOBREEXTENSION en joven | **−26,2 %** (t 4,1; año 1 −18,5 / año 2 −31,6; mediana −31 %; cae el 80 %; n 206) | −6,8 % (mediana −4,5 %; n 249) |
| Segundo fallo en joven | **−32,5 %** (t 11; −27,3 / −35,3; mediana −35 %; cae el 89 %; n 74) | −9,0 % (n 75) |
| SOBREEXTENSION en veterano | −4,6 % (t 1,5; n 61) | −1,5 % |
| Día cualquiera de un joven | −1,5 % | +0,2 % |

- Por tipo (SOBREEXT joven): emisión efectiva −25,9 % (t 7,8), registro −30,5 %, PIPE −33,1 % (t 11,2). Una por valor:
  −23 % / −31 % (segundo fallo). La dilución sola apenas resta: hace falta la subida con volumen que no se sostiene.
- En el laboratorio (330 sesiones): SOBREEXT_JOVEN con dilución −32,5 % (mediana −37 %, 83 % aciertos) frente a −6 %;
  FALLO_REPETIDO_JOVEN con dilución −37 % frente a −0,3 %.
- Implantado: swing_lab/sec_dilution.py marca cada señal de joven con «dilución previa sí/no/sin datos» (base descargada +
  consulta diaria a la SEC de los valores con señal; necesita SEC_USER_AGENT en el VPS) y el marcador lo separa.
- «Sin datos» = valores sin CIK en la lista actual de la SEC (a menudo ya deslistados): 1.740 de 4.969.

Scripts: dilucion.py, dilucion_robustez.py.

## Compras de directivos (formulario 4) como señal alcista — CERRADO: no hay ventaja
Datos estructurados de la SEC 2024 T4–2026 T3 (17.124 compras en mercado de consejeros/directivos en 2.949 valores).
Señal en la fecha de presentación, entrada en la apertura siguiente; frente a pares; 5 señales × 5 cortes.
- Compra ≥ 10.000 $: +0,2 % a 5 sesiones y +0,4 % a 20 (t < 1). Racha de ≥ 2 directivos: +0,3 % / +0,7 % (t < 1).
- Compra ≥ 100.000 $: +0,5 % / +0,7 % (t 1,2 / 1,6). CEO/CFO: +0,5 % / +1,1 % (t ≤ 1,2).
- Lo único con t ≈ 2: CEO/CFO en pequeños, +2,0 % a 20 sesiones (año 1 +1,6 / año 2 +2,3; mediana +0,6 %). Con ~25 cortes
  probados es lo esperable por azar. Con los primeros 6 trimestres parecía haber algo (+0,6 % a 5 sesiones, t 2,6; CEO/CFO
  en jóvenes +4,4 %): con los 8 trimestres se diluye.
- Ventas de ≥ 3 directivos: nada.
Lectura: el efecto clásico de las compras de directivos no aparece en 2024–2026 en este universo. Script: directivos.py.

## ¿Qué noticia oficial va seguida de movimiento? (items de 8-K, 05/12)
20 tipos de 8-K × todos/jóvenes/veteranos, entrada en la apertura siguiente a la presentación; exigencia |t| ≥ 3 y mismo
signo los dos años (por la cantidad de pruebas). Todo lo que pasa es BAJISTA y casi todo de financiación o apuros:
- **8-K 3.02 (venta de acciones no registrada, PIPE): −6,5 % a 20 sesiones (t 7,6; −6,2 / −6,6; n 930) y −8,7 % a 60;
  en jóvenes −11,1 % y −17,8 % a 60.** Es una señal por sí sola, sin condición de precio.
- 8-K 1.01 (acuerdo importante; en pequeños suelen ser acuerdos de financiación): −2,1 % a 20 (t 7,8); jóvenes −5,0 %, −7,7 % a 60.
- A 60 sesiones también: aviso de exclusión de bolsa (3.01) −14,8 %; cambio de derechos de accionistas (3.03) en jóvenes
  −13 %; cambio de auditor (4.01) en jóvenes −15 % (n 34); compra/venta de activos (2.01) en jóvenes −9 %.
- Resultados (2.02) tras la presentación: ≈ 0 (sin deriva posterior, como con el detector propio).
- Único positivo: reestructuración/despidos (2.05) en veteranos +7,2 % a 60 (t 3,1; n 114), pero ≈ 0 a 20: probablemente azar.
- Participaciones de activistas (13D): sin datos; desde 2025 la SEC las publica como «SCHEDULE 13D/13G» y la descarga no
  las incluía (habría que relanzarla con esos formularios).
Lectura: el «por qué» de los movimientos previsibles es siempre el mismo: empresas jóvenes que se financian emitiendo
acciones. No aparece nada alcista. Script: items_8k.py (tabla completa en items_8k.csv).

## Comprobación de realidad: ¿cuántas de estas caídas tienen opciones? (07/12)
Universo TMAD = 1.330 valores con flujo de opciones en el escáner (jul–dic 2026; aproximado para 2025).
| | En universo TMAD | Fuera |
|---|---|---|
| SOBREEXT joven con dilución | 48 de 206 (23 %): −5,1 % (mediana −6,3 %) | −32,7 % |
| SOBREEXT joven sin dilución | 110 de 249: +1,4 % | −13,2 % |
| Segundo fallo joven con dilución | 17 de 74: −17,7 % (n pequeño) | −36,9 % |
Las grandes caídas están casi todas en valores SIN opciones (o con opciones ilíquidas): para operarlas con puts apenas hay
casos. Dentro del universo con opciones el efecto es mucho menor.
