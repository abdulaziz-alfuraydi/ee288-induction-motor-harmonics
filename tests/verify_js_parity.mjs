import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import vm from "node:vm";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, "..");
const htmlPath = path.join(repoRoot, "index.html");
const html = fs.readFileSync(htmlPath, "utf8");

// 1. Validate complete inline <script> syntax (catches any JS parse error in index.html)
const scriptMatch = html.match(/<script>([\s\S]*?)<\/script>/);
assert.ok(scriptMatch, "Inline <script> block not found in index.html");
const inlineScript = scriptMatch[1];
new vm.Script(inlineScript, { filename: "index.html:inline-script" });

// 2. Verify 3-phase sequence formula in index.html has NO double-h squaring bug
assert.ok(
  inlineScript.includes("Math.sin(item.n * (theta - twoPi3))") &&
  inlineScript.includes("Math.sin(item.n * (theta + twoPi3))"),
  "3-phase sequence formula must compute sin(h*(theta -/+ 2*pi/3)) without squaring h"
);
// Mathematical sequence rotation check: at theta=0, h=5 -> -10*pi/3 == +2*pi/3 (Neg Seq); h=7 -> -14*pi/3 == -2*pi/3 (Pos Seq)
const twoPi3 = (2 * Math.PI) / 3;
assert.ok(Math.abs(Math.sin(5 * (0 - twoPi3)) - Math.sin(+twoPi3)) < 1e-12, "h=5 must be negative sequence (+120 deg)");
assert.ok(Math.abs(Math.sin(7 * (0 - twoPi3)) - Math.sin(-twoPi3)) < 1e-12, "h=7 must be positive sequence (-120 deg)");

// 3. Extract and execute the exact PURE_MATH_CORE block from index.html
const startMarker = "// === PURE_MATH_CORE_START ===";
const endMarker = "// === PURE_MATH_CORE_END ===";
const sIdx = html.indexOf(startMarker);
const eIdx = html.indexOf(endMarker);
assert.ok(sIdx !== -1 && eIdx > sIdx, "PURE_MATH_CORE markers missing in index.html");
const coreSrc =
  html.slice(sIdx, eIdx) +
  "\n;({ HVF_REF, DF_REF, PRESETS, computeThdPercent, computeHvf, nemaDeratingFactor, apply12PulseMitigation, evaluateSpectrum });";

const core = vm.runInNewContext(coreSrc, {}, { filename: "index.html:PURE_MATH_CORE" });

// 4. Independent Golden Reference Values (catches any shared JS+Python regression!)
const GOLDEN = {
  clean:  { thd: 4.81559965,  hvf: 0.01927393, df: 1.000000, worstPeak: Math.SQRT2 * 1.101 },
  heavy:  { thd: 12.84484332, hvf: 0.05165400, df: 0.945038, worstPeak: Math.SQRT2 * 1.267 },
  severe: { thd: 19.96872555, hvf: 0.07897921, df: 0.854083, worstPeak: Math.SQRT2 * 1.425 },
  ideal:  { thd: 0.00000000,  hvf: 0.00000000, df: 1.000000, worstPeak: Math.SQRT2 * 1.000 },
};

// 5. Query Python reference engine across all 4 presets + out-of-range case
const pyCode = `
import json, sys, numpy as np
sys.path.insert(0, r"${path.join(repoRoot, "scripts").replace(/\\/g, "\\\\")}")
from harmonic_derating_calc import compute_thd_percent, compute_hvf, nema_mg1_derating_factor

cases = {
  "clean":  {5: 0.035, 7: 0.025, 11: 0.015, 13: 0.012, 17: 0.008, 19: 0.006},
  "heavy":  {5: 0.095, 7: 0.065, 11: 0.040, 13: 0.032, 17: 0.020, 19: 0.015},
  "severe": {5: 0.140, 7: 0.105, 11: 0.070, 13: 0.050, 17: 0.035, 19: 0.025},
  "ideal":  {5: 0.000, 7: 0.000, 11: 0.000, 13: 0.000, 17: 0.000, 19: 0.000},
  "oor":    {5: 0.250, 7: 0.200, 11: 0.120, 13: 0.100, 17: 0.060, 19: 0.050},
}
out = {}
for k, spec in cases.items():
    h = compute_hvf(spec)
    df_val = float(nema_mg1_derating_factor(np.array([h]))[0])
    out[k] = {
        "thd": compute_thd_percent(spec),
        "hvf": h,
        "df": None if np.isnan(df_val) else df_val,
    }
print(json.dumps(out))
`;

function runPython(code) {
  const candidates = [];
  if (process.env.PYTHON) candidates.push(process.env.PYTHON);
  candidates.push(...(process.platform === "win32" ? ["py", "python", "python3"] : ["python3", "python"]));
  for (const bin of candidates) {
    try {
      return execFileSync(bin, ["-c", code], { encoding: "utf8" });
    } catch {
      // try next candidate
    }
  }
  throw new Error("Could not locate Python interpreter for parity verification.");
}

