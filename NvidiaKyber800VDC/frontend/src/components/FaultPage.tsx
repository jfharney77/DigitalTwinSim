import { useEffect, useState } from "react";
import { fetchFault } from "../api";
import { useLevel } from "../level";
import type { FaultResponse, FaultSample } from "../types";
import { BreakerRace } from "./BreakerRace";

// A short on one rack's 800 V branch (TI-044). Every number here is a field of
// GET /api/fault (backend app/fault.py and app/fault_presets.py); the page
// only chooses among them and draws them. The charts stay dark like the map.

const DEFAULT_DEVICE = "mccb";
const DEFAULT_ROW = "delayed";
const DEFAULT_RIDE = 10;
const DEFAULT_UH = 2;

function deviceFromHash(): string {
  const m = window.location.hash.match(/^#fault\/(sscb|fuse|mccb)$/i);
  return m ? m[1].toLowerCase() : DEFAULT_DEVICE;
}

const fmtT = (s: number): string =>
  s < 1e-3 ? `${+(s * 1e6).toPrecision(3)} µs` : `${+(s * 1e3).toPrecision(3)} ms`;
const fmtA = (a: number): string =>
  a >= 1e3 ? `${(a / 1e3).toFixed(1)} kA` : `${a.toFixed(0)} A`;
const fmtI2t = (v: number): string =>
  v >= 1e6 ? `${(v / 1e6).toFixed(2)} million A²s` : `${Math.round(v).toLocaleString("en-US")} A²s`;
const fmtMs = (ms: number): string => `${ms < 10 ? +ms.toPrecision(2) : Math.round(ms)} ms`;

const UNIT_TEXT: Record<string, string> = { uH: "µH", mOhm: "mΩ", A2s: "A²s", ratio: "" };

const fmtConstant = (value: number, unit: string): string =>
  unit === "s" ? fmtT(value) : `${value.toLocaleString("en-US")} ${UNIT_TEXT[unit] ?? unit}`.trim();

// Device colours: diagram tokens, which stay dark in both themes.
const MARK: Record<string, string> = {
  sscb: "var(--map-focus)",
  fuse: "var(--code-txt)",
  mccb: "var(--core-hot)",
};

const W = 600;
const H = 230;
const PAD_L = 58;
const PAD_R = 12;
const PAD_T = 12;
const PAD_B = 24;
const T_MIN = 2e-7;
const T_MAX = 60e-3;
const T_TICKS = [1e-6, 1e-5, 1e-4, 1e-3, 1e-2];

const x = (t: number) =>
  PAD_L + ((W - PAD_L - PAD_R) * Math.log(t / T_MIN)) / Math.log(T_MAX / T_MIN);

function Plot({
  className,
  title,
  yMax,
  yFmt,
  lines,
  samples,
  children,
}: {
  className: string;
  title: string;
  yMax: number;
  yFmt: (v: number) => string;
  lines: { key: string; label: string; color: string; dashed?: boolean; value: (s: FaultSample) => number }[];
  samples: FaultSample[];
  children?: (y: (v: number) => number) => React.ReactNode;
}) {
  const y = (v: number) => PAD_T + (H - PAD_T - PAD_B) * (1 - v / yMax);
  return (
    <figure className={`swing-chart ${className}`}>
      <figcaption className="swing-chart-title">{title}</figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={title}>
        <rect x={0.5} y={0.5} width={W - 1} height={H - 1} rx={4} fill="var(--die)" stroke="var(--line)" />
        {[0, yMax / 2, yMax].map((v) => (
          <g key={v}>
            <line x1={PAD_L} x2={W - PAD_R} y1={y(v)} y2={y(v)} stroke="var(--line)" />
            <text x={PAD_L - 6} y={y(v) + 3.5} textAnchor="end" fontSize={10} fill="var(--txt-dim)">
              {yFmt(v)}
            </text>
          </g>
        ))}
        {T_TICKS.map((t) => (
          <g key={t}>
            <line x1={x(t)} x2={x(t)} y1={PAD_T} y2={H - PAD_B} stroke="var(--line)" />
            <text x={x(t)} y={H - 7} textAnchor="middle" fontSize={10} fill="var(--txt-dim)">
              {fmtT(t)}
            </text>
          </g>
        ))}
        {lines.map((l) => (
          <polyline
            key={l.key}
            className={`fault-line fault-line-${l.key}`}
            fill="none"
            stroke={l.color}
            strokeWidth={1.8}
            strokeDasharray={l.dashed ? "5 3" : undefined}
            strokeLinejoin="round"
            points={samples
              .filter((p) => l.value(p) <= yMax * 1.02)
              .map((p) => `${x(p.t).toFixed(1)},${y(l.value(p)).toFixed(1)}`)
              .join(" ")}
          />
        ))}
        {children?.(y)}
      </svg>
      <ul className="swing-key">
        {lines.map((l) => (
          <li key={l.key}>
            <span
              className={l.dashed ? "swing-swatch dashed" : "swing-swatch"}
              style={{ ["--swatch" as string]: l.color }}
              aria-hidden="true"
            />
            {l.label}
          </li>
        ))}
      </ul>
    </figure>
  );
}

function Choice<T extends string | number>({
  label,
  value,
  options,
  onChoose,
  className,
}: {
  label: string;
  value: T;
  options: { id: T; text: string }[];
  onChoose: (v: T) => void;
  className: string;
}) {
  return (
    <div className={`swing-presets ${className}`} role="group" aria-label={label}>
      <span className="fault-choice-label">{label}</span>
      {options.map((o) => (
        <button
          key={o.id}
          className={o.id === value ? "active" : ""}
          aria-pressed={o.id === value}
          onClick={() => onChoose(o.id)}
        >
          {o.text}
        </button>
      ))}
    </div>
  );
}

export function FaultPage() {
  const level = useLevel();
  const [device, setDevice] = useState<string>(deviceFromHash);
  const [row, setRow] = useState<string>(DEFAULT_ROW);
  const [ride, setRide] = useState<number>(DEFAULT_RIDE);
  const [uh, setUh] = useState<number>(DEFAULT_UH);
  const [data, setData] = useState<FaultResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    fetchFault(uh)
      .then((d) => {
        if (live) {
          setData(d);
          setError(null);
        }
      })
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [uh, level]);

  const chooseDevice = (id: string) => {
    setDevice(id);
    const want = id === DEFAULT_DEVICE ? "#fault" : `#fault/${id}`;
    if (window.location.hash !== want) window.history.replaceState(null, "", want);
  };

  if (error) return <div className="an-error">Could not load the DC fault: {error}</div>;
  if (!data) return <div className="swing-page mini">Loading the DC fault…</div>;

  const d = data;
  const chosen = d.outcomes.find((o) => o.device === device && o.row === row && o.rideMs === ride);
  const marks = d.devices.map((v) => ({ ...v, color: MARK[v.id] }));
  const ampMax = d.peakAmps * 1.15;
  const rowTrip = d.rowDevices.find((r) => r.id === row);

  return (
    <div className="swing-page fault-page">
      <div className="an-hero">
        <h2>{d.introTitle}</h2>
        <p>{d.intro}</p>
      </div>

      <Choice
        className="fault-devices"
        label="Branch device"
        value={device}
        options={d.devices.map((v) => ({ id: v.id, text: v.label }))}
        onChoose={chooseDevice}
      />
      <Choice
        className="fault-rows"
        label="Row device"
        value={row}
        options={d.rowDevices.map((r) => ({ id: r.id, text: `${r.label}, ${fmtT(r.tripSeconds)}` }))}
        onChoose={setRow}
      />
      <Choice
        className="fault-inductance"
        label="Loop inductance"
        value={uh}
        options={d.inductanceChoicesUh.map((v) => ({ id: v, text: `${v} µH` }))}
        onChoose={setUh}
      />
      <Choice
        className="fault-ride"
        label="Rack hold-up"
        value={ride}
        options={d.rideChoicesMs.map((v) => ({ id: v, text: `${v} ms` }))}
        onChoose={setRide}
      />

      {chosen && (
        <>
          <div className="swing-stats">
            <div className="stat">
              <span>current climbs at</span>
              <span className="fault-slope">{d.slopeAmpsPerUs.toFixed(0)} A/µs</span>
            </div>
            <div className="stat">
              <span>same loop at {d.cfBusVolts} V</span>
              <span>{d.cfSlopeAmpsPerUs.toFixed(0)} A/µs</span>
            </div>
            <div className="stat">
              <span>cleared after</span>
              <span>{fmtT(chosen.clearSeconds)}</span>
            </div>
            <div className="stat">
              <span>peak current</span>
              <span>{fmtA(chosen.peakAmps)}</span>
            </div>
            <div className="stat">
              <span>let through, I²t</span>
              <span>{fmtI2t(chosen.letThrough)}</span>
            </div>
            <div className="stat">
              <span>lowest the neighbours see</span>
              <span>{chosen.rowVolts.toFixed(0)} V</span>
            </div>
            <div className="stat">
              <span>below {d.minVolts.toFixed(0)} V for</span>
              <span>{chosen.selective ? fmtMs(chosen.belowMinimumMs) : "row switched off"}</span>
            </div>
            <div className="stat">
              <span>healthy racks lost</span>
              <span className="fault-racks-down">
                {chosen.racksDown} of {d.neighbourRacks}
              </span>
            </div>
          </div>
          <p className="swing-summary fault-verdict">{chosen.summary}</p>
        </>
      )}

      <div className="swing-charts">
        <div>
          <Plot
            className="fault-chart-current"
            title="Fault current"
            samples={d.samples}
            yMax={ampMax}
            yFmt={fmtA}
            lines={[
              { key: "current", label: "fault current", color: "var(--accent)", value: (s) => s.currentAmps },
              { key: "stiff", label: "if the bus never sagged", color: "var(--txt-dim)", dashed: true, value: (s) => s.stiffBusAmps },
            ]}
          >
            {(y) =>
              marks.map((m, i) => (
                <g key={m.id} className={`fault-mark fault-mark-${m.id}`}>
                  <line
                    x1={x(m.tripSeconds)} x2={x(m.tripSeconds)} y1={PAD_T} y2={H - PAD_B}
                    stroke={m.color} strokeDasharray="2 3"
                    strokeWidth={m.id === device ? 2 : 1}
                  />
                  <circle
                    cx={x(m.tripSeconds)} cy={y(m.ampsAtTrip)} r={m.id === device ? 6 : 4}
                    fill={m.color}
                  />
                  <text
                    x={x(m.tripSeconds) + (m.id === "mccb" ? -5 : 5)}
                    y={PAD_T + 12 + i * 13}
                    textAnchor={m.id === "mccb" ? "end" : "start"}
                    fontSize={10} fill="var(--txt)"
                  >
                    {m.id === "mccb" ? "MCCB" : m.id === "sscb" ? "solid-state" : "fuse"} {fmtT(m.tripSeconds)}
                  </text>
                </g>
              ))
            }
          </Plot>
          <p className="mini">{d.captionCurrent}</p>
        </div>
        <div>
          <Plot
            className="fault-chart-volts"
            title="Voltage, with the fault left on"
            samples={d.samples}
            yMax={d.busVolts * 1.1}
            yFmt={(v) => `${v.toFixed(0)} V`}
            lines={[
              { key: "bus", label: "bus capacitors", color: "var(--map-focus)", value: (s) => s.busVolts },
              { key: "row", label: "neighbouring racks' input", color: "var(--core-hot)", value: (s) => s.rowVolts },
            ]}
          >
            {(y) => (
              <g>
                <line
                  x1={PAD_L} x2={W - PAD_R} y1={y(d.minVolts)} y2={y(d.minVolts)}
                  stroke="var(--txt-dim)" strokeDasharray="4 3"
                />
                <text x={PAD_L + 6} y={y(d.minVolts) - 4} fontSize={10} fill="var(--txt-dim)">
                  converter minimum {d.minVolts.toFixed(0)} V
                </text>
                {chosen && (
                  <g className="fault-clear-mark">
                    <line
                      x1={x(chosen.clearSeconds)} x2={x(chosen.clearSeconds)} y1={PAD_T} y2={H - PAD_B}
                      stroke="var(--txt)" strokeDasharray="2 3"
                    />
                    <text
                      x={x(chosen.clearSeconds) + (chosen.clearSeconds > 2e-3 ? -5 : 5)}
                      y={PAD_T + 9}
                      textAnchor={chosen.clearSeconds > 2e-3 ? "end" : "start"}
                      fontSize={10} fill="var(--txt)"
                    >
                      {chosen.clearedBy} opens {fmtT(chosen.clearSeconds)}
                    </text>
                  </g>
                )}
              </g>
            )}
          </Plot>
          <p className="mini">{d.captionVoltage}</p>
        </div>
      </div>

      <h3>The three branch devices</h3>
      <div className="swing-layers">
        {d.devices.map((v) => (
          <section key={v.id} className={`an-panel fault-device fault-device-${v.id}`}>
            <h4>{v.label}</h4>
            <div className="stat">
              <span>opens after</span>
              <span>{fmtT(v.tripSeconds)}</span>
            </div>
            <div className="stat">
              <span>peak current</span>
              <span>{fmtA(v.peakAmps)}</span>
            </div>
            <div className="stat">
              <span>let through, I²t</span>
              <span>{fmtI2t(v.letThrough)}</span>
            </div>
            <div className="stat">
              <span>bus sags to</span>
              <span>{v.busVolts.toFixed(0)} V</span>
            </div>
            <p className="mini">{v.note}</p>
          </section>
        ))}
      </div>

      <h3>Does only the faulty branch open?</h3>
      <table className="cmp fault-selectivity">
        <thead>
          <tr>
            <th>branch device</th>
            {d.rowDevices.map((r) => (
              <th key={r.id}>
                under a {r.label.toLowerCase()} ({fmtT(r.tripSeconds)})
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {d.devices.map((v) => (
            <tr key={v.id}>
              <td>{v.label}</td>
              {d.rowDevices.map((r) => {
                const cell = d.selectivity.find((s) => s.device === v.id && s.row === r.id);
                const on = v.id === device && r.id === rowTrip?.id;
                return (
                  <td key={r.id} className={on ? "fault-cell-on" : undefined}>
                    {cell?.selective ? "branch opens alone" : "row opens too"}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini swing-identity">{d.selectivityNote}</p>

      <h3>The values used</h3>
      <table className="cmp fault-constants">
        <thead>
          <tr>
            <th>input</th>
            <th>value</th>
            <th>basis</th>
          </tr>
        </thead>
        <tbody>
          {d.constants.map((c) => (
            <tr key={c.label}>
              <td>{c.label}</td>
              <td>
                {fmtConstant(c.value, c.unit)}
              </td>
              <td>{c.estimate ? "estimate" : c.source}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <h3>Whose numbers these are</h3>
      <div className="swing-provenance">
        {d.provenance.map((p) => (
          <section key={p.basis} className={`an-panel fault-basis-${p.basis}`}>
            <h4>{p.title}</h4>
            <p className="mini">{p.text}</p>
          </section>
        ))}
      </div>

      <h3>What the model leaves out</h3>
      <ul className="swing-limits mini">
        {d.limits.map((l) => (
          <li key={l}>{l}</li>
        ))}
      </ul>

      <BreakerRace />
    </div>
  );
}
