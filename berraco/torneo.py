"""Torneo: Berraco contra toda la curva de Kelly fraccional, a igual riesgo.

Comparar crecimiento a secas es tramposo: basta arriesgar más. Aquí se busca la
fracción de Kelly con la MISMA caída severa (percentil 95) que Berraco y se
compara el crecimiento mediano en ese punto.
"""
import argparse, json, os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from .motor import Config, DIAS
from .mundos import MUNDOS, generar
from .simular import (MES, VENTANA, backtest, pesos_berraco, pesos_iguales,
                      pesos_kelly, preparar)

FRACS = [0.02, 0.05, 0.1, 0.15, 0.25, 0.35, 0.5, 0.75, 1.0]
EXPOS = [0.1, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0]
FAMILIAS = {"k": FRACS, "kv": FRACS, "n": EXPOS}  # Kelly, Kelly con vol EWMA, 1/N
VARIANTES = {
    "berraco": Config(),
    "sin_evidencia": Config(evidencia=False),
    "sin_vol": Config(vol=False),
    "sin_colas": Config(colas=False),
    "sin_piso": Config(piso=False),
}


def lote(args):
    mundo, P, semilla = args
    T = (VENTANA // MES + 240) * MES
    r = generar(mundo, P, T, semilla)
    d = preparar(r)
    pesos = {f"k{f}": pesos_kelly(d, f) for f in FRACS}
    pesos |= {f"kv{f}": pesos_kelly(d, f, True) for f in FRACS}
    pesos |= {f"n{f}": pesos_iguales(d, f) for f in EXPOS}
    pesos |= {k: pesos_berraco(r, d, c) for k, c in VARIANTES.items() if c.piso}
    pesos["sin_piso"] = pesos["berraco"]
    out = {}
    for k, w in pesos.items():
        c = VARIANTES.get(k)
        b = backtest(r, w, c.caida_max if c and c.piso else None)
        b.pop("diario")
        if k not in ("berraco", "k0.5", "k0.25", "k1.0", "n1.0"):
            b.pop("serie")
        out[k] = b
    return mundo, out


def riesgo(d):
    return np.quantile(d["caida"], 0.95)


def remuestreo(datos, B=1000):
    """Caída p95 y crecimiento mediano por estrategia; fila 0 = muestra original.

    Todas las estrategias usan los mismos sorteos, así la comparación es pareada.
    """
    n = len(datos["berraco"]["crec"])
    idx = np.random.default_rng(1).integers(0, n, (B, n))
    f = lambda x, p: np.concatenate([[np.quantile(x, p)], np.quantile(x[idx], p, axis=1)])
    return {k: (f(v["caida"], 0.95), f(v["crec"], 0.5)) for k, v in datos.items()}


def ventaja(rem, quien, familia):
    """Crecimiento de `quien` menos el de la familia rival con igual caída p95."""
    fs = FAMILIAS[familia]
    xs = np.array([rem[f"{familia}{f}"][0] for f in fs]).T
    ys = np.array([rem[f"{familia}{f}"][1] for f in fs]).T
    cero = np.zeros((len(xs), 1))
    xs = np.maximum.accumulate(np.hstack([cero, xs]), 1)
    ys = np.hstack([cero, ys])
    x, y = rem[quien]
    eq = np.array([np.interp(*z) for z in zip(x, xs, ys)])
    dif = y - eq
    return {"ventaja": float(dif[0]), "crec_rival": float(eq[0]),
            "fraccion": float(np.interp(x[0], xs[0], [0] + fs)),
            "ic": [float(q) for q in np.quantile(dif[1:], [0.025, 0.975])]}


def resumir(args):
    m, d = args
    e = {"nombre": MUNDOS[m], "estrategias": {}, "contra": {}, "series": {}}
    for k, v in d.items():
        e["estrategias"][k] = {
            "crec": float(np.median(v["crec"])), "crec_p5": float(np.quantile(v["crec"], .05)),
            "caida": float(np.median(v["caida"])), "caida95": float(np.quantile(v["caida"], .95)),
            "p_mitad": float((v["caida"] > .5).mean()), "expo": float(v["expo"].mean())}
        if "serie" in v:
            e["series"][k] = [[round(float(z), 4) for z in fila] for fila in
                              np.quantile(v["serie"][:, ::6], [.05, .5, .95], axis=0)]
    rem = remuestreo(d)
    e["contra"] = {f"{k}|{fam}": ventaja(rem, k, fam) for k in VARIANTES for fam in FAMILIAS}
    return m, e


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tray", type=int, default=400, help="trayectorias por mundo")
    ap.add_argument("--semilla", type=int, default=900000)
    ap.add_argument("--procesos", type=int, default=8)
    ap.add_argument("--salida", default="resultados/torneo.json")
    a = ap.parse_args()
    tam = 50
    tareas = [(m, tam, a.semilla + 1000 * i + j) for i, m in enumerate(MUNDOS)
              for j in range(a.tray // tam)]
    partes = {m: [] for m in MUNDOS}
    res = {"trayectorias": a.tray, "semilla": a.semilla, "mundos": {}}
    with ProcessPoolExecutor(a.procesos) as ex:
        for m, o in ex.map(lote, tareas):
            partes[m].append(o)
        juntos = [(m, {k: {q: np.concatenate([p[k][q] for p in ps]) for q in ps[0][k]}
                       for k in ps[0]}) for m, ps in partes.items()]
        res["mundos"] = dict(ex.map(resumir, juntos))
    print("Ventaja de Berraco en pp/año a igual caída severa, con IC 95 %")
    print(f"{'mundo':15}{'crec':>7}{'caida95':>9}{'vs Kelly':>26}{'vs Kelly+vol':>26}{'vs 1/N':>26}")
    for m, e in res["mundos"].items():
        y = e["estrategias"]["berraco"]
        fila = f"{m:15}{y['crec']*100:7.2f}{y['caida95']*100:9.1f}"
        for fam in FAMILIAS:
            x = e["contra"][f"berraco|{fam}"]
            fila += f"{x['ventaja']*100:10.2f} [{x['ic'][0]*100:5.2f}, {x['ic'][1]*100:5.2f}]"
        print(fila)
    with open(a.salida, "w", encoding="utf-8") as f:
        json.dump(res, f)


if __name__ == "__main__":
    main()
