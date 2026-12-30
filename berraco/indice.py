"""Examen contra el índice de EE. UU. (el S&P 500 o el mercado total de French).

El campeón y su apalancamiento se escogen SOLO con datos hasta 1989. De 1990 en
adelante se juzga una vez. Reglas completas en PROTOCOLO.md.

python -m berraco.indice --industrias datos/A.zip --factores datos/B.zip [--sp500 datos/sp.csv]
"""
import argparse, csv, json
import numpy as np
from .motor import Config, DIAS, freno_piso, proyectar
from .real import leer_french, medidas
from .simular import (MES, VENTANA, backtest, pesos_berraco, pesos_kelly, preparar)

CORTE = 19900101
NOMBRES = {
    "indice": "Índice (comprar y mantener)",
    "80_20": "80 % índice, 20 % efectivo",
    "nucleo": "80 % índice, 20 % Berraco",
    "medio_kelly": "Medio Kelly por industrias",
    "berraco": "Berraco",
    "tendencia": "Tendencia de 10 meses",
    "vol": "Índice con volatilidad controlada",
    "impulso": "Impulso: 3 mejores industrias",
    "min_var": "Mínima varianza",
    "paridad": "Paridad de riesgo (1/volatilidad)",
    "uno_n": "1/N por industrias",
    "comite": "Comité: promedio de 5 métodos",
}
COMITE = ["nucleo", "tendencia", "vol", "impulso", "min_var"]


def min_varianza(cov, iters=300):
    """Mínima varianza, w >= 0 y suma 1, con covarianza encogida 20 % a su diagonal."""
    n = cov.shape[1]
    H = 0.8 * cov + 0.2 * cov * np.eye(n)
    # la restricción de suma se impone restando una constante grande al objetivo
    premio = 2 * np.einsum("pii->p", H)[:, None]
    paso = 1 / np.linalg.eigvalsh(H)[:, -1][:, None]
    w = np.full(cov.shape[:2], 1 / n)
    for _ in range(iters):
        w = proyectar(w + paso * (premio - np.einsum("pij,pj->pi", H, w)), 1.0)
    return w


def todos_los_pesos(ind, idx):
    """Pesos (M, N+1) por estrategia; la última columna es el índice."""
    T, N = ind.shape
    r = ind[None]
    d = preparar(r)
    M = d.mu.shape[1]
    vacio = lambda: np.zeros((M, N + 1))
    def con(industrias=None, indice=0.0):
        w = vacio()
        if industrias is not None:
            w[:, :N] = industrias
        w[:, N] = indice
        return w
    ini = VENTANA + np.arange(M) * MES
    lg_i, lg_m = np.log1p(ind), np.log1p(idx)
    nivel = np.concatenate([[0], np.cumsum(lg_m)])
    # tendencia: nivel de hoy contra el promedio de los 10 cierres mensuales previos
    media = np.array([np.exp(nivel[i - MES * np.arange(10)]).mean() for i in ini])
    sube = np.exp(nivel[ini]) > media
    vol_c = np.array([idx[i - MES:i].std() for i in ini])
    vol_l = np.array([idx[i - VENTANA:i].std() for i in ini])
    # impulso: retorno de 12 meses sin contar el último
    imp = np.stack([lg_i[i - 12 * MES:i - MES].sum(0) for i in ini])
    top = (np.argsort(np.argsort(-imp, 1), 1) < 3) / 3
    inv = 1 / np.sqrt(np.einsum("mii->mi", d.cov[0]))
    w = {
        "indice": con(indice=1.0),
        "80_20": con(indice=0.8),
        "medio_kelly": con(pesos_kelly(d, 0.5)[0]),
        "berraco": con(_con_piso(r, pesos_berraco(r, d))),
        "tendencia": con(indice=sube.astype(float)),
        "vol": con(indice=np.minimum(vol_l / vol_c, 1.5)),
        "impulso": con(top),
        "min_var": con(min_varianza(d.cov[0])),
        "paridad": con(inv / inv.sum(1, keepdims=True)),
        "uno_n": con(np.full((M, N), 1 / N)),
    }
    w["nucleo"] = 0.8 * w["indice"] + 0.2 * w["berraco"]
    w["comite"] = np.mean([w[k] for k in COMITE], 0)
    return {k: w[k] for k in NOMBRES}


def _con_piso(r, w):
    """Aplica el piso de caída siguiendo el capital propio de Berraco."""
    serie = backtest(r, w, Config().caida_max)["serie"][0][:-1]
    razon = serie / np.maximum.accumulate(serie)
    return w[0] * freno_piso(razon, Config().caida_max)[:, None]


def diarios(ind, idx, pesos, escala=1.0):
    r = np.column_stack([ind, idx])[None]
    return backtest(r, (pesos * escala)[None])["diario"][0]


