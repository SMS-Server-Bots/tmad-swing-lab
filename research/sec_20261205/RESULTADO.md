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