const pyRef = JSON.parse(runPython(pyCode));

// 6. Assert < 1e-6 parity between JS, Python, AND independent Golden Values + button labels
for (const key of ["clean", "heavy", "severe", "ideal"]) {
  const preset = core.PRESETS[key];
  const jsRes = core.evaluateSpectrum(preset.vals, "LV", 100);
  const g = GOLDEN[key];

  assert.ok(Math.abs(jsRes.thdPct - pyRef[key].thd) < 1e-6, `JS/PY THD mismatch on ${key}`);
  assert.ok(Math.abs(jsRes.hvf - pyRef[key].hvf) < 1e-6, `JS/PY HVF mismatch on ${key}`);
  assert.ok(Math.abs(jsRes.df - pyRef[key].df) < 1e-6, `JS/PY DF mismatch on ${key}`);

  assert.ok(Math.abs(jsRes.thdPct - g.thd) < 1e-5, `Golden THD mismatch on ${key}: ${jsRes.thdPct}`);
  assert.ok(Math.abs(jsRes.hvf - g.hvf) < 1e-6, `Golden HVF mismatch on ${key}: ${jsRes.hvf}`);
  assert.ok(Math.abs(jsRes.df - g.df) < 1e-5, `Golden DF mismatch on ${key}: ${jsRes.df}`);

  // Verify analytical worst-case constructive peak at theta = pi/2 matches Golden bound
  let peakAtPi2 = Math.SQRT2;
  for (const [nStr, pct] of Object.entries(preset.vals)) {
    const n = Number(nStr);
    const peakSign = (n % 4 === 1) ? 1 : -1;
    peakAtPi2 += peakSign * Math.SQRT2 * (pct / 100) * Math.sin((n * Math.PI) / 2);
  }
  assert.ok(Math.abs(peakAtPi2 - g.worstPeak) < 1e-6, `Worst-case peak mismatch on ${key}: ${peakAtPi2} vs ${g.worstPeak}`);

  // Confirm preset button label matches computed THD
  const btnRegex = new RegExp(`id="${preset.btn}"[^>]*>([^<]+)<`);
  const m = html.match(btnRegex);
  assert.ok(m, `Preset button ${preset.btn} missing`);
  assert.ok(m[1].includes(`${jsRes.thdPct.toFixed(2)}%`), `Button label "${m[1]}" != ${jsRes.thdPct.toFixed(2)}%`);
}

// 7. Verify exact out-of-range guard parity between JS (null) and Python (None/NaN) above HVF = 0.12
assert.equal(core.nemaDeratingFactor(0.12), 0.68);
assert.equal(core.nemaDeratingFactor(0.1201), null);
assert.equal(pyRef.oor.df, null, "Python backend must also return NaN/null above HVF = 0.12");
const oorRes = core.evaluateSpectrum({ 5: 25, 7: 20, 11: 12, 13: 10, 17: 6, 19: 5 }, "LV", 100);
assert.equal(oorRes.outOfRange, true);
assert.equal(oorRes.df, null);
assert.equal(oorRes.deratedKw, null);

// 8. Verify negative harmonic rejection & 12-pulse honest PASS/FAIL behavior (no false PASS on severe!)
assert.throws(() => core.computeHvf({ 5: -0.05 }), { name: "RangeError", message: /Negative harmonic/ });
assert.throws(() => core.computeThdPercent({ 5: -0.05 }), { name: "RangeError", message: /Negative harmonic/ });

const mitSevere = core.evaluateSpectrum(core.apply12PulseMitigation(core.PRESETS.severe.vals), "LV", 100);
assert.ok(Math.abs(mitSevere.thdPct - 9.017) < 0.01, `Expected 12-pulse severe THD ~9.017%, got ${mitSevere.thdPct}`);
assert.ok(Math.abs(mitSevere.hvf - 0.027636) < 1e-5, `Expected 12-pulse severe HVF ~0.027636, got ${mitSevere.hvf}`);
assert.equal(mitSevere.ieeePass, false, "12-pulse severe (9.02% THD, h11=7%) MUST remain FAIL on LV!");

const mitHeavy = core.evaluateSpectrum(core.apply12PulseMitigation(core.PRESETS.heavy.vals), "LV", 100);
assert.equal(mitHeavy.ieeePass, true, "12-pulse distorted bus (5.39% THD, h11=4%) truthfully passes LV snapshot");

console.log(
  "JS_VS_PYTHON_AND_GOLDEN_PASS: 4 presets + Golden Values + 3-phase sequence + Worst-Case Peak (1.557 / 2.015 pu) + HVF>0.12 NaN/null + honest 12-pulse FAIL/PASS verified (< 1e-6)."
);
