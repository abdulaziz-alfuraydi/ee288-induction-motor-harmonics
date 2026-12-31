"""Induction Motor Harmonic Distortion & NEMA MG 1 Derating Calculator.

Standards-based analytical utility referencing:
  - IEEE Std 519-2022 (Voltage THD & individual harmonic limits at Point of Common Coupling)
  - NEMA MG 1 Part 30 (Harmonic Voltage Factor - HVF & induction motor thermal derating)
"""
import math
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def compute_thd_percent(harmonics_pu: dict) -> float:
    """Compute Total Harmonic Distortion (%) relative to fundamental V1 = 1.0 pu."""
    sq_sum = 0.0
    for n, v in harmonics_pu.items():
        if v < 0.0:
            raise ValueError(f"Harmonic magnitude at order h={n} must be non-negative (got {v}).")
        if n >= 2:
            sq_sum += v ** 2
    return 100.0 * math.sqrt(sq_sum)


def compute_hvf(harmonics_pu: dict) -> float:
    """Compute NEMA MG 1 Part 30 Harmonic Voltage Factor: sqrt(sum_{n>=5, odd, non-triplen} V_n^2 / n).

    Note: Distinct from IEC 60034-1 HVF (which evaluates non-triplen orders n = 2..13 including even orders).
    """
    acc = 0.0
    for n, v_pu in harmonics_pu.items():
        if v_pu < 0.0:
            raise ValueError(f"Harmonic magnitude at order h={n} must be non-negative (got {v_pu}).")
        if n >= 5 and (n % 2 == 1) and (n % 3 != 0):
            acc += (v_pu ** 2) / float(n)
    return math.sqrt(acc)


def nema_mg1_derating_factor(hvf: np.ndarray) -> np.ndarray:
    """Digitized piecewise-linear approximation of NEMA MG 1 Part 30 (Fig. 30-1) derating curve vs. HVF.

    Scope: Across-the-line (DOL) fixed-frequency sinusoidal motors at 40 C standard ambient for 0.00 <= HVF <= 0.12.
    Returns NaN for HVF > 0.12 (out of represented NEMA Fig. 30-1 range — consult motor OEM; never extrapolate).
    """
    hvf_ref = np.array([0.00, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.09, 0.10, 0.12])
    df_ref  = np.array([1.00, 1.00, 0.99, 0.97, 0.95, 0.92, 0.89, 0.85, 0.81, 0.77, 0.68])
    return np.interp(hvf, hvf_ref, df_ref, right=np.nan)


def generate_plot(out_png: str) -> None:
    plt.rcParams["pdf.fonttype"] = 42
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.1), layout="constrained")
    fig.patch.set_facecolor("white")

    # Panel A: Illustrative 6-pulse VFD harmonic voltage spectrum
    orders = np.array([5, 7, 11, 13, 17, 19])
    v_pct_clean = np.array([3.5, 2.5, 1.5, 1.2, 0.8, 0.6])   # 4.82% THD (within IEEE 519-2022 LV <= 8% THD / <= 5% indiv.)
    v_pct_heavy = np.array([9.5, 6.5, 4.0, 3.2, 2.0, 1.5])   # 12.84% THD (exceeds IEEE 519 LV & MV limits)
    x = np.arange(len(orders))
    w = 0.36
    ax1.bar(x - w / 2, v_pct_clean, width=w, color="#0072B2", label="LV-Compliant Bus (THD = 4.82%)")
    ax1.bar(x + w / 2, v_pct_heavy, width=w, color="#D55E00", label="Distorted Bus (THD = 12.84%)")
    ax1.axhline(5.0, color="#333333", ls="--", lw=1.2, label="IEEE 519-2022 LV Indiv. Limit (5%, <=1 kV)")
    ax1.axhline(3.0, color="#888888", ls=":", lw=1.2, label="IEEE 519-2022 MV Indiv. Limit (3%, 1–69 kV)")
    ax1.set_xticks(x, [f"h={n}" for n in orders])
    ax1.set_title("A. Characteristic Non-Triplen Harmonics", fontsize=10.5, fontweight="bold")
    ax1.set_xlabel("Harmonic Order (5th/11th/17th: Neg. Seq.; 7th/13th/19th: Pos. Seq.)")
    ax1.set_ylabel("Harmonic Voltage (% of Fundamental)")
    ax1.set_ylim(0, 11.5)
    ax1.grid(True, axis="y", alpha=0.25)
    ax1.legend(fontsize=8.0, loc="upper right")

    # Panel B: NEMA MG 1 Derating Factor vs HVF
    hvf_grid = np.linspace(0.0, 0.12, 200)
    df = nema_mg1_derating_factor(hvf_grid)
    h_clean = compute_hvf(dict(zip(orders.tolist(), (v_pct_clean / 100.0).tolist())))
    h_heavy = compute_hvf(dict(zip(orders.tolist(), (v_pct_heavy / 100.0).tolist())))
    df_clean = float(nema_mg1_derating_factor(np.array([h_clean]))[0])
    df_heavy = float(nema_mg1_derating_factor(np.array([h_heavy]))[0])

    ax2.plot(hvf_grid, df, color="#0072B2", lw=2.2, label="NEMA MG 1 Derating Curve")
    ax2.scatter([h_clean], [df_clean], color="#009E73", s=65, zorder=5, label=f"Compliant Bus (HVF={h_clean:.3f}, DF={df_clean:.2f})")
    ax2.scatter([h_heavy], [df_heavy], color="#D55E00", s=65, marker="s", zorder=5, label=f"Distorted Bus (HVF={h_heavy:.3f}, DF={df_heavy:.2f})")
    ax2.set_title("B. Induction Motor Thermal Derating (NEMA MG 1)", fontsize=10.5, fontweight="bold")
    ax2.set_xlabel("Harmonic Voltage Factor (HVF)")
    ax2.set_ylabel("Permissible Rated Power Derating Factor")
    ax2.set_ylim(0.65, 1.03)
    ax2.grid(True, alpha=0.25)
    ax2.legend(fontsize=8.0, loc="lower left")

    fig.savefig(out_png, dpi=300, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    cases = {
        "Compliant Bus": {5: 0.035, 7: 0.025, 11: 0.015, 13: 0.012, 17: 0.008, 19: 0.006},
        "Distorted Bus": {5: 0.095, 7: 0.065, 11: 0.040, 13: 0.032, 17: 0.020, 19: 0.015},
    }
    print("=== EE 288 Standards-Based Induction Motor Harmonic Derating Check ===")
    for name, spec in cases.items():
        thd = compute_thd_percent(spec)
        hvf = compute_hvf(spec)
        df = float(nema_mg1_derating_factor(np.array([hvf]))[0])
        df_str = "OUT OF RANGE (Consult OEM)" if math.isnan(df) else f"{df:.3f} ({df*100:.1f}% rated load)"
        print(f"  {name:15s}: THD_V = {thd:5.2f}% | HVF = {hvf:.4f} | NEMA MG 1 Derating = {df_str}")

    out_png = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "harmonic_derating_curve.png")
    generate_plot(out_png)
    print(f"  Saved figure   : {out_png}")
