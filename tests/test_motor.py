import unittest
import numpy as np
from scipy.optimize import minimize
from berraco.motor import Config, decidir, kelly, limitar_colas, proyectar, sharpe_creible
from berraco.mundos import MUNDOS, generar
from berraco.simular import (MES, VENTANA, backtest, pesos_berraco, pesos_kelly,
                             preparar)


class Motor(unittest.TestCase):
    def setUp(self):
        self.g = np.random.default_rng(0)

    def test_kelly_coincide_con_scipy(self):
        for _ in range(8):
            A = self.g.normal(size=(4, 4))
            C = A @ A.T / 4 + np.eye(4) * .3
            mu = self.g.normal(.3, .6, 4)
            w = kelly(mu[None], C[None], 2.0, .5)[0]
            f = lambda x: -(mu @ x - x @ C @ x)
            s = minimize(f, np.full(4, .2), bounds=[(0, None)] * 4,
                         constraints={"type": "ineq", "fun": lambda x: 2 - x.sum()})
            self.assertLess(f(w) - s.fun, 1e-5)

    def test_proyeccion_factible(self):
        p = proyectar(self.g.normal(1, 2, (500, 5)), 2.0)
        self.assertTrue((p >= 0).all() and (p.sum(1) <= 2 + 1e-9).all())

    def test_mas_evidencia_mas_confianza(self):
        s, c = np.full((1, 3), .6), np.eye(3)[None]
        k = [sharpe_creible(s, c, a, Config())[1][0] for a in (1, 5, 50)]
        self.assertTrue(0 < k[0] < k[1] < k[2] < 1)

    def test_restriccion_de_colas_se_cumple(self):
        cfg = Config()
        esc = self.g.normal(.0008, .012, (20, 1260, 4))
        w = np.full((20, 4), .5)
        ch = np.full((20, 4), -.12)
        c = limitar_colas(w, esc, ch, cfg)
        pc = 1 / (cfg.choque_anios * 252)
        x = 1 + c[:, None] * np.einsum("ptn,pn->pt", esc, w)
        e = (x ** -cfg.lam).mean(1) * (1 - pc) + pc * (1 + c * (ch * w).sum(1)) ** -cfg.lam
        self.assertTrue((e <= 1 + 1e-9).all())

    def test_piso_apaga_exposicion(self):
        v = self.g.normal(.001, .01, (1, 1260, 3))
        rec = np.eye(3)[None] * 1e-4
        self.assertGreater(decidir(v, rec, np.ones(1))[0].sum(), 0)
        self.assertEqual(decidir(v, rec, np.full(1, .5))[0].sum(), 0)

    def test_no_mira_el_futuro(self):
        T = (VENTANA // MES + 24) * MES
        r = generar("calma", 5, T, 3)
        r2 = r.copy()
        corte = (VENTANA // MES + 12) * MES
        r2[:, corte:] = self.g.normal(0, .05, r2[:, corte:].shape)
        def correr(x, quien):
            d = preparar(x)
            w = pesos_berraco(x, d) if quien == "berraco" else pesos_kelly(d, .5)
            return backtest(x, w, .5 if quien == "berraco" else None)["serie"]
        for quien in ("berraco", "kelly"):
            a, b = correr(r, quien), correr(r2, quien)
            np.testing.assert_allclose(a[:, :13], b[:, :13])
            self.assertFalse(np.allclose(a[:, 14:], b[:, 14:]))

    def test_lote_igual_a_decidir_mes_a_mes(self):
        T = (VENTANA // MES + 6) * MES
        r = generar("osos", 4, T, 5)
        d = preparar(r)
        w = pesos_berraco(r, d)
        for m in range(6):
            i = VENTANA + m * MES
            v = decidir(r[:, i - VENTANA:i], d.rec[:, m], np.ones(4))[0]
            np.testing.assert_allclose(w[:, m], v, atol=1e-9)

    def test_mundos_finitos_y_reproducibles(self):
        for m in MUNDOS:
            a = generar(m, 3, 600, 1)
            self.assertTrue(np.isfinite(a).all() and (a > -1).all())
            np.testing.assert_array_equal(a, generar(m, 3, 600, 1))


if __name__ == "__main__":
    unittest.main()
