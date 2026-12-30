"""¿La prueba contra el índice inventa victorias? ¿Detecta una ventaja verdadera?

placebo: todas las industrias rinden lo mismo; nadie puede ganar salvo por suerte.
plantado: las industrias tienen rachas persistentes que el impulso puede cazar.
"""
import argparse, os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from .indice import examen


def fechas(T):
    a = 1927 + np.arange(T) // 252
    return a * 10000 + 101 + np.arange(T) % 252 // 21 * 100 + np.arange(T) % 21


def uno(args):
    tipo, semilla = args
    g = np.random.default_rng(semilla)
    T, N = 252 * 98, 10
    x = (0.07 / 252 + 0.16 / 252 ** .5 * g.standard_normal((T, 1))
         + 0.09 / 252 ** .5 * g.standard_normal((T, N)))
    if tipo == "plantado":
        x += np.repeat(g.choice([-1, 1], (T // 504 + 1, N)), 504, 0)[:T] * 0.10 / 252
    r = examen(fechas(T), x, x.mean(1))
    return tipo, r["victoria"], r["campeon"], r["examen"]["campeon"]["ventaja"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=60)
    a = ap.parse_args()
    with ProcessPoolExecutor(4) as ex:
        out = list(ex.map(uno, [(t, s) for t in ("placebo", "plantado") for s in range(a.n)]))
    for t in ("placebo", "plantado"):
        q = [o for o in out if o[0] == t]
        c = [o[2] for o in q]
        print(f"{t:9} victorias {np.mean([o[1] for o in q])*100:.1f}% de {len(q)}; ventaja media "
              f"{np.mean([o[3] for o in q])*100:.2f} pp; campeones", {k: c.count(k) for k in set(c)})
