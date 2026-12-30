"""Seguimiento sin plata real de las dos estrategias congeladas.

python -m berraco.seguimiento --descargar     baja datos nuevos y actualiza
python -m berraco.seguimiento                 usa los archivos de datos/

Solo cuentan bloques de 21 días que EMPIEZAN después de la congelación. El
registro solo crece: una fila escrita no se recalcula aunque French revise datos.
"""
import argparse, csv, datetime as dt, hashlib, json, math, os, urllib.request
from pathlib import Path
import numpy as np
from .busqueda import REJILLA, cargar, correr, pesos_rejilla
from .examen import preparar_campeon
from .japon import ESTRATEGIAS, alinear, cartera
from .simular import MES, VENTANA

BASE = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
ARCHIVOS = {
    "industrias": "10_Industry_Portfolios_daily_CSV.zip",
    "factores": "F-F_Research_Data_Factors_daily_CSV.zip",
    "jp_valor": "Japan_6_Portfolios_ME_BE-ME_daily_CSV.zip",
    "jp_impulso": "Japan_6_Portfolios_ME_Prior_250_20_daily_CSV.zip",
    "jp_factores": "Japan_3_Factors_Daily_CSV.zip",
}
CAMPOS = ["mercado", "inicio", "fin", "estrategia", "indice", "ventaja_log", "registrado", "huella_datos"]
NOMBRES = {"EEUU": "Estados Unidos", "JAPON": "Japón"}


def descargar(carpeta):
    carpeta.mkdir(exist_ok=True)
    for n in ARCHIVOS.values():
        with urllib.request.urlopen(BASE + n, timeout=60) as r:
            datos = r.read()
        if datos[:2] != b"PK":
            raise ValueError(f"{n}: la respuesta no es un ZIP")
        tmp = carpeta / (n + ".tmp")
        tmp.write_bytes(datos)
        os.replace(tmp, carpeta / n)


def congelar(carpeta, ruta, fecha):
    """Guarda las variantes y escalas elegidas con datos hasta 1989. Una sola vez."""
    if ruta.exists():
        raise SystemExit(f"{ruta} ya existe: las reglas están congeladas.")
    f, _, ind, idx = cargar(carpeta / ARCHIVOS["industrias"], carpeta / ARCHIVOS["factores"], 99999999)
    cual, w, *_ = preparar_campeon(f, ind, idx)
    W = pesos_rejilla(ind, idx)[cual]
    # w = suma de coef * variante: se recuperan los coeficientes exactos
    coef = np.linalg.lstsq(W.reshape(len(cual), -1).T, w.ravel(), rcond=None)[0]
    assert np.allclose(np.tensordot(coef, W, 1), w[0], atol=1e-10)
    ruta.write_text(json.dumps({
        "congelado": fecha,
        "EEUU": [{"variante": list(REJILLA[q]), "coeficiente": float(c)} for q, c in zip(cual, coef)],
        "JAPON": [list(x) for x in ESTRATEGIAS["principal"]]}, indent=1, ensure_ascii=False) + "\n",
        encoding="utf-8", newline="\n")


def bloques(carpeta, reglas):
    """Por mercado: (inicio, fin, log estrategia, log índice) de cada bloque completo."""
    p = {k: carpeta / v for k, v in ARCHIVOS.items()}
    f, _, ind, idx = cargar(p["industrias"], p["factores"], 99999999)
    W = pesos_rejilla(ind, idx)
    w = sum(x["coeficiente"] * W[REJILLA.index(tuple(x["variante"]))] for x in reglas["EEUU"])[None]
    base = np.zeros_like(w); base[..., -1] = 1
    a, b = (np.log1p(correr(ind, idx, q)[0]).sum(1) for q in (w, base))
    i = VENTANA + np.arange(len(a)) * MES
    out = {"EEUU": (f[i], f[i + MES - 1], a, b)}
    f, s, mkt, _ = alinear(p["jp_valor"], p["jp_impulso"], p["jp_factores"])
    partes = [tuple(x) for x in reglas["JAPON"]]
    x = cartera(np.column_stack([s[q] for q in partes]), [q[0] for q in partes])
    a, b = (np.log1p(q).reshape(-1, MES).sum(1) for q in (x, mkt))
    i = np.arange(len(a)) * MES
    out["JAPON"] = (f[i], f[i + MES - 1], a, b)
    return out


