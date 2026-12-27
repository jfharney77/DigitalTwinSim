import { useEffect, useState } from "react";
import { ageProfile, fetchAging } from "../api";
import { useLevel } from "../level";
import type { AgingInfo, AgingProfile, AgingResult, ChargeMode } from "../types";

// "Age this pack" (DCI-063): where the battery-health slider's value comes
// from. Every number is the backend's; this panel builds a request and shows
// the answer, and its only effect on the simulator is to set the slider.

const MODE_LABEL: Record<ChargeMode, string> = {
  standard: "Standard",
  express: "ExpressCharge",
  "primarily-ac": "Primarily AC Use",
  adaptive: "Adaptive",
  custom: "Custom",
};

const YEARS = [1, 2, 3, 4, 5];
const TEMPS = [20, 25, 30, 35, 40, 45];

export function AgingPanel({ onHealth }: { onHealth: (pct: number) => void }) {
  const level = useLevel();
  const [info, setInfo] = useState<AgingInfo | null>(null);
  const [presetId, setPresetId] = useState("docked-standard");
  const [mode, setMode] = useState<ChargeMode | null>(null);
  const [hold, setHold] = useState(80);
  const [stop, setStop] = useState(80);
  const [years, setYears] = useState(3);
  const [temp, setTemp] = useState<number | null>(null);
  const [result, setResult] = useState<AgingResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    fetchAging()
      .then(setInfo)
      .catch((e) => setError(String(e)));
  }, [level]);

  if (!info) return error ? <p className="mini age-error">{error}</p> : null;
  const preset = info.presets.find((p) => p.id === presetId) ?? info.presets[0];
  const chosenMode = mode ?? preset.profile.chargeMode;
  const profile: AgingProfile = {
    ...preset.profile,
    chargeMode: chosenMode,
    days: Math.round(years * 365),
    acHoldPct: chosenMode === "primarily-ac" ? (mode ? hold : preset.profile.acHoldPct) : preset.profile.acHoldPct,
    customStopPct: chosenMode === "custom" ? stop : null,
    segments: preset.profile.segments.map((s) => (temp === null ? s : { ...s, tempC: temp })),
  };

  const run = () => {
    setBusy(true);
    setError(null);
    ageProfile(profile)
      .then(setResult)
      .catch((e) => {
        setResult(null);
        setError(e instanceof Error ? e.message : String(e));
      })
      .finally(() => setBusy(false));
  };

  const packTemp = temp ?? preset.profile.segments[0]?.tempC ?? 30;

  return (
    <details className="age-panel">
      <summary>Age this pack…</summary>
      <p className="mini">
        Pick how the laptop is used and charged, and for how long. The model works out how much capacity the
        pack has lost, and the button puts that on the battery-health slider.
      </p>
      <label className="field cfg-row">
        <span className="cfg-label">Use</span>
        <select
          value={preset.id}
          onChange={(e) => {
            setPresetId(e.target.value);
            setMode(null);
            setTemp(null);
            setResult(null);
          }}
        >
          {info.presets.map((p) => (
            <option key={p.id} value={p.id}>{p.name}</option>
          ))}
        </select>
      </label>
      <p className="mini age-summary">{preset.summary}</p>
      <label className="field cfg-row">
        <span className="cfg-label">Charge mode</span>
        <select
          value={chosenMode}
          onChange={(e) => {
            setMode(e.target.value as ChargeMode);
            setResult(null);
          }}
        >
          {info.chargeModes.map((m) => (
            <option key={m} value={m}>{MODE_LABEL[m]}</option>
          ))}
        </select>
      </label>
      {chosenMode === "primarily-ac" && (
        <label className="field cfg-row">
          <span className="cfg-label">Held at ({mode ? hold : preset.profile.acHoldPct}%)</span>
          <input
            type="range" min={50} max={80} step={5}
            value={mode ? hold : preset.profile.acHoldPct}
            onChange={(e) => {
              setMode("primarily-ac");
              setHold(+e.target.value);
              setResult(null);
            }}
          />
        </label>
      )}
      {chosenMode === "custom" && (
        <label className="field cfg-row">
          <span className="cfg-label">Stop charging at ({stop}%)</span>
          <input type="range" min={55} max={100} step={5} value={stop} onChange={(e) => { setStop(+e.target.value); setResult(null); }} />
        </label>
      )}
      <label className="field cfg-row">
        <span className="cfg-label">Pack temperature</span>
        <select value={packTemp} onChange={(e) => { setTemp(+e.target.value); setResult(null); }}>
          {TEMPS.map((t) => (
            <option key={t} value={t}>{t} °C</option>
          ))}
        </select>
      </label>
      <label className="field cfg-row">
        <span className="cfg-label">How long</span>
        <select value={years} onChange={(e) => { setYears(+e.target.value); setResult(null); }}>
          {YEARS.map((y) => (
            <option key={y} value={y}>{y} {y === 1 ? "year" : "years"}</option>
          ))}
        </select>
      </label>
      <div className="btnrow">
        <button className="secondary" onClick={run} disabled={busy}>
          {busy ? "Ageing…" : "Age the pack"}
        </button>
      </div>
      {error && <p className="mini age-error" role="alert">{error}</p>}
      {result && (
        <div className="age-result" aria-live="polite">
          <div className="stat">
            <span>Capacity left</span>
            <span className="age-health">{result.healthPct.toFixed(1)}%</span>
          </div>
          <div className="stat">
            <span>Lost to time (calendar)</span>
            <span>{result.calendarLossPct.toFixed(1)} points</span>
          </div>
          <div className="stat">
            <span>Lost to use (cycles)</span>
            <span>{result.cycleLossPct.toFixed(1)} points</span>
          </div>
          <div className="stat">
            <span>Reaches 80%</span>
            <span>{result.yearsTo80 === null ? "not within 20 years" : `after ${result.yearsTo80.toFixed(1)} years`}</span>
          </div>
          <button className="primary age-apply" onClick={() => onHealth(result.batteryHealthPct)}>
            Set battery health to {result.batteryHealthPct}%
          </button>
          <p className="mini age-model">
            {result.modelLabel}. Estimated constants: compare settings with each other, not with your own laptop.
          </p>
          <details className="mini">
            <summary>What this model leaves out</summary>
            <ul>
              {result.notes.map((n) => (
                <li key={n}>{n}</li>
              ))}
            </ul>
          </details>
        </div>
      )}
    </details>
  );
}
