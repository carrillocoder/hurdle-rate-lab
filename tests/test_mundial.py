import unittest
import numpy as np
from hurdle.mundial import combinar, por_mes, resumen


class Mundial(unittest.TestCase):
    def test_meses_y_pesos(self):
        m, d = por_mes(np.array([20000103, 20000104, 20000201]), np.array([1., 2., 4.]))
        self.assertEqual((m.tolist(), d.tolist()), ([200001, 200002], [3., 4.]))
        m, d, w = combinar([(m, d), (np.array([200002]), np.array([2.])), (np.array([200002]), np.array([0.]))])
        np.testing.assert_allclose(d, [3, 2]); np.testing.assert_allclose(w, [1, 3 / 1.4])

    def test_intervalo(self):
        g = np.random.default_rng(0)
        self.assertGreater(resumen(g.normal(.005, .02, 1200))["ic"][0], 0)
        q = resumen(g.normal(0, .02, 1200) - 0)
        self.assertLess(q["ic"][0], q["ic"][1])


if __name__ == "__main__":
    unittest.main()