def leer(ruta):
    if not ruta.exists():
        return []
    with open(ruta, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def nuevas(filas, series, congelado, hoy, huella):
    """Filas por agregar: posteriores a la congelación y a lo ya registrado."""
    out = []
    for m, (ini, fin, a, b) in series.items():
        ultimo = max([congelado] + [int(x["fin"]) for x in filas if x["mercado"] == m])
        for i, z, p, q in zip(ini, fin, a, b):
            if i > ultimo:
                out.append({"mercado": m, "inicio": int(i), "fin": int(z),
                            "estrategia": f"{math.expm1(p):.6f}", "indice": f"{math.expm1(q):.6f}",
                            "ventaja_log": f"{p - q:.6f}", "registrado": hoy, "huella_datos": huella})
    return out


def informe(filas, congelado, hoy, hasta):
    t = ["# Seguimiento sin plata real", "",
         f"Reglas congeladas el {congelado}. Última revisión: {hoy}. Archivo generado; no editar.", "",
         "| Mercado | Datos hasta | Bloques | Estrategia | Índice | Ventaja acumulada |",
         "|---|---|---|---|---|---|"]
    pct = lambda x: f"{x * 100:+.2f} %".replace(".", ",").replace("-", "−")
    for m, n in NOMBRES.items():
        q = [x for x in filas if x["mercado"] == m]
        a = math.prod(1 + float(x["estrategia"]) for x in q) - 1
        b = math.prod(1 + float(x["indice"]) for x in q) - 1
        cols = (pct(a), pct(b), pct(a - b)) if q else ("sin datos aún",) * 3
        t.append(f"| {n} | {hasta[m]} | {len(q)} | " + " | ".join(cols) + " |")
    t += ["", "- Cada bloque dura 21 días hábiles y empieza después de la congelación.",
          "- EE. UU. se mide sobre el efectivo; Japón, en rendimiento total en dólares.",
          "- French publica con varias semanas de retraso: esto comprueba reglas fijas, no",
          "  registra operaciones que se hayan podido ejecutar ese día.",
          "- Pocos bloques no prueban nada. Con la ventaja y la variación históricas harían",
          "  falta décadas para separar habilidad de suerte.",
          "- No es asesoría ni oferta de inversión.", ""]
    return "\n".join(t)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--descargar", action="store_true")
    ap.add_argument("--congelar", action="store_true")
    ap.add_argument("--datos", type=Path, default=Path("datos"))
    ap.add_argument("--carpeta", type=Path, default=Path("seguimiento"))
    a = ap.parse_args()
    hoy = dt.date.today().isoformat()
    if a.descargar:
        descargar(a.datos)
    reglas_ruta, registro = a.carpeta / "reglas.json", a.carpeta / "registro.csv"
    if a.congelar:
        congelar(a.datos, reglas_ruta, hoy)
    reglas = json.loads(reglas_ruta.read_text(encoding="utf-8"))
    series = bloques(a.datos, reglas)
    huella = hashlib.sha256(b"".join((a.datos / n).read_bytes() for n in ARCHIVOS.values())).hexdigest()[:16]
    filas = leer(registro)
    mas = nuevas(filas, series, int(reglas["congelado"].replace("-", "")), hoy, huella)
    existe = registro.exists()
    with open(registro, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, CAMPOS, lineterminator="\n")
        if not existe:
            w.writeheader()
        w.writerows(mas)
    hasta = {m: int(s[1][-1]) for m, s in series.items()}
    (a.carpeta / "README.md").write_text(informe(filas + mas, reglas["congelado"], hoy, hasta),
                                         encoding="utf-8", newline="\n")
    print(f"{len(mas)} bloques nuevos; {len(filas) + len(mas)} en total; datos hasta {hasta}")


if __name__ == "__main__":
    main()
