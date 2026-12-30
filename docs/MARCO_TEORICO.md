# Marco teórico

Cada método entra con su argumento y con la evidencia en contra.

| Método | Idea | Lo que dice la evidencia |
|---|---|---|
| **Kelly fraccional** | Maximiza el crecimiento logarítmico; apostar una fracción reduce el riesgo | Con probabilidades conocidas, Kelly pleno es óptimo a largo plazo. Con probabilidades estimadas, el error castiga: usar estimaciones muestrales como si fueran ciertas puede rendir muy mal fuera de muestra [1] |
| **1/N** | Repartir por igual, sin estimar nada | La media-varianza muestral necesitaría unos 3000 meses de datos para superarlo, con parámetros de acciones de EE. UU. [2] |
| **80/20 clásico** | 80 % índice, 20 % efectivo | Baja el riesgo. No se espera que rinda más que el índice cuando las acciones rinden más que el efectivo |
| **80/20 núcleo y satélite** | 80 % índice, 20 % método activo | Limita el daño si la parte activa falla; también limita la ganancia |
| **Tendencia (10 meses)** | Salir a efectivo si el índice está bajo su promedio | Reduce el riesgo [3]; fuera de muestra y con costos, la ventaja publicada resulta muy exagerada [4] |
| **Volatilidad controlada** | Menos exposición cuando el mercado está agitado | En 103 estrategias no supera de forma sistemática a la versión sin manejar [5]. Una versión multifactor sí mejora fuera de muestra y neta de costos [6] |
| **Impulso por industrias** | Comprar las industrias que vienen ganando | Efecto documentado en 1999 [7]; otro estudio reporta que deja de funcionar hacia el año 2000 [8] |
| **Mínima varianza y paridad de riesgo** | Usar solo riesgos, que se estiman mejor que los retornos | Suelen mejorar el rendimiento por unidad de riesgo; para superar al índice en plata suelen requerir apalancamiento |
| **Comité** | Promediar métodos distintos | Combinar reglas sofisticadas con 1/N da resultados buenos y consistentes [9] |

## Lo propio de Berraco
Berraco no inventa sus piezas: las combina.
1. **Evidencia:** Bayes jerárquico que separa la ventaja común a todos los
   activos de las diferencias entre ellos, y encoge cada parte por aparte.
2. **Volatilidad:** mezcla de la reciente (EWMA) y la de cinco años.
3. **Colas:** restricción de caída de Busseti, Ryu y Boyd (2016), más un día de
   pánico sintético.
4. **Piso:** menor exposición al alejarse del pico, según Grossman y Zhou (1993).
   Con decisiones mensuales es un freno, no una garantía.

## Qué tan difícil es la meta
En 2025, el 79 % de los fondos activos de acciones grandes de EE. UU. rindió
menos que el S&P 500 [10]. Una victoria exige pruebas fuertes.

## Fuentes
Consultadas en resumen, a través de un buscador; conviene leer los originales
antes de citarlos en una publicación.

1. Kan y Zhou, *Optimal Portfolio Choice with Parameter Uncertainty*: https://www-2.rotman.utoronto.ca/%7ekan/papers/optport.pdf
2. DeMiguel, Garlappi y Uppal, *Optimal versus Naive Diversification*: https://london.edu/faculty-and-research/academic-research/o/optimal-versus-naive-diversification-how-inefficient-is-the-1n-portfolio-strategy-p7805
3. Resumen de Zakamulin (2015) en CXO Advisory: https://www.cxoadvisory.com/technical-trading/market-timing-with-moving-averages-over-the-very-long-run
4. Zakamulin, *Journal of Asset Management*: https://link.springer.com/article/10.1057/jam.2014.25
5. Cederburg, O'Doherty, Wang y Yan (2020): https://www.lehigh.edu/~xuy219/research/COWY.pdf
6. DeMiguel, Martín-Utrera y Uppal (2024): https://lbsresearch.london.edu/id/eprint/3716/
7. Moskowitz y Grinblatt (1999): https://www.nber.org/system/files/working_papers/w7159/w7159.pdf
8. Estudio sobre impulso de factores, 1963-2016: https://rodneywhitecenter.wharton.upenn.edu/wp-content/uploads/2018/03/Juhani.pdf
9. Tu y Zhou (2011): https://guofuzhou.github.io/TZ_JFE_10.pdf
10. SPIVA U.S. Year-End 2025: https://spglobal.com/spdji/en/documents/spiva/spiva-us-year-end-2025.pdf

Busseti, Ryu y Boyd (2016) y Grossman y Zhou (1993) se citan de memoria y no se
verificaron en esta revisión.
