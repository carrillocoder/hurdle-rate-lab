# Protocolo: ¿le ganamos al S&P 500?

Escrito antes de descargar o abrir los datos. Los métodos quedan congelados como
están en `hurdle/motor.py` y `hurdle/indice.py`.

## Datos
- 10 industrias de EE. UU., mercado total y tasa libre de riesgo, diarios desde
  1926, de la biblioteca de Kenneth French. Incluyen dividendos.
- El mercado total de French **no es** el S&P 500: abarca todas las acciones de
  NYSE, AMEX y NASDAQ. Se usa por su historia larga. La confirmación usa el
  S&P 500 con dividendos (^SP500TR) en los días en que exista.

## Reglas
- Decisión cada 21 días, solo con datos pasados.
- Costo de 0,10 % por rotación y 1,5 % anual sobre lo apalancado, además de la
  tasa libre de riesgo. No se incluyen impuestos.

## Prueba principal
1. **Selección (hasta 1989):** el campeón es el método con mayor Sharpe. Su
   exposición se escala para igualar la volatilidad del índice en ese periodo,
   con tope de 2.
2. **Examen (1990 en adelante):** se corre una sola vez.
3. **Hay victoria solo si** el intervalo del 95 % de la diferencia de crecimiento
   anual (bootstrap pareado, bloques de 12 meses) queda completo sobre cero.

Los demás métodos se muestran con p ajustado por comparaciones múltiples, y son
descriptivos. Escoger después "el que ganó" no vale.

## Pregunta secundaria
El primer motor contra Kelly fraccional a igual volatilidad (`hurdle/real.py`), con el
mismo criterio del intervalo sobre cero.

## Compromiso
Se publica el resultado, gane o pierda. Todo cambio posterior al modelo se
reporta como exploratorio, porque los datos ya no serían nuevos.

## Limitación conocida
Varios métodos se publicaron después de 1990 y sus autores vieron parte de estos
datos. El examen es limpio para nuestra selección, no para la historia de las ideas.

## Control de la prueba
Con 100 historias simuladas de cada tipo (`python -m hurdle.placebo --n 100`):
- **Sin ventaja posible:** declara victoria en 3 de 100, cerca del 2,5 % esperado.
- **Con una ventaja fuerte plantada:** la detecta en 100 de 100. Es una ventaja de
  5,2 puntos anuales en promedio; una más pequeña puede pasar inadvertida.

## Enmienda 1: búsqueda amplia (escrita antes de descargar los datos)
- Se buscan cientos de variantes en `hurdle/busqueda.py`, **solo con datos hasta
  1989**; el programa de búsqueda descarta el resto al cargar.
- Las señales se calculan con un día de rezago, para no operar al mismo cierre
  que se usa para decidir.
- La forma de escoger (la mejor sola, o el promedio del mejor 10 %) se decide
  validando en décadas separadas, también antes de 1990.
- El campeón resultante reemplaza al del punto 1 como prueba principal. Se
  examina una sola vez de 1990 en adelante, con el mismo criterio de victoria.

## Congelación antes del examen
Campeón: promedio del mejor 10 % de la rejilla, elegido con datos hasta 1989.
Validación previa por décadas (fuera de muestra): +5,47, +1,80, +0,65 y +0,98 pp al año.
Huellas SHA-256 del código:
```
e0cbf5a73306e98c70f51c03c0fb0af9ed77b626e59098f29b53f0e50e95ec6b *berraco/busqueda.py
6ca34cbd5caf5dcd4444e665c375268fa3cdc248af40203a03a279336c5f3511 *berraco/examen.py
bdb2037c12e8e1f9416866d93e2b7248b1f9b41da966e433d7d6788f3a9235c9 *berraco/simular.py
```

## Resultado del examen (se corrió una vez)
Ventaja de +1,14 puntos al año, IC 95 % [−0,54; +2,84]. **No cumple el criterio de
victoria.** Detalle en `resultados/examen.json`.

## Nota sobre el nombre
El proyecto se llamaba Berraco y su código estaba en `berraco/`. Las huellas de arriba
corresponden al código original, disponible en el commit `6c04d8c`. El cambio de nombre
no alteró los cálculos.
