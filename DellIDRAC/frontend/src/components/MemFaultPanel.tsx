import { useState } from "react";
import type {
  BringUpState,
  FaultMode,
  MemAction,
  MemDimm,
  MemFaultModel,
} from "../types";

// The memory-ce-history scenario's panel (DCI-058). Every number drawn here
// is read from the trace or from the model facts beside it: the horizon
// slider and the growth toggle pick a precomputed entry, they compute nothing.

const MODES: FaultMode[] = ["bit", "row", "column", "bank", "multibank"];

const MODE_LABEL: Record<FaultMode, string> = {
  bit: "one cell",
  row: "row",
  column: "column",
  bank: "bank",
  multibank: "whole device",
};

const ACTION_LABEL: Record<MemAction, string> = {
  keep: "keep and watch",
  "repair-row": "repair the row",
  replace: "replace",
};

const REASON: Record<string, string> = {
  "whole-device": "a whole device has failed, so its rank has no correction left",
  "over-theta": "its odds of an uncorrectable error pass the threshold",
  "over-theta-after-repair": "even after a row repair its odds pass the threshold",
  "row-fault": "a spare row can take the bad row's place at the next reboot",
  "under-theta": "its odds stay under the threshold",
};

const GROWTH_LABEL: Record<string, string> = {
  none: "faults do not grow",
  slow: "slow growth",
  fast: "fast growth",
};

export const MEM_PHASE_LABEL: Record<string, string> = {
  quiet: "quiet",
  "first-errors": "first errors",
  patterns: "patterns",
  widening: "a fault widens",
  verdict: "verdict",
};

function pct(p: number): string {
  return `${(100 * p).toFixed(3)}%`;
}

function riskOf(d: MemDimm, growth: string, horizon: number) {
  return d.risks.find((r) => r.growth === growth && r.horizonYears === horizon);
}

function PosteriorBar({ posterior }: { posterior: Record<FaultMode, number> }) {
  return (
    <div className="mf-post" role="img" aria-label={MODES.map((m) => `${MODE_LABEL[m]} ${Math.round(100 * posterior[m])}%`).join(", ")}>
      {MODES.map((m) =>
        posterior[m] >= 0.005 ? (
          <span
            key={m}
            className={`mf-seg mf-seg-${m}`}
            style={{ width: `${100 * posterior[m]}%` }}
            title={`${MODE_LABEL[m]}: ${(100 * posterior[m]).toFixed(1)}%`}
          />
        ) : null,
      )}
    </div>
  );
}

