import { useEffect, useState } from "react";
import { DEFAULT_PATH, fetchPath } from "../api";
import { useLevel } from "../level";
import type { AdapterLink, GpuLink, PathInputs, PathPlan } from "../types";
import { HopPipe } from "./HopPipe";

// The slowest hop between the two GPUs' memories. Every number is computed by
// the backend (app/pcie.py); the selects only send the inputs.

const ADAPTERS: [AdapterLink, string][] = [
  ["gen4", "Gen4 x16"],
  ["gen5", "Gen5 x16"],
  ["gen6", "Gen6 x16"],
  ["gen5-aux", "Gen5 x16 plus auxiliary x16"],
];
const GPUS: [GpuLink, string][] = [
  ["gen4", "Gen4 x16"],
  ["gen5", "Gen5 x16"],
  ["gen6", "Gen6 x16"],
];
const PAYLOADS = [0, 128, 256, 512];
const ALL_GEN6: PathInputs = {
  adapterA: "gen6",
  gpuA: "gen6",
  adapterB: "gen6",
  gpuB: "gen6",
  payloadBytes: 0,
};

export function PciePanel() {
  const [inputs, setInputs] = useState<PathInputs>(DEFAULT_PATH);
  const [plan, setPlan] = useState<PathPlan | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    let stale = false;
    fetchPath(inputs)
      .then((p) => {
        if (stale) return;
        setPlan(p);
        setError(null);
      })
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
  }, [inputs, level]);

  // #path opens the trace page at this panel.
  const ready = plan !== null;
  useEffect(() => {
    if (ready && window.location.hash === "#path") {
      document.getElementById("path")?.scrollIntoView();
    }
  }, [ready]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!plan) return null;

  const set = (patch: Partial<PathInputs>) => setInputs((i) => ({ ...i, ...patch }));

  const select = <T extends string>(
    label: string,
    value: T,
    options: [T, string][],
    onChange: (v: T) => void,
  ) => (
    <label className="field">
      {label}
      <select value={value} onChange={(e) => onChange(e.target.value as T)}>
        {options.map(([v, text]) => (
          <option key={v} value={v}>
            {text}
          </option>
        ))}
      </select>
    </label>
  );

  return (
    <section id="path" className="regcache pcie-path">
      <h2>{plan.title}</h2>
      <p>{plan.explanation}</p>
      <div className="regcache-controls">
        {select("Server A GPU link", inputs.gpuA, GPUS, (gpuA) => set({ gpuA }))}
        {select("Server A adapter link", inputs.adapterA, ADAPTERS, (adapterA) => set({ adapterA }))}
        {select("Server B adapter link", inputs.adapterB, ADAPTERS, (adapterB) => set({ adapterB }))}
        {select("Server B GPU link", inputs.gpuB, GPUS, (gpuB) => set({ gpuB }))}
        <label className="field">
          Packet headers (estimate)
          <select
            value={inputs.payloadBytes}
            onChange={(e) => set({ payloadBytes: Number(e.target.value) })}
          >
            {PAYLOADS.map((p) => (
              <option key={p} value={p}>
                {p === 0 ? "left out" : `${p}-byte payload`}
              </option>
            ))}
          </select>
        </label>
      </div>
      <button onClick={() => setInputs(ALL_GEN6)}>Gen6 everywhere</button>{" "}
      <button onClick={() => setInputs(DEFAULT_PATH)}>Gen5 GPUs, Gen6 adapters</button>
      <HopPipe plan={plan} />
      <ul>
        {plan.hops.map((h) => (
          <li key={h.id} className={h.limiting ? "limiting" : ""}>
            {h.label}: {h.gbps} Gb/s{h.limiting ? " (slowest)" : ""}
          </li>
        ))}
      </ul>
      <p className="pcie-result">
        Path ceiling <strong>{plan.pathGbps} Gb/s</strong>: {plan.tensorGb} GB
        takes <strong>{plan.transferMs} ms</strong>. At the port's{" "}
        {plan.portGbps} Gb/s it would take {plan.portMs} ms. Line rate
        used: <strong className="pcie-used">{plan.lineRateUsedPercent}%</strong>.
      </p>
      {plan.bothLinksGbps !== null && (
        <p>
          Adapter links counted together: {plan.bothLinksGbps} Gb/s with the
          port. {plan.auxNote}
        </p>
      )}
      <table className="regcache-table pcie-table">
        <caption>
          The same links on both servers
          {plan.inputs.payloadBytes
            ? `, ${plan.inputs.payloadBytes}-byte payloads`
            : ", before packet headers"}
        </caption>
        <thead>
          <tr>
            <th scope="col">Adapter link</th>
            <th scope="col">GPU link</th>
            <th scope="col">Path, Gb/s</th>
            <th scope="col">{plan.tensorGb} GB, ms</th>
          </tr>
        </thead>
        <tbody>
          {plan.table.map((r) => (
            <tr key={`${r.adapter}-${r.gpu}`}>
              <th scope="row">{r.adapterLabel}</th>
              <td>{r.gpuLabel}</td>
              <td>{r.pathGbps}</td>
              <td>{r.transferMs}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">{plan.basis}</p>
      <p className="mini">
        {plan.sources.map((s) => (
          <span key={s.url}>
            <a href={s.url} target="_blank" rel="noreferrer">
              {s.label}
            </a>
            .{" "}
          </span>
        ))}
      </p>
    </section>
  );
}
