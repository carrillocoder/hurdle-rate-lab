import unittest
import numpy as np
from berraco.seguimiento import informe, nuevas


class Seguimiento(unittest.TestCase):
    S = {"JAPON": (np.array([20260101, 20260201, 20260301]), np.array([20260131, 20260228, 20260331]),
                   np.array([.01, .02, .03]), np.array([.0, .01, .05]))}

    def test_solo_bloques_posteriores_y_sin_duplicar(self):
        n = nuevas([], self.S, 20260115, "x", "h")
        self.assertEqual([r["inicio"] for r in n], [20260201, 20260301])
        self.assertEqual(nuevas(n, self.S, 20260115, "x", "h"), [])
        self.assertEqual(len(nuevas(n[:1], self.S, 20260115, "x", "h")), 1)

    def test_informe_vacio_y_con_filas(self):
        h = {"EEUU": 1, "JAPON": 2}
        self.assertIn("sin datos aún", informe([], "a", "b", h))
        self.assertIn("| 2 |", informe(nuevas([], self.S, 20260115, "x", "h"), "a", "b", h))


if __name__ == "__main__":
    unittest.main()
