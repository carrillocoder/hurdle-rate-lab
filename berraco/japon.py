"""Examen de Japón. Reglas en docs/PROTOCOLO_JAPON.md."""
import argparse, json
import numpy as np
from .indice import bootstrap
from .motor import DIAS
from .real import leer_french, medidas
from .simular import MES

COSTO = 0.002
ROTACION = {"valor": 1.0, "impulso": 6.0}     # compras + ventas internas por año
ESTRATEGIAS = {
    "principal": [("valor", "BIG HiBM"), ("impulso", "BIG HiPRIOR")],
    "solo baratas grandes": [("valor", "BIG HiBM")],
    "solo ganadoras grandes": [("impulso", "BIG HiPRIOR")],
    "baratas y ganadoras pequeñas": [("valor", "SMALL HiBM"), ("impulso", "SMALL HiPRIOR")],
    "solo baratas pequeñas": [("valor", "SMALL HiBM")],
}


def cartera(R, tipos, costo=COSTO):
    """R (T,K) retornos totales; pesos iguales cada MES días y deriva entre medio."""
    T, K = R.shape
    R = R - costo * np.array([ROTACION[t] for t in tipos]) / DIAS
    out = np.empty(T)
    v = np.zeros(K)
    for i in range(0, T, MES):
        cobro = costo * np.abs(v - 1 / K).sum()
        c = np.cumprod(1 + R[i:i + MES], 0) / K
        nivel = c.sum(1)
        out[i:i + MES] = nivel / np.r_[1, nivel[:-1]] - 1
        out[i] = (1 + out[i]) * (1 - cobro) - 1
        v = c[-1] / nivel[-1]
    return out


def alinear(valor, impulso, factores):
    tablas = [leer_french(x) for x in (valor, impulso, factores)]
    f = tablas[0][0]
    for t in tablas[1:]:
        f = np.intersect1d(f, t[0])
    v, m, y = [x[np.searchsorted(ff, f)] for ff, _, x in tablas]
    cv, cm, cy = [c for _, c, _ in tablas]
    ok = ~(np.isnan(v).any(1) | np.isnan(m).any(1) | np.isnan(y).any(1))
    T = ok.sum() // MES * MES
    f, v, m, y = f[ok][:T], v[ok][:T], m[ok][:T], y[ok][:T]
    rf = y[:, cy.index("RF")]
    series = {("valor", c): v[:, i] for i, c in enumerate(cv)}
    series |= {("impulso", c): m[:, i] for i, c in enumerate(cm)}
    return f, series, y[:, cy.index("Mkt-RF")] + rf, rf


def main():
    ap = argparse.ArgumentParser()
    for n in ("valor", "impulso", "factores"):
        ap.add_argument("--" + n, required=True)
    ap.add_argument("--formato", action="store_true", help="solo revisa columnas y fechas")
    a = ap.parse_args()
    f, s, mkt, rf = alinear(a.valor, a.impulso, a.factores)
    if a.formato:
        print(f[0], f[-1], len(f), sorted(s))
        return
    lm = np.log1p(mkt)
    anual = lambda x: float(x.mean() * DIAS)
    arma = lambda k, c=COSTO: cartera(np.column_stack([s[x] for x in ESTRATEGIAS[k]]),
                                      [x[0] for x in ESTRATEGIAS[k]], c)
    def fila(x):
        q = medidas(x)
        q["sharpe"] = float((x - rf).mean() / (x - rf).std() * np.sqrt(DIAS))
        q["riqueza"] = float(np.exp(np.log1p(x).sum()))
        return q
    res = {"desde": int(f[0]), "hasta": int(f[-1]), "mercado": fila(mkt), "estrategias": {}}
    for k in ESTRATEGIAS:
        x = arma(k)
        d = np.log1p(x) - lm
        bs = bootstrap(d.reshape(-1, MES).sum(1)[None])[0]
        res["estrategias"][k] = fila(x) | {
            "ventaja": anual(d), "ic": [float(z) for z in np.quantile(bs, [.025, .975])],
            "decadas": {str(b): anual(d[(f // 10000 >= b) & (f // 10000 < b + 10)])
                        for b in range(1990, 2030, 10)},
            "costos": {str(c): anual(np.log1p(arma(k, c)) - lm) for c in (0, .001, .002, .004)}}
    p = res["estrategias"]["principal"]
    res["victoria"] = p["ic"][0] > 0
    n = np.arange(MES - 1, len(f), MES)
    res["serie"] = {"fecha": f[n].tolist(),
                    "principal": np.exp(np.cumsum(np.log1p(arma("principal"))))[n].round(4).tolist(),
                    "mercado": np.exp(np.cumsum(lm))[n].round(4).tolist()}
    json.dump(res, open("resultados/japon.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"JAPÓN {res['desde']} a {res['hasta']}")
    for k, q in [("mercado", res["mercado"]), *res["estrategias"].items()]:
        e = f" ventaja {q['ventaja']*100:.2f} [{q['ic'][0]*100:.2f}, {q['ic'][1]*100:.2f}]" if "ic" in q else ""
        print(f"{k:30} crec {q['crec']*100:.2f} vol {q['vol']*100:.1f} sharpe {q['sharpe']:.2f} caída {q['caida']*100:.0f} x{q['riqueza']:.2f}{e}")
    print("décadas", p["decadas"], "\ncostos", p["costos"], "\nvictoria", res["victoria"])


if __name__ == "__main__":
    main()
