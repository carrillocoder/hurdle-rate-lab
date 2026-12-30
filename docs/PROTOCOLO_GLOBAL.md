# Protocolo global: una regla, tres mercados nuevos

Escrito antes de descargar los datos. Busca una respuesta más firme con más
historia, no con más ajustes.

- **Regla:** la misma de Japón (`hurdle/japon.py`), sin cambios: 50 % acciones
  grandes baratas y 50 % grandes ganadoras, de vuelta a 50/50 cada 21 días, sin
  deuda y con los mismos costos supuestos.
- **Datos nuevos:** EE. UU. desde los años 20, Europa y Asia-Pacífico sin Japón desde
  1990, de Kenneth French. Japón queda fuera de la prueba porque ya lo vimos.
- **Medida principal:** promedio de la ventaja mensual contra el mercado propio de
  cada región. Los meses con una región pesan 1; con las tres, se promedian y pesan
  2,14 (la información de tres series con correlación supuesta de 0,2).
- **Victoria solo si** el IC del 95 % (bootstrap por bloques de 12 meses) queda
  completo sobre cero. Se corre una vez.
- **Capacidad de la prueba:** error esperado cercano a ±0,9 puntos. Detectaría una
  ventaja real de 1 punto el 55 % de las veces, de 1,5 el 88 % y de 2 el 99 %.
- **Además se reporta:** cada región, cada década, los últimos 20 años y el doble de
  costos. Si gana en total pero no en los últimos 20 años, se dice en el titular.
- **Límite:** valor e impulso se descubrieron con parte de estos datos de EE. UU. Las
  otras dos regiones sirven de contraste.

## Código fijado antes de ver resultados
Solo se habían revisado columnas y fechas. Los meses son de calendario.

`48af5874688a77bdd466a5a0c4171bdef30f15ffc4440e39d7e97769d0897089 *hurdle/mundial.py`
