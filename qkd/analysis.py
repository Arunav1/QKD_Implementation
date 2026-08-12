"""
analysis.py -- research-grade experiments and figures.

Produces the plots that turn the toolkit from a demo into evidence:
  1. BB84 QBER distribution, clean vs. eavesdropped (expect ~0% vs ~25%).
  2. E91 CHSH S value, clean vs. eavesdropped (expect ~2.83 vs <2).
  3. BB84 QBER vs. channel noise, with the security threshold marked.
"""

from __future__ import annotations
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .protocols import run_bb84, run_e91


def experiment_bb84_qber(trials: int = 40, n: int = 400):
    clean = [run_bb84(n=n, eve=False).qber for _ in range(trials)]
    eve = [run_bb84(n=n, eve=True).qber for _ in range(trials)]
    return np.array(clean), np.array(eve)


def experiment_e91_chsh(trials: int = 30, n: int = 1500):
    clean = [run_e91(n=n, eve=False).chsh_s for _ in range(trials)]
    eve = [run_e91(n=n, eve=True).chsh_s for _ in range(trials)]
    return np.array(clean), np.array(eve)


def experiment_noise_sweep(levels=None, n: int = 500, trials: int = 15):
    if levels is None:
        levels = np.linspace(0.0, 0.25, 11)
    means, stds = [], []
    for p in levels:
        q = [run_bb84(n=n, eve=False, noise=float(p)).qber for _ in range(trials)]
        means.append(np.mean(q))
        stds.append(np.std(q))
    return np.array(levels), np.array(means), np.array(stds)


def make_figures(path: str = "qkd_results.png"):
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.6))

    # 1) BB84 QBER
    clean, eve = experiment_bb84_qber()
    axes[0].hist(clean * 100, bins=12, alpha=0.75, label="No Eve", color="#2a9d8f")
    axes[0].hist(eve * 100, bins=12, alpha=0.75, label="Intercept-resend Eve", color="#e76f51")
    axes[0].axvline(25, ls="--", color="#e76f51", lw=1)
    axes[0].axvline(11, ls=":", color="k", lw=1, label="Security threshold 11%")
    axes[0].set_title("BB84 QBER: genuine measurement collapse")
    axes[0].set_xlabel("QBER (%)"); axes[0].set_ylabel("Trials"); axes[0].legend(fontsize=8)

    # 2) E91 CHSH
    cs, es = experiment_e91_chsh()
    axes[1].hist(cs, bins=10, alpha=0.75, label="No Eve", color="#2a9d8f")
    axes[1].hist(es, bins=10, alpha=0.75, label="Eve", color="#e76f51")
    axes[1].axvline(2.0, ls="-", color="k", lw=1.5, label="Classical bound = 2")
    axes[1].axvline(2 * np.sqrt(2), ls="--", color="#264653", lw=1, label="Tsirelson 2.83")
    axes[1].set_title("E91 CHSH S: Bell violation = real entanglement")
    axes[1].set_xlabel("CHSH S value"); axes[1].set_ylabel("Trials"); axes[1].legend(fontsize=8)

    # 3) Noise sweep
    lv, mu, sd = experiment_noise_sweep()
    axes[2].errorbar(lv * 100, mu * 100, yerr=sd * 100, marker="o", color="#264653", capsize=3)
    axes[2].axhline(11, ls=":", color="k", lw=1, label="Security threshold 11%")
    axes[2].set_title("BB84 QBER vs. channel noise")
    axes[2].set_xlabel("Channel bit-flip noise (%)"); axes[2].set_ylabel("Measured QBER (%)")
    axes[2].legend(fontsize=8)

    fig.tight_layout()
    fig.savefig(path, dpi=130)
    return path
