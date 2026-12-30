import unittest
import numpy as np
from berraco.corto_plazo import evaluar, pesos, residuos


class CortoPlazo(unittest.TestCase):
    def test_sin_futuro_y_neutral(self):
        g = np.random.default_rng(0)
        r = g.normal(0, .01, (700, 6)); y = r.copy(); i = 600
        y[i:] = g.normal(0, .05, y[i:].shape)
        for rez in (0, 1):
            a, b = (pesos(residuos(x, 1), 5, rez, -1) for x in (r, y))
            np.testing.assert_allclose(a[:i + 1 + rez], b[:i + 1 + rez])
            np.testing.assert_allclose(a[300:].sum(1), 0, atol=1e-9)
            np.testing.assert_allclose(np.abs(a[300:]).sum(1), 1)

    def test_detecta_rebote_plantado(self):
        g = np.random.default_rng(1)
        e = g.normal(0, .01, (3000, 6)); r = e.copy(); r[1:] -= .3 * e[:-1]
        b, _ = evaluar(r, pesos(residuos(r, 1), 1, 0, -1))
        self.assertGreater(b[300:].mean() / b[300:].std() * 252 ** .5, 2)


if __name__ == "__main__":
    unittest.main()
