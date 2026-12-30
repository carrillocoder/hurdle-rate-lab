"""Mercados sintéticos. Cada trayectoria sortea sus propios parámetros."""
import numpy as np
from .motor import DIAS

N = 4


def _base(g, P, bajo=0.1, alto=0.6):
    sharpe = g.uniform(bajo, alto, (P, N))
    sd = g.uniform(0.10, 0.28, (P, N)) / np.sqrt(DIAS)
    rho = g.uniform(0.1, 0.6, P)
    return sharpe / np.sqrt(DIAS), sd, rho


def _ruido(g, P, T, rho):
    a = np.sqrt(rho)[..., None]
    b = np.sqrt(1 - rho)[..., None]
    if a.ndim == 2:
        a, b = a[:, None], b[:, None]
    return a * g.standard_normal((P, T, 1)) + b * g.standard_normal((P, T, N))


def _regimen(g, P, T, sale, entra):
    x = np.zeros((P, T), bool)
    u = g.random((P, T))
    for t in range(1, T):
        x[:, t] = np.where(x[:, t - 1], u[:, t] > sale, u[:, t] < entra)
    return x


def generar(nombre, P, T, semilla):
    g = np.random.default_rng(semilla)
    s, sd, rho = _base(g, P)
    s, sd = s[:, None], sd[:, None]
    if nombre == "calma":
        r = sd * (s + _ruido(g, P, T, rho))
    elif nombre == "colas":
        mezcla = np.sqrt(3 / g.chisquare(3, (P, T, 1))) / np.sqrt(3)
        r = sd * (s + _ruido(g, P, T, rho) * mezcla)
    elif nombre == "rachas":
        h = np.zeros((P, T))
        e = g.standard_normal((P, T)) * 0.5 * np.sqrt(1 - 0.985 ** 2)
        for t in range(1, T):
            h[:, t] = 0.985 * h[:, t - 1] + e[:, t]
        # la media NO sube con la volatilidad: contradice el supuesto del motor
        r = sd * (s + _ruido(g, P, T, rho) * np.exp(h - 0.25)[..., None])
    elif nombre == "osos":
        oso = _regimen(g, P, T, 1 / 200, 1 / 1000)
        z = _ruido(g, P, T, np.where(oso, 0.75, rho[:, None]))
        r = sd * (np.where(oso[..., None], -0.9 / np.sqrt(DIAS), s * 1.4)
                  + z * np.where(oso, 1.8, 0.85)[..., None])
    elif nombre == "cracks":
        r = sd * (s * 1.3 + _ruido(g, P, T, rho))
        salto = g.random((P, T)) < 1 / (8 * DIAS)
        r = r - salto[..., None] * g.uniform(0.10, 0.30, (P, T, N))
    elif nombre == "sin_ventaja":
        r = sd * _ruido(g, P, T, rho)
    elif nombre == "ventaja_muere":
        vivo = np.arange(T) < 12 * DIAS
        r = sd * (np.where(vivo[None, :, None], s * 1.6, -0.1 / np.sqrt(DIAS))
                  + _ruido(g, P, T, rho))
    elif nombre == "generoso":
        r = sd * (s + 0.6 / np.sqrt(DIAS) + _ruido(g, P, T, rho))
    else:
        raise ValueError(nombre)
    return np.maximum(r, -0.95)


MUNDOS = {
    "calma": "Mercado tranquilo",
    "colas": "Días extremos frecuentes",
    "rachas": "Volatilidad por rachas",
    "osos": "Mercados bajistas largos",
    "cracks": "Cracks repentinos",
    "sin_ventaja": "Sin ventaja alguna",
    "ventaja_muere": "Ventaja que se muere",
    "generoso": "Mercado muy generoso",
}
