"""Simulation simultanée des coûts de transaction, pour un calendrier continu uniquement."""

from __future__ import annotations

import ctypes as ct
import subprocess
from pathlib import Path

import numpy as np


def compile_kernel(source: Path, build: Path):
    """Compiler localement le seul noyau de simulation. Le chemin build est un répertoire temporaire."""
    library = build / "frais.so"
    subprocess.run(
        ["c++", "-std=c++17", "-O3", "-ffp-contract=off", "-fPIC", "-shared", str(source), "-o", str(library)],
        check=True,
    )
    kernel = ct.CDLL(str(library)).simulate_fees
    arr = np.ctypeslib.ndpointer(dtype=np.float64, flags=("C_CONTIGUOUS", "ALIGNED"))
    kernel.argtypes = [ct.c_size_t] * 3 + [arr] * 4
    kernel.restype = ct.c_int
    return kernel


def fee_sweep(weights, returns, rates, kernel=None):
    """Retourne le rendement net par mois et par tarif. Taux et rendements en décimales."""
    w, y, f = (np.require(a, dtype=np.float64, requirements=["C", "A"]) for a in (weights, returns, rates))
    if w.ndim != 2 or y.shape != w.shape or not w.size or f.ndim != 1 or not f.size or (f < 0).any():
        raise ValueError("Les dimensions ou les frais sont invalides.")
    if not all(np.isfinite(a).all() for a in (w, y, f)):
        raise ValueError("Aucune valeur manquante n’est admise dans la simulation.")
    n, m = w.shape
    net = np.empty((n, len(f)))
    if kernel is not None:
        if kernel(n, m, len(f), w, y, f, net):
            raise ValueError("Capital épuisé ou non fini.")
        return net
    previous = np.zeros((len(f), m))
    advances = w * (1 + y)
    gross = (w * y).sum(axis=1)
    for t in range(n):
        turnover = np.abs(previous - w[t]).sum(axis=1)
        net[t] = gross[t] - f * turnover
        if not np.isfinite(net[t]).all() or np.min(net[t]) <= -1:
            raise ValueError("Capital épuisé ou non fini.")
        previous = advances[t] / (1 + net[t, :, None])
    return net
