"""Backtest mes a mes sin mirar el futuro, y las estrategias rivales.

Los pesos que no dependen del capital se resuelven para todos los meses en un
solo lote. El piso de caída sí depende del capital y se aplica en `backtest`.
"""
from types import SimpleNamespace
import numpy as np
from .motor import Config, DIAS, freno_colas, freno_piso, kelly, momentos, objetivo

MES = 21
VENTANA = 5 * DIAS
COSTO = 0.0010            # por unidad de rotación
PRESTAMO = 0.015 / DIAS   # sobrecosto diario de lo apalancado
VIDA_MEDIA = 42


def preparar(r):
    """Momentos conocidos al inicio de cada mes operable. Formas (P,M,...)."""
    P, T, N = r.shape
    dec = 0.5 ** (1 / VIDA_MEDIA)
    pesos = dec ** np.arange(MES - 1, -1, -1) * (1 - dec)
    S = np.einsum("pti,ptj->pij", r[:, :DIAS], r[:, :DIAS]) / DIAS
    mu, cov, rec = [], [], []
    for m in range(T // MES):
        i = m * MES
        if i >= VENTANA:
            a, b = momentos(r[:, i - VENTANA:i])
            mu.append(a), cov.append(b), rec.append(S)
        b = r[:, i:i + MES]
        S = S * dec ** MES + np.einsum("t,pti,ptj->pij", pesos, b, b)
    return SimpleNamespace(mu=np.stack(mu, 1), cov=np.stack(cov, 1), rec=np.stack(rec, 1))


def _plano(x):
    return x.reshape(-1, *x.shape[2:])


def pesos_kelly(d, f, con_vol=False):
    """Kelly fraccional con medias y covarianzas muestrales."""
    mu, cov = _plano(d.mu), _plano(d.cov)
    if con_vol:
        v0 = np.einsum("pii->pi", cov)
        g = np.sqrt((0.7 * np.einsum("pii->pi", _plano(d.rec)) + 0.3 * v0) / v0)
        mu, cov = mu * g, cov * g[:, :, None] * g[:, None]
    return kelly(mu, cov, 2.0, f).reshape(d.mu.shape)


def pesos_iguales(d, expo=1.0):
    """1/N con exposición total fija."""
    return np.full(d.mu.shape, expo / d.mu.shape[2])


def pesos_berraco(r, d, cfg=Config()):
    """Capas 1 a 3. La 4 (piso) se activa con `backtest(..., caida_max)`."""
    P, M, N = d.mu.shape
    w, det = objetivo(_plano(d.mu), _plano(d.cov), _plano(d.rec), VENTANA / DIAS, cfg)
    w = w.reshape(P, M, N)
    if cfg.colas:
        det = {k: det[k].reshape(P, M, N) for k in ("sd", "sd_hoy", "mu_hoy")}
        frenos = []
        for m in range(M):
            i = VENTANA + m * MES
            frenos.append(freno_colas(w[:, m], r[:, i - VENTANA:i], d.mu[:, m],
                                      {k: v[:, m] for k, v in det.items()}, cfg))
        w = w * np.stack(frenos, 1)[..., None]
    return w


def backtest(r, pesos, caida_max=None):
    """r: (P,T,N) retornos en exceso; pesos: (P,M,N) fijados al inicio de cada mes."""
    P, M, N = pesos.shape
    cap, pico, caida = np.ones(P), np.ones(P), np.zeros(P)
    w = np.zeros((P, N))
    serie, expo, diario = [cap.copy()], [], []
    for m in range(M):
        i = VENTANA + m * MES
        nuevo = pesos[:, m]
        if caida_max is not None:
            nuevo = nuevo * freno_piso(cap / pico, caida_max)[:, None]
        antes = cap
        cap = cap * (1 - COSTO * np.abs(nuevo - w).sum(1))
        w = nuevo
        bruto = w.sum(1)
        x = np.einsum("ptn,pn->pt", r[:, i:i + MES], w)
        x -= PRESTAMO * np.maximum(bruto - 1, 0)[:, None]
        camino = cap[:, None] * np.cumprod(np.maximum(1 + x, 1e-6), 1)
        picos = np.maximum(np.maximum.accumulate(camino, 1), pico[:, None])
        caida = np.maximum(caida, (1 - camino / picos).max(1))
        diario.append(camino / np.concatenate([antes[:, None], camino[:, :-1]], 1) - 1)
        cap, pico = camino[:, -1], picos[:, -1]
        serie.append(cap.copy())
        expo.append(bruto)
    return {"serie": np.array(serie).T, "crec": np.log(cap) / (M * MES / DIAS),
            "caida": caida, "expo": np.mean(expo, 0), "diario": np.concatenate(diario, 1)}
