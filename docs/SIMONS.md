# ¿Se puede copiar a Jim Simons?

El fondo Medallion, de Renaissance, reportó un promedio cercano a 66 % anual antes de
comisiones y 39 % después, de 1988 a 2018 [1]. Está cerrado a inversionistas externos.
El RIEF, un fondo de la misma firma abierto a ellos y con posiciones de más largo
plazo, perdió 19 % en 2020; desde su inicio acumulaba 9,1 % anual, frente a 9,7 % del
índice [2]. Ni la misma casa le trasladó ese resultado a un fondo de más plazo.

## Qué probamos
Una versión sencilla de la idea (`berraco/corto_plazo.py`), no una réplica: con 10
industrias de EE. UU. se quitan los factores comunes de sus correlaciones y se opera
cada día el residuo, comprado en unas y vendido en otras. Son 40 variantes, escogidas
con datos hasta 1989. Los años desde 1990 ya se habían usado, así que es exploratorio.

| Costo por operación | Sharpe hasta 1989 | Sharpe desde 1990 | Sharpe desde 2010 |
|---|---|---|---|
| 0 pb | 2,87 | 1,30 | 0,39 |
| 1 pb | 2,22 | 0,83 | −0,06 |
| 2 pb | 1,58 | 0,36 | −0,52 |
| 5 pb | 1,00 | −0,54 | −0,72 |

Un punto básico (pb) es 0,01 %. El mercado tuvo un Sharpe de 0,52 desde 1990.

## Conclusión
- La señal existió, pero se fue gastando. Desde 2010, un costo de 0,86 pb la anula.
- El resultado sin costos es optimista: supone operar al mismo cierre que da la señal,
  y parte puede venir de precios que se actualizan con retraso.
- Para acercarse a Simons harían falta miles de acciones, datos dentro del día,
  ejecución muy barata y deuda. Con datos diarios de 10 industrias no se puede.

## Fuentes (consultadas en resumen)
1. Cornell, *Medallion Fund: The Ultimate Counterexample?*, reseñado en https://www.institutionalinvestor.com/article/2bswymr8cih3jeaslxc00/portfolio/famed-medallion-fund-stretches-explanation-to-the-limit-professor-claims . La capitalización de esas cifras está en discusión: https://arxiv.org/abs/2405.10917v1
2. https://www.bloombergquint.com/business/renaissance-hedge-funds-see-red-in-2020-while-market-turns-green
