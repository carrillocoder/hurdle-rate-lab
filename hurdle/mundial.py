"""Prueba global. Reglas en docs/PROTOCOLO_GLOBAL.md, escritas antes de los datos.

python -m hurdle.mundial --carpeta datos [--formato]
"""
import argparse, json
import numpy as np
from .indice import bootstrap
from .japon import COSTO, ESTRATEGIAS, alinear, cartera

from .real import medidas

REGIONES = {
    "EE. UU.": ("6_Portfolios_2x3_daily_CSV", "6_Portfolios_ME_Prior_12_2_Daily_CSV", "F-F_Research_Data_Factors_daily_CSV"),
    "Europa": ("Europe_6_Portfolios_ME_BE-ME_daily_CSV", "Europe_6_Portfolios_ME_Prior_250_20_daily_CSV", "Europe_3_Factors_Daily_CSV"),
    "Asia-Pacífico": ("Asia_Pacific_ex_Japan_6_Portfolios_ME_BE-ME_daily_CSV", "Asia_Pacific_ex_Japan_6_Portfolios_ME_Prior_250_20_daily_CSV", "Asia_Pacific_ex_Japan_3_Factors_Daily_CSV"),
}
CORRELACION = 0.2


def por_mes(f, d):
    """Suma por mes calendario de una serie diaria de ventajas logarítmicas."""
    meses, i = np.unique(f // 100, return_inverse=True)
    return meses, np.bincount(i, d)


def combinar(series):
    """Une regiones [(meses, d)]; devuelve meses, promedio y peso por información."""
    meses = np.unique(np.concatenate([m for m, _ in series]))
    M = np.full((len(series), len(meses)), np.nan)
    for k, (m, d) in enumerate(series):
        M[k, np.searchsorted(meses, m)] = d
    n = (~np.isnan(M)).sum(0)
    return meses, np.nanmean(M, 0), n / (1 + (n - 1) * CORRELACION)


def resumen(d, w=None, B=10000):
    """Ventaja anual e IC 95 %, con bloques de 12 meses y peso por mes."""
    w = np.ones(len(d)) if w is None else w
    b = bootstrap(np.stack([d * w, w]), B=B)
    q = np.quantile(b[0] / b[1], [.025, .975]) * 12
    return {"ventaja": float((d * w).sum() / w.sum() * 12), "ic": [float(x) for x in q]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--carpeta", default="datos")
    ap.add_argument("--formato", action="store_true", help="solo revisa columnas y fechas")
    a = ap.parse_args()
    datos = {r: alinear(*[f"{a.carpeta}/{x}.zip" for x in z]) for r, z in REGIONES.items()}
    if a.formato:
        for r, (f, s, mkt, rf) in datos.items():
            print(r, f[0], f[-1], len(f), sorted(s))
        return
    patas = ESTRATEGIAS["principal"]
    res, meses, dobles = {"regiones": {}}, [], []
    for r, (f, s, mkt, rf) in datos.items():
        R, tipos = np.column_stack([s[p] for p in patas]), [p[0] for p in patas]
        x, lm = cartera(R, tipos), np.log1p(mkt)
        d = np.log1p(x) - lm
        meses.append(por_mes(f, d))
        dobles.append(por_mes(f, np.log1p(cartera(R, tipos, 2 * COSTO)) - lm))
        m, dm = meses[-1]
        dec = m // 1000 * 10
        res["regiones"][r] = resumen(dm) | {
            "desde": int(f[0]), "hasta": int(f[-1]), "regla": medidas(x), "mercado": medidas(mkt),
            "doble_costo": resumen(dobles[-1][1])["ventaja"],
            "ultimos_20": resumen(dm[-240:]),
            "decadas": {str(z): float(dm[dec == z].mean() * 12) for z in np.unique(dec)}}
    m, d, w = combinar(meses)
    _, d2, _ = combinar(dobles)
    dec = m // 1000 * 10
    res["total"] = resumen(d, w) | {
        "meses": len(m), "doble_costo": resumen(d2, w), "ultimos_20": resumen(d[-240:], w[-240:]),
        "decadas": {str(z): float((d * w)[dec == z].sum() / w[dec == z].sum() * 12) for z in np.unique(dec)}}
    res["victoria"] = res["total"]["ic"][0] > 0
    json.dump(res, open("resultados/global.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    for n, q in [*res["regiones"].items(), ("TOTAL", res["total"])]:
        u = q["ultimos_20"]
        print(f"{n:14} {q['ventaja']*100:+.2f} [{q['ic'][0]*100:+.2f}, {q['ic'][1]*100:+.2f}]  "
              f"últimos 20 años {u['ventaja']*100:+.2f} [{u['ic'][0]*100:+.2f}, {u['ic'][1]*100:+.2f}]")
        print("   décadas", {k: round(v * 100, 2) for k, v in q["decadas"].items()})
        if "regla" in q:
            print("   ", q["desde"], q["hasta"], "regla", q["regla"], "mercado", q["mercado"], "doble costo", round(q["doble_costo"] * 100, 2))
    print("doble costo total", res["total"]["doble_costo"], "\nvictoria", res["victoria"])


if __name__ == "__main__":
    main()