export function MemFaultPanel({
  state,
  model,
}: {
  state: BringUpState | null;
  model: MemFaultModel | null;
}) {
  const [horizon, setHorizon] = useState<number | null>(null);
  const [growth, setGrowth] = useState<string | null>(null);
  if (!state || !model || state.memory === undefined) return null;
  const h = horizon ?? model.defaultHorizon;
  const g = growth ?? model.defaultGrowth;
  const snap = state.memory;
  const maxEvents = Math.max(1, ...snap.dimms.map((d) => d.events));
  return (
    <div className="tw-viz mf-panel">
      <h2>Which DIMM to replace</h2>
      <p className="mini mf-basis">{model.basis}</p>
      <div className="mf-controls">
        <label className="mf-horizon">
          Horizon: {h} {h === 1 ? "year" : "years"}
          <input
            type="range"
            min={model.horizons[0]}
            max={model.horizons[model.horizons.length - 1]}
            step={1}
            value={h}
            onChange={(e) => setHorizon(Number(e.target.value))}
          />
        </label>
        <fieldset className="mf-growth">
          <legend>Do faults grow?</legend>
          {model.growths.map((x) => (
            <label key={x}>
              <input type="radio" name="mf-growth" checked={g === x} onChange={() => setGrowth(x)} />
              {GROWTH_LABEL[x] ?? x}
            </label>
          ))}
        </fieldset>
      </div>
      <ul className="mf-legend" aria-label="Fault mode key">
        {MODES.map((m) => (
          <li key={m}>
            <span className={`mf-key mf-seg-${m}`} aria-hidden="true" />
            {MODE_LABEL[m]}
          </li>
        ))}
      </ul>
      {snap.dimms.length === 0 ? (
        <p className="mini mf-empty">No correctable errors logged yet.</p>
      ) : (
        <table className="mf-table">
          <thead>
            <tr>
              <th scope="col">DIMM</th>
              <th scope="col">Correctable errors</th>
              <th scope="col">What kind of fault</th>
              <th scope="col">P(uncorrectable) in {h} y</th>
              <th scope="col">Action</th>
            </tr>
          </thead>
          <tbody>
            {snap.dimms.map((d) => {
              const r = riskOf(d, g, h);
              return (
                <tr key={d.dimm} className={`mf-row mf-${r?.action ?? "keep"}`}>
                  <th scope="row">{d.dimm}</th>
                  <td>
                    <div className="mf-count">
                      <span className="mf-count-bar" style={{ width: `${(100 * d.events) / maxEvents}%` }} />
                      <span className="mf-count-n">{d.events}</span>
                    </div>
                  </td>
                  <td>
                    {d.devices.map((x) => (
                      <div key={`${x.rank}-${x.device}`} className="mf-dev">
                        <PosteriorBar posterior={x.posterior} />
                        <span className="mini">
                          device {x.device}: {MODE_LABEL[x.dominant]} ({x.distinct[0]} bank
                          {x.distinct[0] === 1 ? "" : "s"}, {x.distinct[1]} row{x.distinct[1] === 1 ? "" : "s"},{" "}
                          {x.distinct[2]} column{x.distinct[2] === 1 ? "" : "s"})
                        </span>
                      </div>
                    ))}
                  </td>
                  <td className="mf-p">{r ? pct(r.pUe) : ""}</td>
                  <td>
                    <span className={`mf-action mf-action-${r?.action}`}>{r ? ACTION_LABEL[r.action] : ""}</span>
                    <span className="mini mf-reason">{r ? REASON[r.reason] ?? r.reason : ""}</span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
      {snap.mostErrors && (
        <p className="mini mf-note">
          Most errors: {snap.mostErrors}. Threshold: {pct(model.theta)} by the horizon, a choice, not a Dell figure.
          {model.ppr ? " Row repair assumes the platform supports post-package repair." : ""}
        </p>
      )}
      <details className="mf-model">
        <summary>The model, mode by mode, at {model.defaultHorizon} years</summary>
        <table className="mf-table">
          <thead>
            <tr>
              <th scope="col">Existing fault</th>
              <th scope="col">S(f), chance the next fault overlaps it</th>
              <th scope="col">vs one cell</th>
              {model.growths.map((x) => (
                <th scope="col" key={x}>P(UE), {GROWTH_LABEL[x] ?? x}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {model.modes.map((row) => (
              <tr key={row.mode}>
                <th scope="row">{MODE_LABEL[row.mode]}</th>
                <td>{row.spread.toFixed(4)}</td>
                <td>{row.vsBit.toFixed(1)}x</td>
                {model.growths.map((x) => (
                  <td key={x}>{pct(row.pUe[x])}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </details>
      <details className="mf-sources">
        <summary>Where each number comes from</summary>
        <ul>
          {model.numbers.map((n) => (
            <li key={n.name}>
              <strong>{n.name}</strong> {n.estimated ? "(estimate or choice)" : "(sourced)"}: {n.unit}. {n.source}.
            </li>
          ))}
        </ul>
      </details>
    </div>
  );
}

export function MemFaultCounters({
  state,
  model,
  stepIndex,
  stepCount,
}: {
  state: BringUpState;
  model: MemFaultModel | null;
  stepIndex: number;
  stepCount: number;
}) {
  const snap = state.memory;
  if (!snap) return null;
  const total = snap.dimms.reduce((a, d) => a + d.events, 0);
  const g = model?.defaultGrowth ?? "none";
  const h = model?.defaultHorizon ?? 3;
  const replace = snap.dimms.filter((d) => riskOf(d, g, h)?.action === "replace").map((d) => d.dimm);
  return (
    <div className="an-panel">
      <h2>Memory log</h2>
      <div className="stat">
        <span>phase</span>
        <span>{MEM_PHASE_LABEL[state.phase] ?? state.phase}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>
          {stepIndex + 1} / {stepCount}
        </span>
      </div>
      <div className="stat">
        <span>week</span>
        <span>{snap.week} of 12</span>
      </div>
      <div className="stat tw-hero">
        <span>correctable errors</span>
        <span>{total}</span>
      </div>
      <div className="stat">
        <span>most errors</span>
        <span>{snap.mostErrors ?? "none yet"}</span>
      </div>
      <div className="stat">
        <span>to replace ({h} y, {GROWTH_LABEL[g] ?? g})</span>
        <span className={replace.length ? "stat-bad" : ""}>{replace.length ? replace.join(", ") : "none"}</span>
      </div>
      <div className="stat">
        <span>host power</span>
        <span>on, every error corrected</span>
      </div>
    </div>
  );
}
