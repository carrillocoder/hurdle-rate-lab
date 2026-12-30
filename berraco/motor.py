"""Motor de decisión. Todo opera por lotes: P trayectorias x N activos.

Capas (cada una se puede apagar para medir cuánto aporta):
  1. evidencia: Bayes jerárquico sobre los Sharpe. Encoge lo que puede ser suerte.
  2. vol:       volatilidad reciente (EWMA) mezclada con la de largo plazo.
  3. colas:     restricción E[(1+w.r)^-lam] <= 1 (Busseti, Ryu y Boyd, 2016).
  4. piso:      reduce exposición al acercarse a la caída máxima tolerada
                (Grossman y Zhou, 1993).
"""
from dataclasses import dataclass
import numpy as np

DIAS = 252


@dataclass(frozen=True)
class Config:
    evidencia: bool = True
    vol: bool = True
    colas: bool = True
    piso: bool = True
    apalancamiento: float = 2.0   # tope de la suma de pesos
    prior_media: float = 0.3      # Sharpe anual típico esperado antes de ver datos
    prior_comun: float = 0.4      # incertidumbre a priori sobre ese Sharpe
    prior_propio: float = 0.15    # escala a priori de las diferencias entre activos
    perdida: float = 0.5          # "perder la mitad del capital inicial..."
    prob: float = 0.2             # "...con probabilidad menor a 20 %"
    caida_max: float = 0.5        # caída desde el pico que el piso intenta evitar
    choque_sigmas: float = 10.0   # día de pánico sintético añadido a los escenarios
    choque_anios: float = 10.0    # frecuencia supuesta de ese día

    @property
    def lam(self):
        return np.log(self.prob) / np.log(1 - self.perdida)


def proyectar(w, tope):
    """Proyección euclídea sobre {w >= 0, suma(w) <= tope}."""
    p = np.maximum(w, 0)
    exceso = p.sum(1) > tope
    if exceso.any():
        v = w[exceso]
        u = -np.sort(-v, axis=1)
        k = np.arange(1, v.shape[1] + 1)
        t = (np.cumsum(u, 1) - tope) / k
        rho = (u > t).sum(1) - 1
        p[exceso] = np.maximum(v - t[np.arange(len(v)), rho][:, None], 0)
    return p


def kelly(mu, cov, tope, fraccion=1.0, iters=150):
    """max mu.w - w'cov w/(2*fraccion), con w >= 0 y suma(w) <= tope. FISTA."""
    H = cov / fraccion
    paso = 1 / np.maximum(np.linalg.eigvalsh(H)[:, -1], 1e-12)[:, None]
    w = np.zeros_like(mu)
    y, t = w, 1.0
    for _ in range(iters):
        nuevo = proyectar(y + paso * (mu - np.einsum("pij,pj->pi", H, y)), tope)
        t2 = (1 + np.sqrt(1 + 4 * t * t)) / 2
        y = nuevo + (t - 1) / t2 * (nuevo - w)
        w, t = nuevo, t2
    return w


def _confianza(chi2, gl, escala, anios):
    """E[k | datos], k = tau²/(tau²+1/anios), con tau ~ media-normal(escala).

    chi2 = anios * |s|², y |s|² es la suma de Sharpe² anuales observados.
    """
    tau = np.linspace(0.01, 4, 160) * escala
    a = 1 + anios * tau ** 2
    logp = -0.5 * gl * np.log(a) - 0.5 * chi2[:, None] / a - 0.5 * (tau / escala) ** 2
    p = np.exp(logp - logp.max(1, keepdims=True))
    p /= p.sum(1, keepdims=True)
    return (p * (1 - 1 / a)).sum(1)


def sharpe_creible(s, corr, anios, cfg):
    """Encoge Sharpe anuales observados: parte común y diferencias, por separado."""
    n = s.shape[1]
    inv = np.linalg.inv(corr)
    suma = inv.sum((1, 2))                       # 1'C^-1 1
    comun = np.einsum("pij,pj->p", inv, s) / suma
    resto = s - comun[:, None]
    a = anios * suma * cfg.prior_comun ** 2
    kc = a / (1 + a)                             # normal conjugada
    if n > 1:
        q = np.einsum("pi,pij,pj->p", resto, inv, resto)
        kr = _confianza(anios * q, n - 1, cfg.prior_propio, anios)
    else:
        kr = np.zeros(len(s))
    centro = kc * comun + (1 - kc) * cfg.prior_media
    return centro[:, None] + kr[:, None] * resto, kc, kr


