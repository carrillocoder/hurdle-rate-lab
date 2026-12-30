import unittest
import numpy as np
from berraco.indice import diarios, examen, min_varianza, todos_los_pesos
from berraco.placebo import fechas
from berraco.simular import MES, VENTANA


class Indice(unittest.TestCase):
    def setUp(self):
        g = np.random.default_rng(2)
        self.g, self.T = g, 252 * 9 // MES * MES
        self.ind = .0003 + .01 * g.standard_normal((self.T, 1)) + .006 * g.standard_normal((self.T, 5))
        self.idx = self.ind.mean(1)

    def test_ninguna_senal_mira_el_futuro(self):
        k = 20
        corte = VENTANA + k * MES
        i2, m2 = self.ind.copy(), self.idx.copy()
        i2[corte:] = self.g.normal(0, .04, i2[corte:].shape)
        m2[corte:] = i2[corte:].mean(1)
        a, b = todos_los_pesos(self.ind, self.idx), todos_los_pesos(i2, m2)
        for n in a:
            np.testing.assert_allclose(a[n][:k + 1], b[n][:k + 1], atol=1e-12, err_msg=n)

    def test_min_varianza(self):
        C = np.diag([1., 2., 4.])[None] * 1e-4
        np.testing.assert_allclose(min_varianza(C, 3000)[0], np.array([4, 2, 1]) / 7, atol=1e-4)

    def test_indice_replica_el_mercado(self):
        w = todos_los_pesos(self.ind, self.idx)
        d = diarios(self.ind, self.idx, w["indice"])
        np.testing.assert_allclose(d[1:], self.idx[VENTANA + 1:], atol=1e-12)
        self.assertTrue(all((x >= -1e-12).all() and (x.sum(1) <= 2 + 1e-9).all() for x in w.values()))

    def test_campeon_no_depende_del_examen(self):
        T = 252 * 16 // MES * MES
        x = self.g.normal(.0003, .01, (T, 4))
        f, corte = fechas(T), 19370101
        y = x.copy()
        y[f >= corte] = self.g.normal(-.001, .03, y[f >= corte].shape)
        a, b = examen(f, x, x.mean(1), corte), examen(f, y, y.mean(1), corte)
        self.assertEqual((a["campeon"], a["escala"]), (b["campeon"], b["escala"]))
        self.assertGreaterEqual(a["examen_desde"], corte)


if __name__ == "__main__":
    unittest.main()