def bootstrap(dif, bloque=12, B=4000, semilla=1):
    """IC 95 % del promedio anual de diferencias log mensuales. dif: (K, M)."""
    K, M = dif.shape
    g = np.random.default_rng(semilla)
    i0 = g.integers(0, M, (B, -(-M // bloque)))
    idx = ((i0[..., None] + np.arange(bloque)) % M).reshape(B, -1)[:, :M]
    return dif[:, idx].mean(2) * DIAS / MES


def examen(fechas, ind, idx, corte=CORTE):
    T = len(ind) // MES * MES
    ind, idx = ind[:T], idx[:T]
    pesos = todos_los_pesos(ind, idx)
    M = len(pesos["indice"])
    ini = fechas[VENTANA + np.arange(M) * MES]
    # el mes que cruza el corte se descarta de la selección y del examen
    fin = fechas[VENTANA + np.arange(1, M + 1) * MES - 1]
    seleccion, prueba = fin < corte, ini >= corte
    dia = {k: diarios(ind, idx, w).reshape(M, MES) for k, w in pesos.items()}
    sel = {k: medidas(v[seleccion].ravel()) for k, v in dia.items()}
    campeon = max((k for k in dia if k != "indice"), key=lambda k: sel[k]["sharpe"])
    bruto = pesos[campeon][seleccion].sum(1).max()
    escala = min(sel["indice"]["vol"] / sel[campeon]["vol"], 2.0 / bruto)
    dia["campeon"] = diarios(ind, idx, pesos[campeon], escala).reshape(M, MES)
    claves = [k for k in dia if k != "indice"]
    lg = {k: np.log1p(v[prueba]).sum(1) for k, v in dia.items()}
    dif = np.stack([lg[k] - lg["indice"] for k in claves])
    bs = bootstrap(dif)
    punto = dif.mean(1) * DIAS / MES
    # máximo entre métodos: corrige por haber mirado muchos a la vez
    met = [i for i, k in enumerate(claves) if k != "campeon"]
    se = bs.std(1) + 1e-12
    maxt = ((bs[met] - punto[met, None]) / se[met, None]).max(0)
    res = {"campeon": campeon, "escala": float(escala),
           "examen_desde": int(ini[prueba][0]), "examen_hasta": int(fin[-1]),
           "seleccion": sel, "examen": {}}
    res["examen"]["indice"] = medidas(dia["indice"][prueba].ravel())
    for i, k in enumerate(claves):
        q = medidas(dia[k][prueba].ravel())
        q["ventaja"] = float(punto[i])
        q["ic"] = [float(x) for x in np.quantile(bs[i], [.025, .975])]
        if k != "campeon":
            q["p_ajustado"] = float((maxt >= punto[i] / se[i]).mean())
        res["examen"][k] = q
    res["victoria"] = bool(res["examen"]["campeon"]["ic"][0] > 0)
    return res


def leer_sp500(ruta, fechas, rf):
    """CSV con fecha y nivel del índice CON dividendos; devuelve retorno en exceso."""
    with open(ruta, encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(f))
    col = next(c for c in ("Adj Close", "Close", "close", "nivel") if c in filas[0])
    cf = next(c for c in ("Date", "date", "fecha") if c in filas[0])
    nivel = {int(x[cf][:10].replace("-", "")): float(x[col].replace(",", ""))
             for x in filas if x[col] not in ("", "null")}
    v = np.array([nivel.get(int(f), np.nan) for f in fechas])
    out = np.full(len(v), np.nan)
    out[1:] = v[1:] / v[:-1] - 1
    return out - rf


def imprimir(r):
    e = r["examen"]
    print(f"Campeón escogido antes de 1990: {NOMBRES[r['campeon']]} (x{r['escala']:.2f})")
    print(f"Examen: {r['examen_desde']} a {r['examen_hasta']}")
    print(f"{'estrategia':38}{'crec':>7}{'vol':>7}{'sharpe':>8}{'caída':>7}{'ventaja':>9}  IC95")
    for k, q in e.items():
        extra = f"{q['ventaja']*100:9.2f}  [{q['ic'][0]*100:.2f}, {q['ic'][1]*100:.2f}]" if "ic" in q else ""
        print(f"{NOMBRES.get(k, 'CAMPEÓN a la volatilidad del índice'):38}{q['crec']*100:7.2f}"
              f"{q['vol']*100:7.1f}{q['sharpe']:8.2f}{q['caida']*100:7.0f}{extra}")
    print("VEREDICTO:", "le gana al índice" if r["victoria"] else "NO queda demostrado que le gane al índice")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--industrias", required=True)
    ap.add_argument("--factores", required=True)
    ap.add_argument("--sp500", help="CSV del S&P 500 con dividendos (^SP500TR)")
    ap.add_argument("--salida", default="resultados/indice.json")
    a = ap.parse_args()
    f1, _, x = leer_french(a.industrias)
    f2, c, y = leer_french(a.factores)
    f, i, j = np.intersect1d(f1, f2, return_indices=True)
    rf, mkt = y[j][:, c.index("RF")], y[j][:, c.index("Mkt-RF")]
    ind = x[i] - rf[:, None]
    res = examen(f, ind, mkt)
    imprimir(res)
    if a.sp500:
        sp = leer_sp500(a.sp500, f, rf)
        ok = ~np.isnan(sp)
        res["sp500"] = {"dias": int(ok.sum()), "desde": int(f[ok][0]),
                        "correlacion": float(np.corrcoef(sp[ok], mkt[ok])[0, 1]),
                        "dif_crec": float((np.log1p(sp[ok]) - np.log1p(mkt[ok])).mean() * DIAS)}
        # mismas señales y campeón; solo cambia el rival y lo invertido en el índice
        res["contra_sp500"] = examen(f, ind, np.where(ok, sp, mkt))
        print("\nCon el S&P 500 real:", res["sp500"])
        imprimir(res["contra_sp500"])
    json.dump(res, open(a.salida, "w", encoding="utf-8"), indent=1)


if __name__ == "__main__":
    main()
