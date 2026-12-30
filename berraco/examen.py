"""Examen único: el campeón elegido hasta 1989 contra el índice desde 1990."""
import argparse, json
import numpy as np
from . import simular
from .busqueda import CORTE, REJILLA, cargar, correr, elegir, pesos_rejilla
from .indice import bootstrap
from .motor import DIAS
from .real import medidas
from .simular import MES, VENTANA


def preparar_campeon(f, ind, idx, modo="decil"):
    W = pesos_rejilla(ind, idx)
    M = W.shape[1]
    ini = f[VENTANA + np.arange(M) * MES]
    fin = f[VENTANA + np.arange(1, M + 1) * MES - 1]
    sel, pru = fin < CORTE, ini >= CORTE
    base = np.zeros((1, M, W.shape[2])); base[..., -1] = 1
    di = correr(ind, idx, base)[0]
    cual, w, _, _ = elegir(ind, idx, W, correr(ind, idx, W), di, sel, modo)
    return cual, w, di, sel, pru, ini


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--industrias", required=True)
    ap.add_argument("--factores", required=True)
    ap.add_argument("--salida", default="resultados/examen.json")
    a = ap.parse_args()
    f, cols, ind, idx = cargar(a.industrias, a.factores, hasta=99999999)
    cual, w, di, sel, pru, ini = preparar_campeon(f, ind, idx)
    dia = correr(ind, idx, w)[0]
    lg = lambda x: np.log1p(x).sum(1)
    dif = lg(dia) - lg(di)
    bs = bootstrap(dif[pru][None])[0]
    ic = [float(x) for x in np.quantile(bs, [.025, .975])]
    A, B = medidas(dia[pru].ravel()), medidas(di[pru].ravel())
    x, y = di[pru].ravel(), dia[pru].ravel()
    beta = np.cov(x, y)[0, 1] / x.var(ddof=1)
    e = y - y.mean() - beta * (x - x.mean())
    alfa = y.mean() - beta * x.mean()
    res = {"desde": int(ini[pru][0]), "hasta": int(f[VENTANA + len(ini) * MES - 1]),
           "campeon": [REJILLA[q] for q in cual], "exposicion": float(w[0, pru].sum(1).mean()),
           "berraco": A, "indice": B, "ventaja": float(dif[pru].mean() * DIAS / MES), "ic": ic,
           "victoria": ic[0] > 0, "beta": float(beta), "alfa": float(alfa * DIAS),
           "t_alfa": float(alfa / (e.std() / np.sqrt(len(e)))), "decadas": {}, "costos": {}}
    anio = ini // 10000
    for d in range(1990, 2030, 10):
        m = pru & (anio >= d) & (anio < d + 10)
        if m.any():
            res["decadas"][d] = [float(dif[m].mean() * DIAS / MES),
                                 medidas(dia[m].ravel())["sharpe"], medidas(di[m].ravel())["sharpe"]]
    original = simular.COSTO
    for c in (0.0, 0.001, 0.002, 0.003):
        simular.COSTO = c
        res["costos"][c] = float((lg(correr(ind, idx, w)[0]) - lg(di))[pru].mean() * DIAS / MES)
    simular.COSTO = original
    res["serie"] = {"mes": ini[pru].tolist(), "berraco": np.exp(np.cumsum(lg(dia)[pru])).round(4).tolist(),
                    "indice": np.exp(np.cumsum(lg(di)[pru])).round(4).tolist()}
    json.dump(res, open(a.salida, "w", encoding="utf-8"), indent=1, default=int)
    print(f"EXAMEN {res['desde']} a {res['hasta']}  exposición media {res['exposicion']:.2f}")
    for n, q in (("campeón", A), ("índice", B)):
        print(f"{n:8} crec {q['crec']*100:.2f}%  vol {q['vol']*100:.1f}%  sharpe {q['sharpe']:.2f}  caída {q['caida']*100:.0f}%")
    print(f"VENTAJA {res['ventaja']*100:.2f} pp/año  IC95 [{ic[0]*100:.2f}, {ic[1]*100:.2f}]  victoria: {res['victoria']}")
    print(f"beta {beta:.2f}  alfa {res['alfa']*100:.2f} pp  t {res['t_alfa']:.2f}")
    print("décadas", {k: [round(v[0]*100, 2), round(v[1], 2), round(v[2], 2)] for k, v in res["decadas"].items()})
    print("costos", {k: round(v * 100, 2) for k, v in res["costos"].items()})


if __name__ == "__main__":
    main()
