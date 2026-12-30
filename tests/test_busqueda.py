import unittest
import numpy as np
from berraco.busqueda import pesos_rejilla
from berraco.examen import preparar_campeon
from berraco.placebo import fechas
from berraco.simular import MES, VENTANA


class Busqueda(unittest.TestCase):
    def test_un_dia_de_rezago(self):
        g = np.random.default_rng(3)
        x = g.normal(.0003, .01, (VENTANA + 12 * MES, 6))
        y, k = x.copy(), 5
        i = VENTANA + k * MES - 1                      # ni siquiera el último día
        y[i:] = g.normal(0, .05, y[i:].shape)
        a, b = pesos_rejilla(x, x.mean(1)), pesos_rejilla(y, y.mean(1))
        np.testing.assert_allclose(a[:, :k + 1], b[:, :k + 1], atol=1e-10)
        self.assertFalse(np.allclose(a[:, k + 2:], b[:, k + 2:]))

    def test_campeon_ignora_datos_desde_1990(self):
        g = np.random.default_rng(4)
        T = 252 * 12 // MES * MES
        f = fechas(T) + 540000                         # 1981 a 1992
        x = g.normal(.0003, .01, (T, 5))
        y = x.copy()
        y[f >= 19900101] = g.normal(-.002, .03, y[f >= 19900101].shape)
        a, b = preparar_campeon(f, x, x.mean(1)), preparar_campeon(f, y, y.mean(1))
        np.testing.assert_array_equal(a[0], b[0])
        np.testing.assert_allclose(a[1][:, a[3]], b[1][:, a[3]])


if __name__ == "__main__":
    unittest.main()
