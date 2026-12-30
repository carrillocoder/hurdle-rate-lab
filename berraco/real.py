"""Examen con datos reales: 10 industrias de EE. UU. desde 1926 (Kenneth French).

Protocolo en PROTOCOLO.md, escrito antes de abrir los datos.
Uso: python -m berraco.real --industrias datos/A.zip --factores datos/B.zip
"""
import argparse, io, json, zipfile
import numpy as np
from .motor import Config, DIAS
from .simular import (MES, VENTANA, backtest, pesos_berraco, pesos_iguales,
                      pesos_kelly, preparar)
from .torneo import FAMILIAS

NOMBRES = {"k": "Kelly fraccional", "kv": "Kelly fraccional + vol reciente", "n": "1/N"}


def leer_french(ruta):
    """Primera tabla diaria de un zip de French: (fechas, columnas, retornos)."""
    with zipfile.ZipFile(ruta) as z:
        texto = z.read(z.namelist()[0]).decode("latin-1")
    fechas, filas, cols, previa = [], [], None, None
    for linea in io.StringIO(texto):
        p = [x.strip() for x in linea.split(",")]
        if len(p) > 1 and len(p[0]) == 8 and p[0].isdigit():
            if cols is None:
                cols = previa[1:]
            fechas.append(int(p[0]))
            filas.append([float(x) for x in p[1:len(cols) + 1]])
        elif cols is not None:
            break                       # empieza la segunda tabla
        else:
            previa = p
    x = np.array(filas)
    x[x <= -99] = np.nan
    return np.array(fechas), cols, x / 100


def cargar(industrias, factores):
    f1, cols, x = leer_french(industrias)
    f2, c2, y = leer_french(factores)
    comunes, i, j = np.intersect1d(f1, f2, return_indices=True)
    r = x[i] - y[j][:, [c2.index("RF")]]
    if np.isnan(r).any():
        raise ValueError("Hay datos faltantes; revise el archivo.")
    return comunes, cols, r


def correr(r):
    """Retornos diarios netos de cada estrategia sobre una sola historia."""
    r = r[None, :len(r) // MES * MES]
    d = preparar(r)
    cfg = Config()
    pesos = {"berraco": (pesos_berraco(r, d, cfg), cfg.caida_max)}
    hacer = {"k": lambda f: pesos_kelly(d, f), "kv": lambda f: pesos_kelly(d, f, True),
             "n": lambda f: pesos_iguales(d, f)}
    for fam, fs in FAMILIAS.items():
        pesos |= {f"{fam}{f}": (hacer[fam](f), None) for f in fs}
    return {k: backtest(r, w, c)["diario"][0] for k, (w, c) in pesos.items()}


def medidas(x):
    cap = np.concatenate([[1], np.cumprod(1 + x)])
    return {"crec": float(np.log(cap[-1]) / len(x) * DIAS),
            "vol": float(x.std() * np.sqrt(DIAS)),
            "sharpe": float(x.mean() / x.std() * np.sqrt(DIAS)),
            "caida": float((1 - cap / np.maximum.accumulate(cap)).max())}


def comparar(dia, B=2000, bloque=12, semilla=1):
    """Crecimiento de Berraco menos el de cada familia con igual volatilidad.

    IC por bootstrap pareado de bloques circulares de 12 meses.
    """
    claves = list(dia)
    X = np.stack([dia[k] for k in claves])
    M = X.shape[1] // MES
    X = X[:, :M * MES].reshape(len(claves), M, MES)
    s1, s2, lg = X.sum(2), (X ** 2).sum(2), np.log1p(X).sum(2)
    g = np.random.default_rng(semilla)
    ini = g.integers(0, M, (B, -(-M // bloque)))
    idx = ((ini[..., None] + np.arange(bloque)) % M).reshape(B, -1)[:, :M]
    idx = np.vstack([np.arange(M), idx])
    n = M * MES
    med = lambda a: np.stack([a[:, i].sum(1) for i in idx]) / n
    vol = np.sqrt((med(s2) - med(s1) ** 2) * DIAS)
    crec = med(lg) * DIAS
    out = {}
    for fam, fs in FAMILIAS.items():
        c = [claves.index(f"{fam}{f}") for f in fs]
        dif = []
        for v, q in zip(vol, crec):
            o = np.argsort(v[c])
            dif.append(q[0] - np.interp(v[0], np.r_[0, v[c][o]], np.r_[0, q[c][o]]))
        out[fam] = {"ventaja": float(dif[0]),
                    "ic": [float(z) for z in np.quantile(dif[1:], [.025, .975])]}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--industrias", required=True)
    ap.add_argument("--factores", required=True)
    ap.add_argument("--salida", default="resultados/real.json")
    a = ap.parse_args()
    fechas, cols, r = cargar(a.industrias, a.factores)
    dia = correr(r)
    n = len(dia["berraco"])
    f = fechas[VENTANA:VENTANA + n]
    res = {"desde": int(f[0]), "hasta": int(f[-1]), "industrias": cols,
           "medidas": {k: medidas(v) for k, v in dia.items()}, "total": comparar(dia), "tramos": {}}
    for ini, fin in ((1900, 1960), (1960, 1990), (1990, 2100)):
        m = (f // 10000 >= ini) & (f // 10000 < fin)
        if m.sum() > 5 * DIAS:
            res["tramos"][f"{f[m][0]}-{f[m][-1]}"] = comparar({k: v[m] for k, v in dia.items()})
    json.dump(res, open(a.salida, "w", encoding="utf-8"), indent=1)
    print(f"Periodo operado: {f[0]} a {f[-1]}")
    for k in ("berraco", "k0.25", "k0.5", "k1.0", "n1.0"):
        q = res["medidas"][k]
        print(f"{k:9} crec {q['crec']*100:6.2f}%  vol {q['vol']*100:5.1f}%  sharpe {q['sharpe']:.2f}  caída {q['caida']*100:.0f}%")
    for t, c in [("TOTAL", res["total"]), *res["tramos"].items()]:
        for fam, v in c.items():
            print(f"{t:18} vs {NOMBRES[fam]:32} {v['ventaja']*100:6.2f} pp/año  IC95 [{v['ic'][0]*100:.2f}, {v['ic'][1]*100:.2f}]")


if __name__ == "__main__":
    main()
