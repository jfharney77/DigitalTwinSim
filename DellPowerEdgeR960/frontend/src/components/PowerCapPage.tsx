import { useEffect, useMemo, useState } from "react";
import { fetchCap } from "../api";
import {
  DEFAULT_CHOICE, POLICIES, WORKLOADS, capHash, capsOf, describe, findRow, parseCapHash, percent,
  socketBars, versus, workloadOf,
} from "../capBars";
import type { CapChoice } from "../capBars";
import { useLevel } from "../level";
import type { CapResponse, NodeAnatomy } from "../types";
import { NodeView } from "./NodeView";

// The power-cap page (DCI-253): one cap on the four processors, two ways to
// split it, three workloads. The backend serves every row; this page only
// picks one. Every watt is the twin's estimate and is labelled so.

const watts = (w: number) => `${w.toLocaleString("en-US")} W`;

export function PowerCapPage({ anatomy }: { anatomy: NodeAnatomy | null }) {
  const level = useLevel();
  const [cap, setCap] = useState<CapResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [choice, setChoice] = useState<CapChoice>(DEFAULT_CHOICE);
  const [regionId, setRegionId] = useState<string | null>(null);

  useEffect(() => {
    fetchCap()
      .then(setCap)
      .catch((e) => setError(String(e)));
  }, [level]);

  const caps = useMemo(() => (cap ? capsOf(cap.grid) : []), [cap]);

  // A #cap=<watts>,<policy>,<workload> link sets the choice, at load and when
  // the hash changes in an open tab.
  useEffect(() => {
    if (caps.length === 0) return;
    const read = () => {
      const linked = parseCapHash(window.location.hash, caps);
      if (linked) setChoice(linked);
    };
    read();
    window.addEventListener("hashchange", read);
    return () => window.removeEventListener("hashchange", read);
  }, [caps]);

  const choose = (next: CapChoice) => {
    setChoice(next);
    window.history.replaceState(null, "", capHash(next));
  };

  const row = cap ? findRow(cap.grid, choice) : null;
  const both = cap ? versus(cap.grid, choice) : null;
  const bars = row && cap ? socketBars(row, cap.fullWatts) : [];
  const step = cap?.steps.find(
    (s) => s.capWatts === choice.capWatts && s.policy === choice.policy && workloadOf(s) === choice.workload,
  );
  const lit = useMemo(
    () => new Set(anatomy ? anatomy.regions.filter((r) => r.kind === "cpu").map((r) => r.id) : []),
    [anatomy],
  );
  const selectedRegion = anatomy?.regions.find((r) => r.id === regionId) ?? null;

  return (
    <>
      <div className="an-hero">
        <h2>{cap?.introTitle ?? ""}</h2>
        <p>{cap?.intro ?? ""}</p>
      </div>
      <div className="stage">
        <div className="an-card">
          {error && <div className="mini an-error">{error}</div>}
          {anatomy && (
            <NodeView
              anatomy={anatomy}
              active={lit}
              selected={regionId}
              onSelect={setRegionId}
              cap={row ? { bars, summary: describe(row) } : null}
            />
          )}
          {row && (
            <div className="poweron-desc cap-desc">
              <strong>
                {watts(row.capWatts)} on the processors, split {row.policy === "even" ? "evenly" : "by load"}.
              </strong>{" "}
              {step
                ? step.description
                : `Service level ${row.serviceLevel}, ${percent(row.serviceOfUncapped)} of this workload with no cap. ` +
                  `The plan uses ${watts(row.wattsUsed)} and leaves ${watts(row.wattsUnused)} unspent. Estimates.`}
            </div>
          )}
          <div className="mini an-hint">
            On each processor the left bar is its clock as a share of full clock and the right bar its watts
            as a share of a full socket&apos;s {cap ? watts(cap.fullWatts / 4) : ""}. The outlined processor
            sets the pace of the mix. Every watt and clock on this page is the twin&apos;s estimate: Dell and
            Intel publish no per-socket power curve for this server, and the placement trace states no
            wattage.
          </div>
          {cap && (
            <>
              <h3 className="cap-h">Worked steps</h3>
              <div className="cap-steps">
                {cap.steps.map((s) => {
                  const on =
                    s.capWatts === choice.capWatts && s.policy === choice.policy && workloadOf(s) === choice.workload;
                  return (
                    <button
                      key={s.label}
                      className={on ? "primary" : ""}
                      aria-pressed={on}
                      onClick={() => choose({ capWatts: s.capWatts, policy: s.policy, workload: workloadOf(s) })}
                    >
                      {s.label}
                    </button>
                  );
                })}
              </div>
              <h3 className="cap-h">Even load, equal split (estimates)</h3>
              <div className="uc-build cap-table">
                <table>
                  <thead>
                    <tr>
                      <th>Cap on processors</th>
                      <th>Clock</th>
                      <th>NUMA-aware rate</th>
                      <th>Interleaved rate</th>
                      <th>Interleaved, of its own full clock</th>
                    </tr>
                  </thead>
                  <tbody>
                    {cap.evenTable.map((r) => (
                      <tr key={r.capWatts}>
                        <td>{watts(r.capWatts)}</td>
                        <td>{r.clockFraction.toFixed(3)}</td>
                        <td>{percent(r.awareRate)}</td>
                        <td>{percent(r.interleavedRate)}</td>
                        <td>{percent(r.interleavedOfOwnFull)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <h3 className="cap-h">Hot shard on socket 4: service level by policy (estimates)</h3>
              <div className="uc-build cap-table">
                <table>
                  <thead>
                    <tr>
                      <th>Cap</th>
                      <th>Even split</th>
                      <th>By load</th>
                      <th>By load, watts on sockets 1 to 4</th>
                      <th>Used</th>
                      <th>Gain</th>
                    </tr>
                  </thead>
                  <tbody>
                    {cap.hotTable.map((r) => (
                      <tr key={r.capWatts}>
                        <td>{watts(r.capWatts)}</td>
                        <td>{r.evenService.toFixed(4)}</td>
                        <td>{r.byLoadService.toFixed(4)}</td>
                        <td>{r.byLoadWatts.map((w) => Math.round(w)).join(", ")}</td>
                        <td>{watts(Math.round(r.byLoadWattsUsed))}</td>
                        <td>{r.gainPercent.toFixed(1)}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="mini">
                Splitting by load holds the uncapped service level down to {watts(cap.holdWatts)}. Below{" "}
                {watts(cap.floorWatts)} four sockets cannot run at all on these estimates.
              </p>
              <h3 className="cap-h">How much the result leans on the estimates</h3>
              <div className="uc-build cap-table">
                <table>
                  <thead>
                    <tr>
                      <th>Dynamic to static power</th>
                      <th>Clock at {watts(cap.sensitivity.toWatts)}</th>
                      <th>Cost of the cut</th>
                      <th>Compute share where it costs 5%</th>
                      <th>Where it costs 15%</th>
                    </tr>
                  </thead>
                  <tbody>
                    {cap.sensitivity.rows.map((r) => (
                      <tr key={r.dynamicToStatic}>
                        <td>{r.dynamicToStatic}</td>
                        <td>{r.clockFraction.toFixed(3)}</td>
                        <td>{r.costPercent.toFixed(1)}%</td>
                        <td>{r.computeShareAtFivePercent?.toFixed(3) ?? "outside the range"}</td>
                        <td>{r.computeShareAtFifteenPercent?.toFixed(3) ?? "outside the range"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="mini">
                The cut is {watts(cap.sensitivity.fromWatts)} to {watts(cap.sensitivity.toWatts)} (
                {cap.sensitivity.cutPercent}%), even load, NUMA-aware, with a full socket held at the same
                watts. Compute share swept from {cap.sensitivity.computeShareLow} to{" "}
                {cap.sensitivity.computeShareHigh}: at this twin&apos;s power split the cut costs{" "}
                {cap.sensitivity.costPercentLow}% to {cap.sensitivity.costPercentHigh}%.
              </p>
            </>
          )}
        </div>
      </div>

      <aside className="controls">
        <div className="an-panel">
          <h2>Power cap</h2>
          <label className="field">
            Workload
            <select
              aria-label="Workload"
              value={choice.workload}
              onChange={(e) => choose({ ...choice, workload: e.target.value as CapChoice["workload"] })}
            >
              {WORKLOADS.map((w) => (
                <option key={w.id} value={w.id}>
                  {w.label}
                </option>
              ))}
            </select>
          </label>
          <label className="field cap-field">
            Cap on the four processors: {watts(choice.capWatts)} (estimate scale)
            <input
              type="range"
              aria-label="Cap on the four processors, watts"
              min={caps[0] ?? 500}
              max={caps[caps.length - 1] ?? 1400}
              step={50}
              value={choice.capWatts}
              onChange={(e) => choose({ ...choice, capWatts: Number(e.target.value) })}
            />
          </label>
          <div className="btnrow cap-policy" role="group" aria-label="How the cap is split">
            {POLICIES.map((p) => (
              <button
                key={p.id}
                className={choice.policy === p.id ? "primary" : ""}
                aria-pressed={choice.policy === p.id}
                onClick={() => choose({ ...choice, policy: p.id })}
              >
                {p.label}
              </button>
            ))}
          </div>
          <div className="phase cap-readout">
            {row ? `service ${row.serviceLevel} · ${percent(row.serviceOfUncapped)} of uncapped` : "—"}
          </div>
          <div className="stat">
            <span>watts used (estimate)</span>
            <span>{row ? `${watts(row.wattsUsed)} of ${watts(row.capWatts)}` : "—"}</span>
          </div>
          <div className="stat">
            <span>watts left unspent</span>
            <span>{row ? watts(row.wattsUnused) : "—"}</span>
          </div>
          <div className="stat">
            <span>even split, service</span>
            <span>{both ? both.even.serviceLevel : "—"}</span>
          </div>
          <div className="stat">
            <span>by load, service</span>
            <span>{both ? both.byLoad.serviceLevel : "—"}</span>
          </div>
          <div className="stat">
            <span>by load over even</span>
            <span>{both ? `${both.gainPercent.toFixed(1)}%` : "—"}</span>
          </div>
          {row &&
            row.sockets.map((s) => (
              <div className="stat" key={s.socket}>
                <span>
                  socket {s.socket}
                  {s.loadShare !== 1 ? `, load ×${s.loadShare}` : ""}
                </span>
                <span>
                  {Math.round(s.clockFraction * 100)}% clock · {Math.round(s.watts)} W · rate {s.rate}
                </span>
              </div>
            ))}
          <div className="mini cap-note">
            Service is the rate per unit of load on the slowest socket, where 1 is one socket at full clock
            with NUMA-aware placement. Splitting by load is shown as a policy question, not as something
            iDRAC is known to do.
          </div>
        </div>
        {cap && (
          <div className="an-panel">
            <h2>What the model assumes</h2>
            {cap.assumptions.map((a) => (
              <div className="stat" key={a.symbol} title={a.note}>
                <span>
                  {a.name} ({a.symbol})
                </span>
                <span>
                  {a.value} {a.unit} · {a.tag === "estimate" ? "estimate" : "from the trace, illustrative"}
                </span>
              </div>
            ))}
            {cap.caveats.map((c) => (
              <div className="mini cap-note" key={c}>
                {c}
              </div>
            ))}
          </div>
        )}
        {selectedRegion && (
          <section className="an-panel">
            <h2>{selectedRegion.label}</h2>
            <p className="an-desc">{selectedRegion.description}</p>
          </section>
        )}
      </aside>
    </>
  );
}
