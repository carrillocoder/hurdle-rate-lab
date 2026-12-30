# Protocolo de Japón

Escrito antes de descargar los datos. Sabíamos por la literatura que en Japón el
impulso funciona poco y que las acciones baratas han pagado más. Por eso el
examen es nuevo para nuestro código, pero no para la historia de las ideas.

- **Datos:** Kenneth French, diarios, en dólares y con dividendos: 6 portafolios
  por tamaño y valor, 6 por tamaño e impulso, y el mercado japonés. Son
  acciones en bolsa, no capital privado.
- **Estrategia principal:** 50 % acciones grandes baratas (BIG HiBM) y 50 %
  acciones grandes ganadoras (BIG HiPRIOR). Vuelve a 50/50 cada 21 días. Sin deuda.
- **Solo grandes** en la principal, porque las pequeñas son costosas de operar.
- **Costos:** 0,20 % por cada unidad negociada. La rotación interna no viene en los
  datos y se supone: 100 % anual en baratas y 600 % en ganadoras, contando compras
  y ventas. Son 0,2 y 1,2 puntos al año. El índice no paga costos.
- **Medida:** crecimiento anual menos el del mercado japonés, en todo el periodo.
- **Victoria solo si** el IC del 95 % (bootstrap pareado, bloques de 12 meses)
  queda completo sobre cero. Se corre una vez y se publica gane o pierda.
- **Descriptivos:** cada mitad sola, las versiones con pequeñas, décadas y costos.

Huella del código antes del examen:
```
4afa83720524caa68dbc7d6a90ea483a387f5a1e7d0428cea49d97245d86bb77 *berraco/japon.py
```

## Resultado (se corrió una vez)
+1,00 punto al año, IC 95 % [−0,76; +2,74]. **No cumple el criterio de victoria.**

## Nota sobre el nombre
El proyecto se llamaba Berraco y su código estaba en `berraco/`. Las huellas de arriba
corresponden al código original, disponible en el commit `6c04d8c`. El cambio de nombre
no alteró los cálculos.