def limitar_colas(w, esc, choque, cfg):
    """Mayor c en [0,1] tal que c*w cumple la restricción de caída."""
    x = np.einsum("ptn,pn->pt", esc, w)
    xc = np.einsum("pn,pn->p", choque, w)
    pc = 1 / (cfg.choque_anios * DIAS)
    lam = cfg.lam

    def cumple(c):
        base = 1 + c[:, None] * x
        bc = 1 + c * xc
        ok = (base.min(1) > 1e-3) & (bc > 1e-3)
        e = (np.exp(-lam * np.log(np.maximum(base, 1e-3)))).mean(1) * (1 - pc)
        return ok & (e + pc * np.maximum(bc, 1e-3) ** -lam <= 1)

    lo, hi = np.zeros(len(w)), np.ones(len(w))
    todo = cumple(hi)
    for _ in range(12):
        m = (lo + hi) / 2
        ok = cumple(m)
        lo, hi = np.where(ok, m, lo), np.where(ok, hi, m)
    return np.where(todo, 1.0, lo)


def momentos(ventana):
    mu = ventana.mean(1)
    c = ventana - mu[:, None]
    return mu, np.einsum("pti,ptj->pij", c, c) / (ventana.shape[1] - 1)


def objetivo(mu, cov, cov_reciente, anios, cfg=Config()):
    """Capas 1 y 2: Kelly pleno sobre las estimaciones creíbles."""
    sd = np.sqrt(np.einsum("pii->pi", cov))
    corr = cov / (sd[:, :, None] * sd[:, None])
    sd_hoy = sd
    if cfg.vol:
        sd_hoy = np.sqrt(0.7 * np.einsum("pii->pi", cov_reciente) + 0.3 * sd ** 2)
    s = mu / sd * np.sqrt(DIAS)
    kc = kr = np.ones(len(mu))
    if cfg.evidencia:
        s, kc, kr = sharpe_creible(s, corr, anios, cfg)
    mu_hoy = s * sd_hoy / np.sqrt(DIAS)
    w = kelly(mu_hoy, corr * sd_hoy[:, :, None] * sd_hoy[:, None], cfg.apalancamiento)
    return w, {"confianza_comun": kc, "confianza_propia": kr, "sharpe": s,
               "sd": sd, "sd_hoy": sd_hoy, "mu_hoy": mu_hoy, "kelly": w}


def freno_colas(w, ventana, mu, d, cfg):
    """Capa 3: historia reescalada a la volatilidad y la media de hoy."""
    esc = (ventana - mu[:, None]) * (d["sd_hoy"] / d["sd"])[:, None] + d["mu_hoy"][:, None]
    return limitar_colas(w, esc, -cfg.choque_sigmas * d["sd_hoy"], cfg)


def freno_piso(razon_pico, caida_max):
    """Capa 4: 1 en el pico histórico, 0 al tocar la caída máxima."""
    a = 1 - caida_max
    return np.clip((1 - a / razon_pico) / (1 - a), 0, 1)


def decidir(ventana, cov_reciente, razon_pico, cfg=Config()):
    """Pesos para el próximo mes, usando solo datos pasados.

    ventana: (P,T,N) retornos diarios en exceso del efectivo.
    cov_reciente: (P,N,N) covarianza diaria EWMA.
    razon_pico: (P,) capital / máximo histórico.
    """
    mu, cov = momentos(ventana)
    w, d = objetivo(mu, cov, cov_reciente, ventana.shape[1] / DIAS, cfg)
    d["freno_colas"] = freno_colas(w, ventana, mu, d, cfg) if cfg.colas else np.ones(len(w))
    d["freno_piso"] = freno_piso(razon_pico, cfg.caida_max) if cfg.piso else np.ones(len(w))
    return w * (d["freno_colas"] * d["freno_piso"])[:, None], d
