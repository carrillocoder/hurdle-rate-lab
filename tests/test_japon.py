import unittest
import numpy as np
from berraco.japon import cartera


class Japon(unittest.TestCase):
    def test_un_activo_sin_costo(self):
        x = np.random.default_rng(0).normal(0, .01, (105, 1))
        np.testing.assert_allclose(cartera(x, ["valor"], 0), x[:, 0])

    def test_costos_y_rebalanceo(self):
        z = np.zeros((252, 2))
        c = np.log1p(cartera(z, ["valor", "impulso"], .002)).sum()
        self.assertAlmostEqual(c, -.002 * (3.5 + 1), places=4)   # interno + compra inicial
        r = np.zeros((42, 2)); r[0, 0] = .10
        a = cartera(r, ["valor", "valor"], 0)
        self.assertAlmostEqual(a[0], .05); self.assertAlmostEqual(a[1:].sum(), 0)


if __name__ == "__main__":
    unittest.main()
