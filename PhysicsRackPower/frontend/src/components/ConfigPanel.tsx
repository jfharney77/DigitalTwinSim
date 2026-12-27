import type {
  Chemistry,
  ConfigPreset,
  Feed,
  Phase,
  RackConfig,
  Validation,
} from "../types";
import {
  BREAKER_AMP_TIERS,
  DEFAULT_POWER_ON,
  FEED_AMP_TIERS,
  INRUSH_PEAK_TIERS,
  UPS_WH_TIERS,
  WHIP_MM2_TIERS,
} from "../types";
import type { BreakerCurve } from "../types";
import { PHASE_COLOR } from "./RackView";

// The build panel: per-slot watts + phase feed, breaker rating, and the
// UPS battery — with the validation findings rendered beneath, reading
// like the checklist a facilities engineer runs before energizing.

const PHASES: Phase[] = ["A", "B", "C"];

export function ConfigPanel({
  config,
  presets,
  validations,
  onChange,
  onPreset,
  allowSecondFeed = true,
}: {
  config: RackConfig;
  presets: ConfigPreset[];
  validations: Validation[];
  onChange: (c: RackConfig) => void;
  onPreset: (p: ConfigPreset) => void;
  allowSecondFeed?: boolean; // the labs are one-PDU problems
}) {
  const setLoad = (i: number, patch: Partial<RackConfig["loads"][number]>) => {
    const loads = config.loads.map((ld, j) => (j === i ? { ...ld, ...patch } : ld));
    onChange({ ...config, loads });
  };
  // DCI-300: the restart is modelled when any load carries a power-on profile.
  const restartOn = config.loads.some((ld) => ld.powerOn);
  const inrushPeak =
    config.loads.find((ld) => ld.powerOn)?.powerOn?.inrushPeakA ?? DEFAULT_POWER_ON.inrushPeakA;

  return (
    <div className="an-panel">
      <h2>Rack build</h2>
      <div className="btnrow">
        {presets.map((p) => (
          <button key={p.id} title={p.blurb} onClick={() => onPreset(p)}>
            {p.name}
          </button>
        ))}
      </div>

      <div className="mini" style={{ margin: "6px 0 2px" }}>
        Loads — watts and phase feed
      </div>
      {config.loads.map((ld, i) => (
        <div key={i} className="load-row">
          <span className="load-label mini">{ld.label}</span>
          <input
            aria-label={`${ld.label}: power in watts`}
            type="range" min={0} max={2000} step={50} value={ld.powerW}
            onChange={(e) => setLoad(i, { powerW: +e.target.value })}
          />
          <span className="mini load-watts">{ld.powerW} W</span>
          <span className="phase-cycle">
            {PHASES.map((p) => (
              <button
                key={p}
                className={ld.phase === p ? "active" : ""}
                style={
                  ld.phase === p
                    ? { borderColor: PHASE_COLOR[p], color: PHASE_COLOR[p] }
                    : undefined
                }
                onClick={() => setLoad(i, { phase: p })}
              >
                {p}
              </button>
            ))}
          </span>
        </div>
      ))}

      <label className="field">
        Breaker rating (per phase)
        <select
          value={config.breakerAmps}
          onChange={(e) => onChange({ ...config, breakerAmps: +e.target.value })}
        >
          {BREAKER_AMP_TIERS.map((a) => (
            <option key={a} value={a}>{a} A</option>
          ))}
        </select>
      </label>

      {allowSecondFeed && (
        <>
          <label className="second-feed mini">
            <input
              type="checkbox"
              checked={config.secondFeed ?? false}
              onChange={(e) => onChange({ ...config, secondFeed: e.target.checked })}
            />
            Second PDU (B). The UPS backs PDU A only.
          </label>
          {config.secondFeed && (
            <div className="cord-list">
              {config.loads.map((ld, i) => (
                <label className="cord-row mini" key={i}>
                  <span>{ld.label}</span>
                  <select
                    aria-label={`${ld.label}: power cords`}
                    value={(ld.cords ?? 2) === 2 ? "2" : ld.feed ?? "A"}
                    onChange={(e) =>
                      setLoad(i, e.target.value === "2"
                        ? { cords: 2, feed: "A" }
                        : { cords: 1, feed: e.target.value as Feed })
                    }
                  >
                    <option value="2">2 cords, A and B</option>
                    <option value="A">1 cord, PDU A</option>
                    <option value="B">1 cord, PDU B</option>
                  </select>
                </label>
              ))}
            </div>
          )}
        </>
      )}

      <div className="mini" style={{ margin: "6px 0 2px" }}>UPS battery</div>
      <label className="field">
        Chemistry
        <select
          value={config.upsChemistry}
          onChange={(e) =>
            onChange({ ...config, upsChemistry: e.target.value as Chemistry })
          }
        >
          <option value="vrla">VRLA (lead-acid)</option>
          <option value="lithium">Lithium</option>
        </select>
      </label>
      <label className="field">
        Nameplate energy
        <select
          value={config.upsNameplateWh}
          onChange={(e) =>
            onChange({ ...config, upsNameplateWh: +e.target.value })
          }
        >
          {UPS_WH_TIERS.map((wh) => (
            <option key={wh} value={wh}>{wh} Wh</option>
          ))}
        </select>
      </label>
      <label className="field">
        Battery age {config.upsAgeYears} y
        <input
          type="range" min={0} max={10} step={0.5} value={config.upsAgeYears}
          onChange={(e) => onChange({ ...config, upsAgeYears: +e.target.value })}
        />
      </label>

      <div className="mini" style={{ margin: "6px 0 2px" }}>Physics</div>
      {([
        ["harmonics", "Harmonics", ["off", "pf-consistent", "class-d-limit"]],
        ["batteryModel", "Battery model", ["linear", "kibam"]],
        ["breakerModel", "Breaker model", ["i2t", "thermal"]],
      ] as const).map(([key, label, opts]) => (
        <label className="field" key={key}>
          {label}
          <select
            value={config[key] ?? opts[0]}
            onChange={(e) => onChange({ ...config, [key]: e.target.value })}
          >
            {opts.map((o) => <option key={o} value={o}>{o}</option>)}
          </select>
        </label>
      ))}

      {allowSecondFeed && (
        <>
          <div className="mini" style={{ margin: "6px 0 2px" }}>Restart after an outage</div>
          <label className="field">
            When power returns to a dark rack
            <select
              className="restart-plan"
              value={restartOn ? (config.restartPlan ?? "all-at-once") : ""}
              onChange={(e) => {
                const v = e.target.value;
                const profile = config.loads.find((ld) => ld.powerOn)?.powerOn ?? DEFAULT_POWER_ON;
                onChange({
                  ...config,
                  restartPlan: v === "staggered" ? "staggered" : "all-at-once",
                  loads: config.loads.map((ld) => ({ ...ld, powerOn: v ? profile : null })),
                });
              }}
            >
              <option value="">loads reappear (no inrush modelled)</option>
              <option value="all-at-once">every outlet switches on together</option>
              <option value="staggered">outlets staggered by the planner</option>
            </select>
          </label>
          {restartOn && (
            <label className="field">
              Inrush per power supply
              <select
                className="restart-inrush"
                value={inrushPeak}
                onChange={(e) =>
                  onChange({
                    ...config,
                    loads: config.loads.map((ld) => ({
                      ...ld,
                      powerOn: { ...(ld.powerOn ?? DEFAULT_POWER_ON), inrushPeakA: +e.target.value },
                    })),
                  })
                }
              >
                {INRUSH_PEAK_TIERS.map((a) => (
                  <option key={a} value={a}>
                    {a === 25 ? "25 A for 10 ms (Dell manual)" : `${a} A (what-if)`}
                  </option>
                ))}
              </select>
            </label>
          )}
          <div className="mini" style={{ margin: "6px 0 2px" }}>Short circuit</div>
          <label className="field">
            Feed breaker (upstream of the PDU)
            <select
              value={config.feedBreaker ? `${config.feedBreaker.curve}${config.feedBreaker.amps}` : ""}
              onChange={(e) => {
                const v = e.target.value;
                onChange({
                  ...config,
                  feedBreaker: v
                    ? { curve: v[0] as BreakerCurve, amps: +v.slice(1) }
                    : null,
                });
              }}
            >
              <option value="">not modelled</option>
              {(["B", "C", "D"] as BreakerCurve[]).flatMap((c) =>
                FEED_AMP_TIERS.map((a) => (
                  <option key={`${c}${a}`} value={`${c}${a}`}>{`${c}${a} (type ${c}, ${a} A)`}</option>
                )),
              )}
            </select>
          </label>
          {config.feedBreaker && (
            <>
              <label className="field">
                Phase breaker curve
                <select
                  value={config.branchCurve ?? "C"}
                  onChange={(e) =>
                    onChange({ ...config, branchCurve: e.target.value as BreakerCurve })
                  }
                >
                  {(["B", "C", "D"] as BreakerCurve[]).map((c) => (
                    <option key={c} value={c}>{`type ${c}`}</option>
                  ))}
                </select>
              </label>
              <label className="field">
                Source impedance {(config.sourceOhm ?? 0.35).toFixed(2)} Ω (estimate)
                <input
                  type="range" min={0.05} max={2} step={0.01}
                  value={config.sourceOhm ?? 0.35}
                  onChange={(e) => onChange({ ...config, sourceOhm: +e.target.value })}
                />
              </label>
              <label className="field">
                Cord length {config.whipLengthM ?? 3} m (estimate)
                <input
                  type="range" min={0.5} max={50} step={0.5}
                  value={config.whipLengthM ?? 3}
                  onChange={(e) => onChange({ ...config, whipLengthM: +e.target.value })}
                />
              </label>
              <label className="field">
                Cord copper (estimate)
                <select
                  value={config.whipMm2 ?? 2.5}
                  onChange={(e) => onChange({ ...config, whipMm2: +e.target.value })}
                >
                  {WHIP_MM2_TIERS.map((a) => (
                    <option key={a} value={a}>{`${a} mm²`}</option>
                  ))}
                </select>
              </label>
            </>
          )}
        </>
      )}

      <div className="rules">
        {validations.map((v) => (
          <div key={v.ruleId} className={`mini rule-${v.level}`} title={v.source}>
            {v.level === "error" ? "✕" : v.level === "warning" ? "▲" : "✓"}{" "}
            {v.message}
          </div>
        ))}
      </div>
    </div>
  );
}
