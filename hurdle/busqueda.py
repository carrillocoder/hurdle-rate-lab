"""Búsqueda amplia de estrategias. Aquí SOLO entran datos anteriores a 1990."""
import argparse, itertools, json
import numpy as np
from .motor import DIAS
from .real import leer_french
from .simular import MES, VENTANA, backtest

CORTE = 19900101
SENALES = ["imp3", "imp6", "imp9", "imp12", "multi", "ajustado", "baja_vol", "combo"]
REJILLA = list(itertools.product(
    SENALES, (2, 3, 5), ("igual", "inv_vol"), ("nada", "mercado", "propio"),
    (False, True), (1.0, 0.5)))


def cargar(industrias, factores, hasta=CORTE):
    f1, cols, x = leer_french(industrias)
    f2, c, y = leer_french(factores)
    f, i, j = np.intersect1d(f1, f2, return_indices=True)
    rf, mkt = y[j][:, c.index("RF")], y[j][:, c.index("Mkt-RF")]
    ok = f < hasta
    ind = x[i] - rf[:, None]
    if np.isnan(ind[ok]).any():
        raise ValueError("datos faltantes")
    return f[ok], cols, ind[ok], mkt[ok]


def _rango(x):
    return np.argsort(np.argsort(x, 1), 1) / (x.shape[1] - 1)


def pesos_rejilla(ind, idx):
    """Pesos (K, M, N+1) de toda la rejilla; última columna = índice."""
    N = ind.shape[1]
    M = (len(ind) - VENTANA) // MES
    fin = VENTANA + np.arange(M) * MES - 1            # un día de rezago
    acum = np.vstack([np.zeros(N), np.cumsum(np.log1p(ind), 0)])
    niv = np.concatenate([[0], np.cumsum(np.log1p(idx))])
    imp = {m: acum[fin - MES] - acum[fin - m * MES] for m in (3, 6, 9, 12)}
    sd = np.stack([ind[t - DIAS:t].std(0) for t in fin])
    multi = np.mean([_rango(imp[m]) for m in (3, 6, 12)], 0)
    sen = {**{f"imp{m}": v for m, v in imp.items()}, "multi": multi,
           "ajustado": imp[12] / sd, "baja_vol": -sd, "combo": multi + _rango(-sd)}
    media = np.array([np.exp(niv[t - MES * np.arange(10)]).mean() for t in fin])
    sube = np.exp(niv[fin]) > media
    positivo = acum[fin] > acum[fin - 12 * MES]
    v1 = np.array([idx[t - 2 * MES:t].std() for t in fin])
    v5 = np.array([idx[t - VENTANA + 1:t].std() for t in fin])
    freno = np.minimum(v5 / v1, 1.5)
    out = np.empty((len(REJILLA), M, N + 1))
    for q, (s, k, p, filtro, vol, activo) in enumerate(REJILLA):
        orden = np.argsort(np.argsort(-sen[s], 1, kind="stable"), 1)
        w = (orden < k) * (1 / sd if p == "inv_vol" else 1.0)
        w = w / w.sum(1, keepdims=True)
        if filtro == "propio":
            w = w * positivo
        w = np.column_stack([activo * w, np.full(M, 1 - activo)])
        if filtro == "mercado":
            w = w * sube[:, None]
        if vol:
            w = w * freno[:, None]
        out[q] = w
    return out


def correr(ind, idx, W):
    """Retornos diarios netos (K, M, MES)."""
    r = np.column_stack([ind, idx])[None]
    r = np.broadcast_to(r, (len(W), *r.shape[1:]))
    return backtest(r, W)["diario"].reshape(len(W), W.shape[1], MES)


def escalar(W, dia, dia_idx, tramo):
    """Exposición que iguala la volatilidad del índice en `tramo`, con tope 2."""
    v = dia[:, tramo].reshape(len(dia), -1).std(1)
    bruto = W[:, tramo].sum(2).max(1)
    return np.minimum(dia_idx[tramo].std() / v, 2 / bruto)


def ventaja(dia, dia_idx, tramo):
    d = np.log1p(dia[:, tramo]).sum(2) - np.log1p(dia_idx[tramo]).sum(1)
    e = d.mean(1) * DIAS / MES
    t = d.mean(1) / (d.std(1) + 1e-12) * np.sqrt(d.shape[1])
    return e, t


def elegir(ind, idx, W, dia, dia_idx, tramo, modo):
    """Devuelve (índices elegidos, pesos finales sin escalar por separado)."""
    esc = escalar(W, dia, dia_idx, tramo)
    Ws = W * esc[:, None, None]
    e, t = ventaja(correr(ind, idx, Ws), dia_idx, tramo)
    n = 1 if modo == "mejor" else max(1, len(W) // 10)
    cual = np.argsort(-t)[:n]
    comb = Ws[cual].mean(0)[None]
    esc2 = escalar(comb, correr(ind, idx, comb), dia_idx, tramo)
    return cual, comb * esc2[:, None, None], e, t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--industrias", required=True)
    ap.add_argument("--factores", required=True)
    a = ap.parse_args()
    f, cols, ind, idx = cargar(a.industrias, a.factores)
    W = pesos_rejilla(ind, idx)
    M = W.shape[1]
    ini = f[VENTANA + np.arange(M) * MES] // 10000
    dia = correr(ind, idx, W)
    base = np.zeros((1, M, W.shape[2])); base[..., -1] = 1
    di = correr(ind, idx, base)[0]
    print(f"Datos {f[0]} a {f[-1]}; {len(W)} estrategias, {M} meses operados desde {ini[0]}")
    res = {"validacion": []}
    for corte, hasta in ((1950, 1960), (1960, 1970), (1970, 1980), (1980, 1990)):
        for modo in ("mejor", "decil"):
            sel, pru = ini < corte, (ini >= corte) & (ini < hasta)
            cual, w, e, t = elegir(ind, idx, W, dia, di, sel, modo)
            z = correr(ind, idx, w)
            e2, t2 = ventaja(z, di, pru)
            rv = z[0][pru].std() / di[pru].std()
            res["validacion"].append([corte, modo, float(e2[0]), float(t2[0]), float(rv)])
            print(f"elige <{corte}, prueba {corte}-{hasta-1} {modo:6} dentro {e[cual].mean()*100:5.2f} pp"
                  f" | fuera {e2[0]*100:6.2f} pp  t {t2[0]:5.2f}  vol relativa {rv:.2f}  {REJILLA[cual[0]]}")
    todo = np.ones(M, bool)
    for modo in ("mejor", "decil"):
        cual, w, e, t = elegir(ind, idx, W, dia, di, todo, modo)
        print(f"\nTodo hasta 1989, {modo}: ventaja {e[cual].mean()*100:.2f} pp, t {t[cual].mean():.2f}, exposición media {w.sum(2).mean():.2f}")
        for q in cual[:6]:
            print("  ", REJILLA[q], f"{e[q]*100:.2f} pp t {t[q]:.2f}")
    print("\nVentaja media (pp) por componente, todo hasta 1989:")
    for p, n in enumerate(("señal", "k", "peso", "filtro", "vol", "activo")):
        print(" ", n, {str(v): round(float(e[[g[p] == v for g in REJILLA]].mean() * 100), 2)
                       for v in dict.fromkeys(g[p] for g in REJILLA)})


if __name__ == "__main__":
    main()
