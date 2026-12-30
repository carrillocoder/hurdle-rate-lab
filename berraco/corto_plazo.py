"""Idea tipo Simons en versión sencilla: rebotes y rachas de corto plazo.

Cada día se quita a cada industria lo que explican los factores comunes (PCA de
las correlaciones del último año). Con el residuo de los últimos L días se arma
una cartera larga y corta, neutral, de tamaño bruto 1. La variante se escoge con
datos hasta 1989. Desde 1990 es EXPLORATORIO: esos datos ya se usaron.

python -m berraco.corto_plazo --industrias datos/A.zip --factores datos/B.zip
"""
import argparse, itertools, json
import numpy as np
from .busqueda import cargar
from .motor import DIAS

COSTOS = [0, 1, 2, 5, 10]                      # puntos básicos por unidad negociada
REJILLA = list(itertools.product((1, 3), (1, 2, 5, 10, 21), (0, 1), (-1, 1)))
# (factores PCA, días de señal, días de rezago, -1 rebote / +1 racha)


def residuos(r, k, ventana=DIAS, paso=21):
    """Residuo diario frente a k componentes estimados solo con el pasado."""
    out = np.zeros_like(r)
    for i in range(ventana, len(r), paso):
        h = r[i - ventana:i]
        sd = h.std(0)
        _, v = np.linalg.eigh(np.corrcoef(h.T))
        v = v[:, -k:]
        z = r[i:i + paso] / sd
        out[i:i + paso] = z - z @ v @ v.T
    return out


def pesos(res, L, rezago, signo):
    """Pesos para el día t con información hasta el cierre t-1-rezago."""
    acum = np.vstack([np.zeros(res.shape[1]), np.cumsum(res, 0)])
    t = np.arange(len(res))
    fin = np.maximum(t - rezago, 0)
    s = signo * (acum[fin] - acum[np.maximum(fin - L, 0)])
    s = s - s.mean(1, keepdims=True)
    return s / np.maximum(np.abs(s).sum(1, keepdims=True), 1e-12)


def evaluar(r, w):
    bruto = (w * r).sum(1)
    giro = np.abs(np.diff(w, axis=0, prepend=0)).sum(1)
    return bruto, giro


def sharpe(x):
    return float(x.mean() / x.std() * np.sqrt(DIAS))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--industrias", required=True)
    ap.add_argument("--factores", required=True)
    a = ap.parse_args()
    f, _, r, mkt = cargar(a.industrias, a.factores, 99999999)
    antes = (np.arange(len(f)) >= 2 * DIAS) & (f < 19900101)
    desde = f >= 19900101
    res = {k: residuos(r, k) for k in (1, 3)}
    dia = {q: evaluar(r, pesos(res[q[0]], *q[1:])) for q in REJILLA}
    salida = {"mercado_sharpe_desde_1990": sharpe(mkt[desde]), "costos": {}}
    print(f"Mercado desde 1990: Sharpe {sharpe(mkt[desde]):.2f}")
    print(f"{'costo':>6} {'variante elegida <1990':28}{'Sharpe <90':>11}{'Sharpe 90+':>11}{'% anual 90+':>12}{'Sharpe 2010+':>13}{'giro/día':>9}")
    for c in COSTOS:
        neto = {q: b - g * c / 1e4 for q, (b, g) in dia.items()}
        q = max(neto, key=lambda z: sharpe(neto[z][antes]))
        x = neto[q]
        fila = {"variante": q, "sharpe_antes": sharpe(x[antes]), "sharpe_desde": sharpe(x[desde]),
                "anual_desde": float(x[desde].mean() * DIAS), "sharpe_2010": sharpe(x[f >= 20100101]),
                "giro": float(dia[q][1][desde].mean())}
        salida["costos"][c] = fila
        print(f"{c:4}pb {str(q):28}{fila['sharpe_antes']:11.2f}{fila['sharpe_desde']:11.2f}"
              f"{fila['anual_desde']*100:12.2f}{fila['sharpe_2010']:13.2f}{fila['giro']:9.2f}")
    mejor = salida["costos"][0]["variante"]
    b, g = dia[mejor]
    salida["costo_de_equilibrio_pb"] = {n: float(b[m].mean() / g[m].mean() * 1e4)
                                         for n, m in (("antes_1990", antes), ("desde_1990", desde), ("desde_2010", f >= 20100101))}
    print("Costo que anula la ventaja (pb):", {k: round(v, 2) for k, v in salida["costo_de_equilibrio_pb"].items()})
    json.dump(salida, open("resultados/corto_plazo.json", "w", encoding="utf-8"), indent=1)


if __name__ == "__main__":
    main()
