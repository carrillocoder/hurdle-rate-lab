# Hurdle Rate Lab

[![Pruebas](https://github.com/carrillocoder/hurdle-rate-lab/actions/workflows/pruebas.yml/badge.svg)](https://github.com/carrillocoder/hurdle-rate-lab/actions/workflows/pruebas.yml)

Laboratorio en Python para poner a prueba estrategias de inversión contra el mercado,
con datos reales desde 1926, reglas escritas antes de cada examen y costos incluidos. El
*hurdle rate* es el retorno mínimo que una inversión debe superar; aquí la vara es el mercado.

| Examen | Ventaja anual sobre el mercado | IC 95 % | Peor caída (mercado) |
|---|---|---|---|
| **Global, 1926-2026** | **+1,60 puntos** | **[+0,62; +2,59]** | EE. UU.: 85 % (84 %) |
| EE. UU., 1990-2026 | +1,14 puntos | [−0,54; +2,84] | 46 % (59 %) |
| Japón, 1990-2026 | +1,00 punto | [−0,76; +2,74] | 54 % (60 %) |

**Estado: la regla de acciones grandes baratas y ganadoras le gana al mercado en el
backtest global.** Son 100 años de EE. UU. y 36 de Europa y Asia-Pacífico, con reglas y
código fijados antes. En los últimos 20 años la ventaja baja a +0,31 y **no es
concluyente** [−1,53; +2,18]. Los exámenes de EE. UU. (otra estrategia) y Japón por
separado tampoco lo son.

- [Resultado global](docs/RESULTADO_GLOBAL.md): cifras por región, costos y límites.
- [Marco teórico](docs/MARCO_TEORICO.md): métodos, evidencia a favor y en contra.
- [Protocolo](PROTOCOLO.md): reglas del examen, escritas antes de ver los datos.
- [¿Se puede copiar a Jim Simons?](docs/SIMONS.md): correlaciones y corto plazo, con costos.
- [Frente a Graham y Buffett](docs/COMPARACION_BUFFETT_GRAHAM.md): en qué se parece y en qué no.
- [Protocolo global](docs/PROTOCOLO_GLOBAL.md): reglas de la prueba, escritas antes de los datos.
- [Seguimiento sin plata real](seguimiento/README.md): reglas congeladas el 29 de
  diciembre de 2026, revisadas cada mes por GitHub Actions.

## Examen con datos reales (1990 a octubre de 2026)

| | Campeón | Mercado de EE. UU. |
|---|---|---|
| Crecimiento anual sobre el efectivo | 9,00 % | 7,85 % |
| Volatilidad | 18,6 % | 18,0 % |
| Sharpe | 0,58 | 0,53 |
| Peor caída | 46 % | 59 % |

- **Qué es el campeón:** el promedio del mejor 10 % de 576 variantes, escogido solo
  con datos hasta 1989. Mezcla el índice con industrias de baja volatilidad o con
  impulso, y usa una exposición media de 1,22 (deuda).
- **Ventaja por década:** +1,07 en los 90, +2,90 en los 2000, +2,22 en los 2010 y
  **−2,95 desde 2020**.
- **Costos:** con 0,30 % por rotación, la ventaja baja a 0,56 puntos.
- **Rival:** es el mercado total de French, no el S&P 500 exacto. Falta confirmarlo.
- No se incluyen impuestos.

Este examen ya se gastó. Cualquier ajuste posterior con estos mismos datos es
exploratorio y necesita datos nuevos para contar como prueba.

### Nuestro primer motor falló con datos reales
A igual volatilidad, entre 1930 y 2026 creció 1,82 puntos al año **menos** que Kelly
fraccional (IC 95 % [−4,11; 0,41]) y 2,75 menos que 1/N. Contra el índice desde
1990 quedó 4,88 puntos por debajo. El campeón de arriba **no** usa ese motor.
Las ventajas de la sección siguiente solo aparecieron en simulación.

De los otros métodos, el mejor desde 1990 fue comprar las 3 industrias con mejor
racha: +1,97 puntos, p ajustado de 0,33. Es descriptivo, no una prueba.

## Examen en Japón (noviembre de 1990 a octubre de 2026)

Mitad acciones grandes baratas y mitad grandes ganadoras: 4,23 % anual frente a
3,23 % del mercado japonés, en dólares. Ventaja de +1,00 punto, IC 95 %
[−0,76; +2,74]: **tampoco es victoria**. Peor caída de 54 % frente a 60 %. Con el
doble de costos, la ventaja baja a 0,26. Reglas en
[docs/PROTOCOLO_JAPON.md](docs/PROTOCOLO_JAPON.md).

## Resultados simulados

Ventaja del primer motor en puntos de crecimiento anual, a igual caída severa
(percentil 95), con intervalo del 95 %. Son 400 trayectorias de 20 años por
mercado, con semillas que no se usaron para diseñar el modelo.

| Mercado | Contra Kelly fraccional | Contra 1/N |
|---|---|---|
| Tranquilo | **+0,65** [0,18; 1,03] | −0,97 [−1,38; −0,38] |
| Días extremos frecuentes | −0,40 [−0,86; 0,16] | −1,21 [−1,72; −0,56] |
| Volatilidad por rachas | +0,51 [−0,08; 0,82] | +0,16 [−0,50; 0,63] |
| Bajistas largos | **+0,96** [0,41; 1,33] | **+2,10** [1,50; 2,55] |
| Cracks repentinos | −0,55 [−1,05; −0,17] | −0,97 [−1,51; −0,62] |
| Sin ventaja alguna | −0,43 [−0,60; −0,27] | −1,00 [−1,15; −0,85] |
| Ventaja que se muere | **+0,59** [0,13; 0,96] | **+1,85** [1,33; 2,35] |
| Muy generoso | **+3,88** [2,85; 5,14] | **+2,61** [0,79; 3,82] |

Contra Kelly fraccional gana en 4, empata en 2 y pierde en 2. Contra 1/N gana en
3, empata en 1 y pierde en 4. Los mercados los diseñamos nosotros, así que esto
muestra dónde ayuda el método, no cuánto rendiría en la vida real.

El modelo tuvo una versión previa que perdía en desarrollo. Se cambió una vez el
supuesto inicial sobre la ventaja común y luego se congeló.

## Uso

```
pip install -r requirements.txt
python -m unittest
python -m hurdle.torneo --tray 400 --salida resultados/torneo.json
python -m hurdle.placebo --n 100
python -m hurdle.busqueda --industrias datos/10_Industry_Portfolios_daily_CSV.zip --factores datos/F-F_Research_Data_Factors_daily_CSV.zip
python -m hurdle.examen --industrias datos/10_Industry_Portfolios_daily_CSV.zip --factores datos/F-F_Research_Data_Factors_daily_CSV.zip
python -m hurdle.indice --industrias datos/10_Industry_Portfolios_daily_CSV.zip --factores datos/F-F_Research_Data_Factors_daily_CSV.zip --sp500 datos/sp500tr.csv
```

Los datos no vienen en el repositorio. Este comando descarga los cinco ZIP de la
biblioteca de Kenneth French en `datos/` y actualiza el seguimiento:

```
python -m hurdle.mundial --carpeta datos
python -m hurdle.seguimiento --descargar
```

French revisa su historia, así que una descarga posterior puede dar cifras algo
distintas. Las huellas de los archivos usados están en `docs/HASHES.txt`.

`--sp500` es opcional: un CSV con columnas `Date` y `Close` del índice con dividendos.

## Estructura

| Archivo | Contenido |
|---|---|
| `hurdle/motor.py` | Las cuatro capas de decisión |
| `hurdle/simular.py` | Backtest mensual con costos |
| `hurdle/busqueda.py` | Búsqueda de 576 variantes, solo hasta 1989 |
| `hurdle/examen.py` | Examen único desde 1990 |
| `hurdle/indice.py` | Métodos rivales y examen contra el índice |
| `hurdle/corto_plazo.py` | Rebotes y rachas de corto plazo |
| `hurdle/mundial.py` | Prueba global en tres regiones |
| `hurdle/japon.py` | Examen de Japón |
| `hurdle/seguimiento.py` | Seguimiento mensual con reglas congeladas |
| `hurdle/real.py` | Comparación con Kelly fraccional en datos reales |
| `hurdle/torneo.py`, `mundos.py` | Torneo en mercados simulados |
| `hurdle/placebo.py` | Mide si la prueba inventa victorias |

Proyecto de investigación. No es asesoría financiera; un buen backtest no
garantiza resultados futuros.
