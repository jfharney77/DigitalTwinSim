import { useState } from "react";
import type { SncModeId, SncResponse } from "../types";

// Sub-NUMA clustering (DCI-219): the setting, what it does to this step, and
// the two what-ifs. Every number is read from GET /api/snc; the sliders only
// pick a position in the grid the engine computed.

const fmt = (n: number) => n.toLocaleString("en-US");

export function SncControl({
  snc,
  mode,
  stepIndex,
  onMode,
}: {
  snc: SncResponse;
  mode: SncModeId;
  stepIndex: number;
  onMode: (mode: SncModeId) => void;
}) {
  const [ratio, setRatio] = useState(snc.farRatioPercent);
  const [migrated, setMigrated] = useState(snc.migratedPercent);
  const current = snc.modes.find((m) => m.id === mode) ?? snc.modes[0];
  const state = current.trace[stepIndex];
  const grid = current.whatIf;
  const r = grid ? grid.farRatioPercents.indexOf(ratio) : -1;
  const m = grid ? grid.migratedPercents.indexOf(migrated) : -1;
  const running = (state?.memoryAccessesM ?? 0) > 0;
  const times = (v: number) => `${v.toFixed(3)} × near`;
  return (
    <div className="an-panel snc-panel">
      <h2>Sub-NUMA clustering</h2>
      <div className="snc-modes" role="group" aria-label="Sub-NUMA clustering mode">
        {snc.modes.map((o) => (
          <button
            key={o.id}
            className={o.id === mode ? "primary" : ""}
            aria-pressed={o.id === mode}
            onClick={() => onMode(o.id)}
          >
            {o.label}
          </button>
        ))}
      </div>
      <div className="mini">
        Which modes this processor offers is to confirm: neither Intel nor Dell
        has published them.
      </div>
      {mode !== "off" && state && grid && (
        <>
          <div className="stat">
            <span>memory domains</span>
            <span>
              {current.domains} × {current.coresPerDomain} cores,{" "}
              {current.memoryPerDomainGb} GB
            </span>
          </div>
          <div className="stat">
            <span>cross-domain accesses</span>
            <span>
              {fmt(state.crossDomainAccessesM ?? 0)} M/s ({state.crossDomainPercent}%)
            </span>
          </div>
          <div className="stat">
            <span>mean latency, SNC on</span>
            <span>{running ? times(state.meanLatencyMultiple ?? 0) : "nothing running"}</span>
          </div>
          <div className="stat">
            <span>mean latency, SNC off</span>
            <span>{running ? times(state.sncOffLatencyMultiple ?? 0) : "nothing running"}</span>
          </div>
          <div className="stat">
            <span>peak memory bandwidth</span>
            <span>
              {current.domains} × {current.bandwidthPerDomainGbs} ={" "}
              {fmt(current.totalBandwidthGbs)} GB/s
            </span>
          </div>
          {current.capacityWarning && <div className="mini an-error">{current.capacityWarning}</div>}

          <label className="snc-slider">
            <span>far domain costs {(ratio / 100).toFixed(2)} × near (illustrative)</span>
            <input
              type="range"
              min={grid.farRatioPercents[0]}
              max={grid.farRatioPercents[grid.farRatioPercents.length - 1]}
              value={ratio}
              onChange={(e) => setRatio(Number(e.target.value))}
            />
          </label>
          <label className="snc-slider">
            <span>{migrated}% of threads moved away from their memory</span>
            <input
              type="range"
              min={0}
              max={100}
              step={5}
              value={migrated}
              onChange={(e) => setMigrated(Number(e.target.value))}
            />
          </label>
          <div className="snc-even" aria-hidden="true">
            <span style={{ left: `${current.breakEvenPercent}%` }}>▲</span>
          </div>
          <div className="mini">Break-even at {current.breakEvenPercent}% moved.</div>
          <div className="stat">
            <span>what-if latency, SNC on</span>
            <span>{times(grid.meanLatency[r][m])}</span>
          </div>
          <div className="stat">
            <span>what-if latency, SNC off</span>
            <span>{times(grid.sncOffLatency[r])}</span>
          </div>
          <div className="stat">
            <span>what-if verdict</span>
            <span>
              {grid.meanLatency[r][m] < grid.sncOffLatency[r]
                ? "SNC wins"
                : grid.meanLatency[r][m] > grid.sncOffLatency[r]
                  ? "SNC loses"
                  : "a tie"}
            </span>
          </div>
        </>
      )}
      <div className="mini" style={{ marginTop: 8 }}>{snc.note}</div>
    </div>
  );
}
