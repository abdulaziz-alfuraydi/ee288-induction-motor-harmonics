# Harmonics Impact on Induction Motors (`EE 288` — Standards-Based Analysis)

[![EE 288 CI](https://github.com/abdulaziz-alfuraydi/ee288-induction-motor-harmonics/actions/workflows/ci.yml/badge.svg)](https://github.com/abdulaziz-alfuraydi/ee288-induction-motor-harmonics/actions/workflows/ci.yml)

**Author:** Abdulaziz Mohammed Alfuraydi — B.Sc. Electrical Engineering (Communications & Electronics), Majmaah University (Expected Jan 2027)  
**Interactive Tool:** [Launch Live Motor Harmonics & NEMA MG 1 Calculator](https://abdulaziz-alfuraydi.github.io/ee288-induction-motor-harmonics/)  
**Standards:** `IEEE Std 519-2022` · `NEMA MG 1 Part 30` · `Python (NumPy, Matplotlib, unittest)`

![Induction Motor Harmonic Spectrum and NEMA MG 1 Derating](docs/harmonic_derating_curve.png)

---

## 1. Engineering Scope

Standards-based analytical evaluation of how non-sinusoidal supply harmonics affect three-phase induction motors in industrial facilities:

- **Sequence & Torque Mechanics:** Characteristic 5th, 11th, and 17th harmonics generate **negative-sequence** rotating fields opposing rotor motion, while 7th, 13th, and 19th harmonics produce **positive-sequence** fields—creating `6th`-order electromagnetic torque pulsations and mechanical vibration.
- **Thermal Losses:** Skin effect raises stator/rotor conductor AC resistance (`I²R` losses), while higher-frequency flux components increase stator/rotor core eddy-current and hysteresis losses.
- **Compliance & Thermal Derating:** Evaluates Point of Common Coupling (`PCC`) line-to-neutral voltage distortion snapshot limits per **`IEEE Std 519-2022 Table 1`** (`LV <= 1 kV`: `8%` THD / `5%` individual; `MV 1–69 kV`: `5%` THD / `3%` individual; customer current `TDD` is separate and not assessed here) and computes the **Partial Harmonic Voltage Factor (`Partial HVF`, odd non-triplen orders `5th–19th`, truncated at `h=19`)** and indicative permissible derating factor for across-the-line (`DOL`) fixed-frequency sinusoidal motors at `40 °C` standard ambient per digitized **`NEMA MG 1 Part 30 Fig. 30-1`** (`4.82%` LV-compliant bus -> `HVF 0.0193`, no derating; `12.84%` distorted bus -> `HVF 0.0517`, `94.5%`; `19.97%` VFD-polluted bus -> `HVF 0.0790`, `85.4%`; `HVF > 0.12` -> `OUT OF RANGE / Consult OEM`). Distinct from **`NEMA MG 1 Part 31`** (PWM inverter-fed motors) and **`IEC 60034-1`** (`n = 2..13`).

*Note: This repository provides an analytical screening calculator and summary—not a physical laboratory dynamometer test or compliance certificate. For formal motor qualification, KSA `50 °C` outdoor ambient installations, or `HVF > 0.12`, confirm continuous thermal rating against the latest `ANSI/NEMA MG 1` edition and the motor OEM datasheet.*

---

## 2. Quick Start & Automated Verification

```bash
pip install -r requirements.txt
python scripts/harmonic_derating_calc.py
python -m unittest discover -s tests -v
node tests/verify_js_parity.mjs
```

- `index.html` — Standalone offline interactive IEEE Std 519-2022 & NEMA MG 1 Part 30 workbench (KSA/SEC voltage classes, `60 Hz / 50 Hz`, `40 °C / 50 °C` context, 12-pulse mitigation comparison, 1-phase flat-top / worst-case peak / true 3-phase L-N waveforms, JSON/CSV export, print-clean stylesheet).
- `tests/test_harmonic_derating.py` & `tests/verify_js_parity.mjs` — Automated Python `unittest` and Node.js runtime JS-vs-Python parity suite (`< 1e-6` tolerance) executed on every push via hardened GitHub Actions (`permissions: contents: read`).
