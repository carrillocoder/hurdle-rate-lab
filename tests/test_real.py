import os, tempfile, unittest, zipfile
import numpy as np
from berraco.real import cargar, comparar, correr


class Real(unittest.TestCase):
    def test_lee_solo_la_primera_tabla(self):
        ind = "Nota\n\n  Average Value Weighted Returns -- Daily\n,NoDur,Durbl\n" \
              "19260701, 0.10, -0.20\n19260702, 1.00, 2.00\n\n  Equal Weighted\n,NoDur,Durbl\n19260701, 9, 9\n"
        fac = "Nota\n\n,Mkt-RF,SMB,HML,RF\n19260701,0,0,0,0.01\n19260702,0,0,0,0.02\n\nCopyright\n"
        with tempfile.TemporaryDirectory() as t:
            rutas = []
            for n, s in (("a", ind), ("b", fac)):
                p = os.path.join(t, n + ".zip")
                with zipfile.ZipFile(p, "w") as z:
                    z.writestr(n + ".csv", s)
                rutas.append(p)
            f, c, r = cargar(*rutas)
        self.assertEqual(c, ["NoDur", "Durbl"])
        np.testing.assert_allclose(r, [[.0009, -.0021], [.0098, .0198]])

    def test_comparar(self):
        g = np.random.default_rng(0)
        d = correr(g.normal(.0004, .01, (252 * 12, 10)))
        d["berraco"] = d["k0.25"]                      # idéntico a un rival: ventaja 0
        self.assertAlmostEqual(comparar(d, B=20)["k"]["ventaja"], 0, places=12)
        d["berraco"] = d["k0.25"] + 1e-4               # 2,5 pp/año extra
        self.assertAlmostEqual(comparar(d, B=20)["k"]["ventaja"], .0252, places=3)


if __name__ == "__main__":
    unittest.main()
