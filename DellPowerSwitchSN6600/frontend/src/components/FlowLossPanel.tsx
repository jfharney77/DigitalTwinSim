import { useEffect, useState } from "react";
import { hostedHref } from "@twinsim/twin-ui";
import { fetchFlowLoss } from "../api";
import { useLevel } from "../level";
import type { FlowLossResponse } from "../types";

// The ride-through time as the headline, with the two least certain inputs as
// controls, above the map; the context goes under the step's description.
// Every number is the backend's (app/flowloss.py).
export function useFlowLoss(wanted: boolean) {
  const level = useLevel();
  const [data, setData] = useState<FlowLossResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    if (!wanted) return;
    fetchFlowLoss()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level, wanted]);
  return { data, error };
}

export function FlowLossHeadline({ data, error }: { data: FlowLossResponse | null; error: string | null }) {
  const [volume, setVolume] = useState<number | null>(null);
  const [headroom, setHeadroom] = useState<number | null>(null);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;
  const v = volume ?? data.defaultCoolantL;
  const h = headroom ?? data.defaultHeadroomK;
  const chosen = data.cases.find((c) => c.coolantL === v && c.headroomK === h);

  return (
    <section className="flow-loss">
      <h2 data-testid="ride-through">
        {chosen ? chosen.seconds.toFixed(1) : "—"} seconds from pump stop to shutdown
      </h2>
      <p>{data.intro}</p>
      <div className="flow-loss-controls">
        <label className="field">
          Coolant trapped in one switch
          <select data-testid="trapped-volume" value={v} onChange={(e) => setVolume(Number(e.target.value))}>
            {data.coolantOptionsL.map((x) => (
              <option key={x} value={x}>
                {x} L{x === data.defaultCoolantL ? " (NVIDIA)" : ""}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          Warming allowed before shutdown
          <select data-testid="headroom" value={h} onChange={(e) => setHeadroom(Number(e.target.value))}>
            {data.headroomOptionsK.map((x) => (
              <option key={x} value={x}>
                {x} K{x === data.defaultHeadroomK ? " (estimate)" : ""}
              </option>
            ))}
          </select>
        </label>
      </div>
      <p className="mini">
        The trace below plays the {data.defaultCoolantL} L, {data.defaultHeadroomK} K case:{" "}
        {data.defaultSeconds} s.
      </p>
    </section>
  );
}

export function FlowLossContext({ data }: { data: FlowLossResponse | null }) {
  if (!data) return null;
  return (
    <section className="flow-loss">
      <table className="branch-table">
        <caption>NVIDIA's ASIC temperature bands for the SN6000 family</caption>
        <tbody>
          {data.bands.map((b) => (
            <tr key={b.asicC}>
              <th scope="row">{b.asicC}</th>
              <td>{b.status}</td>
              <td>{b.action}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <h3>A failed fan, by comparison</h3>
      <p>{data.airCooled}</p>
      <h3>What stands in the way</h3>
      <p>
        {data.protection}{" "}
        <a href={hostedHref("PhysicsCDU", 5216, "")}>Open the CDU twin</a>
      </p>
      <p className="mini">{data.provenance}</p>
      <p className="mini">
        {data.sources.map((s) => (
          <span key={s.url} className="flow-loss-source">
            <a href={s.url} target="_blank" rel="noreferrer">
              {s.label} ↗
            </a>
          </span>
        ))}
      </p>
    </section>
  );
}
