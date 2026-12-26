# Harmonics Impact on Induction Motors (`EE 288` — Standards-Based Analysis)

**Author:** Abdulaziz Mohammed Alfuraydi — B.Sc. Electrical Engineering (Communications & Electronics), Majmaah University (Expected Jan 2027)  
**Standards:** `IEEE Std 519-2022` · `IEC TS 60034-25:2022` · `NEMA MG 1` · `Python (NumPy, Matplotlib)`

![Induction Motor Harmonic Spectrum and NEMA MG 1 Derating](docs/harmonic_derating_curve.png)

---

## 1. Engineering Scope

Standards-based analytical evaluation of how non-sinusoidal supply harmonics affect three-phase induction motors in industrial facilities:

- **Sequence & Torque Mechanics:** Characteristic 5th, 11th, and 17th harmonics generate **negative-sequence** rotating fields opposing rotor motion, while 7th, 13th, and 19th harmonics produce **positive-sequence** fields—creating `6th`-order electromagnetic torque pulsations and mechanical vibration.
- **Thermal Losses:** Skin effect raises stator/rotor conductor AC resistance (`I²R` losses), while higher-frequency flux components increase stator/rotor core eddy-current and hysteresis losses.
- **Compliance & Thermal Derating:** Evaluates Point of Common Coupling (`PCC`) voltage distortion limits per **`IEEE Std 519-2022`** and computes the **Harmonic Voltage Factor (`HVF`)** and permissible output derating factor per **`IEC TS 60034-25:2022`** and **`NEMA MG 1`**.

*Note: This repository provides an analytical standards-based calculator and summary—not a physical laboratory dynamometer test.*

---

## 2. Quick Start

```bash
pip install -r requirements.txt
python scripts/harmonic_derating_calc.py
```
