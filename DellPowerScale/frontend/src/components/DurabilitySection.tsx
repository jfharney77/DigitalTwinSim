import { useEffect, useState } from "react";
import { fetchDurability } from "../api";
import { DURABILITY_DEFAULTS, chassisWords, durabilityBody, hoursWords, neighborhoodWords } from "../durability";
import { useLevel } from "../level";
import type { DurabilityResponse, NodeStyle, ProtectionQuery } from "../types";
import { odds, years } from "./ProtectionPage";

// Mirroring, neighborhoods and node outages that end (DCI-008). Every figure
// comes from /api/durability and is the twin's estimate.

const STYLES: { id: NodeStyle; label: string }[] = [
  { id: "stand-alone", label: "Stand-alone nodes (F-series)" },
  { id: "chassis", label: "Chassis nodes (H- and A-series)" },
];

export function DurabilitySection({ pool, defaultPool }: { pool: ProtectionQuery; defaultPool: boolean }) {
  const level = useLevel();
  const [nodeStyle, setNodeStyle] = useState<NodeStyle>(DURABILITY_DEFAULTS.nodeStyle);
  const [permanentSharePct, setShare] = useState(DURABILITY_DEFAULTS.permanentSharePct);
  const [returnHours, setReturn] = useState(DURABILITY_DEFAULTS.returnHours);
  const [data, setData] = useState<DurabilityResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    const body = durabilityBody(pool, defaultPool, { nodeStyle, permanentSharePct, returnHours });
    const t = window.setTimeout(() => {
      fetchDurability(body)
        .then((d) => {
          if (live) {
            setData(d);
            setError(null);
          }
        })
        .catch((e) => live && setError(String(e)));
    }, 200);
    return () => {
      live = false;
      window.clearTimeout(t);
    };
  }, [pool, defaultPool, nodeStyle, permanentSharePct, returnHours, level]);

  const hoods = data?.neighborhoods;
  return (
    <div className="an-card pr-card du-card">
      <h3>Mirroring, neighborhoods and outages that end</h3>
      {error && <div className="mini an-error">{error}</div>}
      {data && <p>{data.intro}</p>}

      {data && (
        <div className="du-block du-mirrors">
          <h4>Mirroring</h4>
          <p className="mini">{data.mirrorNote}</p>
          <div className="pr-table-wrap">
            <table className="pr-table">
              <thead>
                <tr>
                  <th>Policy</th>
                  <th>Survives</th>
                  <th>Usable</th>
                  <th>Mean time to data loss</th>
                  <th>Odds in 5 years</th>
                  <th>Most likely way to lose data</th>
                </tr>
              </thead>
              <tbody>
                {data.mirrors.map((r) => (
                  <tr key={r.id} className="pr-row" data-policy={r.id}>
                    <td className="pr-policy">{r.label}</td>
                    <td>{r.tolerates}</td>
                    <td className="pr-num">{Math.round(r.efficiencyPct)}%</td>
                    {r.supported ? (
                      <>
                        <td className="pr-num">
                          {years(r.mttdlYears)}
                          <div className="mini">to {years(r.mttdlYearsNoUre)} with no unreadable sectors</div>
                        </td>
                        <td className="pr-num">{odds(r.pLossFiveYears)}</td>
                        <td className="pr-why">{r.dominantText}</td>
                      </>
                    ) : (
                      <td colSpan={3} className="pr-why">Not on this pool: {r.whyNot}</td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {data && hoods && (
        <div className="du-block du-hoods" data-split={String(hoods.split)} data-sizes={hoods.sizes.join(",")}>
          <h4>Neighborhoods</h4>
          <p className="mini">{hoods.note}</p>
          <div className="uc-tabs du-styles" role="group" aria-label="Node style">
            {STYLES.map((s) => (
              <button
                key={s.id}
                className={nodeStyle === s.id ? "active" : ""}
                aria-pressed={nodeStyle === s.id}
                onClick={() => setNodeStyle(s.id)}
              >
                {s.label}
              </button>
            ))}
          </div>
          <p className="du-summary">
            {pool.nodes} {nodeStyle === "chassis" ? "chassis" : "stand-alone"} nodes make{" "}
            {neighborhoodWords(hoods.sizes)}
            {hoods.split
              ? "."
              : `, so nothing changes; this style splits past ${hoods.maximumSize} nodes.`}
            {hoods.chassisNodesTogether !== null &&
              ` ${chassisWords(hoods.chassisNodesTogether)} That case is not priced.`}
          </p>
          {hoods.split && (
            <div className="pr-table-wrap">
              <table className="pr-table">
                <thead>
                  <tr>
                    <th>Policy</th>
                    <th>Stripe width</th>
                    <th>Split into neighborhoods</th>
                    <th>As one group</th>
                  </tr>
                </thead>
                <tbody>
                  {hoods.rows.map((r) => (
                    <tr key={r.id} className="pr-row" data-policy={r.id}>
                      <td className="pr-policy">{r.id}</td>
                      {r.supported ? (
                        <>
                          <td className="pr-num">{r.dataUnits} data unit{r.dataUnits === 1 ? "" : "s"}</td>
                          <td className="pr-num">
                            {years(r.mttdlYears)}
                            <div className="mini">to {years(r.mttdlYearsNoUre)}</div>
                          </td>
                          <td className="pr-num">
                            {years(r.oneGroupMttdlYears)}
                            <div className="mini">to {years(r.oneGroupMttdlYearsNoUre)}</div>
                          </td>
                        </>
                      ) : (
                        <td colSpan={3} className="pr-why">Not on this pool: {r.whyNot}</td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {data && (
        <div className="du-block du-transient">
          <h4>Node outages that end</h4>
          <p className="mini">{data.transient.note}</p>
          <div className="pr-controls">
            <label className="pr-slider">
              <span>
                Outages that need a rebuild (estimate): <strong>{permanentSharePct}%</strong>
              </span>
              <input
                type="range"
                min={1}
                max={100}
                step={1}
                value={permanentSharePct}
                aria-label="Outages that need a rebuild"
                onChange={(e) => setShare(Number(e.target.value))}
              />
            </label>
            <label className="pr-slider">
              <span>
                How long the others last (estimate): <strong>{returnHours} h</strong>
              </span>
              <input
                type="range"
                min={1}
                max={168}
                step={1}
                value={returnHours}
                aria-label="How long the other outages last"
                onChange={(e) => setReturn(Number(e.target.value))}
              />
            </label>
          </div>
          <p className="mini">
            The longer a node stays away, the longer its stripes wait short of parity. An outage much
            longer than a reprotect can leave a policy worse off than a failure would.
          </p>
          <div className="pr-table-wrap">
            <table className="pr-table">
              <thead>
                <tr>
                  <th>Policy</th>
                  <th>Every outage permanent</th>
                  <th>With outages that end</th>
                  <th>Odds in 5 years</th>
                  <th>Some files unreadable</th>
                  <th>Most likely way to lose data</th>
                </tr>
              </thead>
              <tbody>
                {data.transient.rows.map((r) => (
                  <tr
                    key={r.id}
                    className={`pr-row${r.id === data.defaultPolicy ? " pr-default" : ""}`}
                    data-policy={r.id}
                  >
                    <td className="pr-policy">
                      {r.id}
                      {r.id === data.defaultPolicy && <div className="mini">Dell's default</div>}
                    </td>
                    {r.supported ? (
                      <>
                        <td className="pr-num">
                          {years(r.permanentMttdlYears)}
                          <div className="mini">to {years(r.permanentMttdlYearsNoUre)}</div>
                        </td>
                        <td className="pr-num du-ends">
                          {years(r.mttdlYears)}
                          <div className="mini">to {years(r.mttdlYearsNoUre)} with no unreadable sectors</div>
                        </td>
                        <td className="pr-num">
                          {odds(r.pLossFiveYears)}
                          <div className="mini">{odds(r.pLossFiveYearsNoUre)} with no unreadable sectors</div>
                        </td>
                        <td className="pr-num">{hoursWords(r.unavailableHoursPerYear)} a year</td>
                        <td className="pr-why">{r.dominantText}</td>
                      </>
                    ) : (
                      <td colSpan={5} className="pr-why">Not on this pool: {r.whyNot}</td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {data && <p className="mini pr-caveat du-caveat">{data.caveat}</p>}
      {data && (
        <details className="pr-constants">
          <summary>Inputs for these three views</summary>
          <ul>
            {data.constants.slice(-2).map((c) => (
              <li key={c.id}>
                <strong>
                  {c.id}: {c.value.toLocaleString("en-US")} {c.unit}
                </strong>
                {c.estimated ? " (estimate)" : ""}. {c.source}
              </li>
            ))}
          </ul>
          <p className="mini">The other inputs are the ones listed above the first table.</p>
        </details>
      )}
    </div>
  );
}
