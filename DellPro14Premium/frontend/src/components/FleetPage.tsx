import { useEffect, useRef, useState } from "react";
import { fetchFleet, postFleet } from "../api";
import { useLevel } from "../level";
import type { FleetRequest, FleetResponse, FleetRow } from "../types";

// The fleet rescue planner. Every number in the table is computed by the
// backend (app/fleet.py); the sliders only change the request.

const SHARES: { key: "provisioned" | "wifi" | "on" | "ac"; label: string }[] = [
  { key: "provisioned", label: "AMT set up (provisioned)" },
  { key: "wifi", label: "On Wi-Fi, not only cellular" },
  { key: "on", label: "Still powered on" },
  { key: "ac", label: "On the charger, if switched off" },
];

const pct = (v: number) => `${(v * 100).toFixed(1).replace(/\.0$/, "")}%`;
const num = (v: number) => v.toLocaleString("en-US");

function hours(minutes: number): string {
  return `${num(minutes)} min (${(minutes / 60).toFixed(1)} h)`;
}

const COLUMNS: { label: string; value: (r: FleetRow) => string }[] = [
  { label: "On the charger", value: (r) => pct(r.ac) },
  { label: "Reachable share", value: (r) => pct(r.reachableShare) },
  { label: "Reachable, no key", value: (r) => num(r.reachableNoKey) },
  { label: "Rescued remotely", value: (r) => num(r.rescued) },
  { label: "Shipped or visited", value: (r) => num(r.shipped) },
  { label: "Rounds", value: (r) => num(r.rounds) },
  { label: "Technician wall time", value: (r) => hours(r.wallMinutes) },
];

export function FleetPage() {
  const level = useLevel();
  const [data, setData] = useState<FleetResponse | null>(null);
  const [req, setReq] = useState<FleetRequest | null>(null);
  const [edited, setEdited] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const latest = useRef(0);

  useEffect(() => {
    const ticket = ++latest.current;
    const call = edited && req ? postFleet(req) : fetchFleet();
    call
      .then((r) => {
        if (ticket !== latest.current) return; // a newer request is out
        setData(r);
        setError(null);
        if (!edited) setReq(r.request);
      })
      .catch((e) => ticket === latest.current && setError(String(e)));
    // `req` only matters once the reader has changed something.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [level, edited, edited ? req : null]);

  const set = (patch: Partial<FleetRequest>) => {
    if (!req) return;
    setEdited(true);
    setReq({ ...req, ...patch });
  };

  const count = (v: string, max: number) =>
    Math.min(max, Math.max(1, Math.round(Number(v)) || 1));

  return (
    <>
      <div className="an-hero">
        <h2>{data?.introTitle ?? ""}</h2>
        <p>{data?.intro ?? ""}</p>
      </div>
      <div className="stage">
        {error && <div className="mini an-error">{error}</div>}
        {data && (
          <div className="an-card fleet-card">
            <table className="fleet-table">
              <thead>
                <tr>
                  <th>
                    {num(data.request.n)} laptops, {num(data.request.technicians)}{" "}
                    technicians
                  </th>
                  {data.rows.map((r) => (
                    <th key={r.id}>{r.label}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {COLUMNS.map((c) => (
                  <tr key={c.label}>
                    <td>{c.label}</td>
                    {data.rows.map((r) => (
                      <td key={r.id} data-row={r.id} data-col={c.label}>
                        {c.value(r)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="an-desc fleet-takeaway">{data.takeaway}</p>
            <p className="mini">
              One rescue costs a technician {num(data.rescueMinutes)} minutes,
              added up from the repair trace; {num(data.outOfBandMinutes)} of the
              trace's minutes are out-of-band and the hand-back is in-band.
              {data.perTechnician !== null &&
                ` By the deadline each technician finishes ${num(data.perTechnician)} rescues.`}
            </p>
            {data.caveats.map((c) => (
              <p className="mini" key={c}>
                {c}
              </p>
            ))}
          </div>
        )}
      </div>
      <aside className="controls">
        {req && (
          <>
            <section className="an-panel">
              <h2>Your fleet</h2>
              {SHARES.map((s) => (
                <label className="field" key={s.key}>
                  {s.label}: {pct(req[s.key])}
                  <input
                    type="range"
                    name={s.key}
                    min={0}
                    max={100}
                    step={1}
                    value={Math.round(req[s.key] * 100)}
                    onChange={(e) => set({ [s.key]: Number(e.target.value) / 100 })}
                  />
                </label>
              ))}
              <div className="mini">
                Each share is your fleet's number. The starting values are
                illustrative. The second column uses {pct(Math.max(req.ac, req.scriptAc))}{" "}
                on the charger, an estimate of what the sentence in the script
                achieves.
              </div>
            </section>
            <section className="an-panel">
              <h2>Encrypted drives</h2>
              <label className="field">
                Recovery key held by IT: {pct(req.keyEscrowed)}
                <input
                  type="range"
                  name="keyEscrowed"
                  min={0}
                  max={100}
                  step={1}
                  value={Math.round(req.keyEscrowed * 100)}
                  onChange={(e) => set({ keyEscrowed: Number(e.target.value) / 100 })}
                />
              </label>
              <div className="mini">
                Removing an update from the recovery menu asks for the BitLocker
                recovery key. At 100% every reachable laptop can be unlocked;
                that starting value is illustrative.
              </div>
            </section>
            <section className="an-panel">
              <h2>Your help desk</h2>
              <label className="field">
                Laptops in the boot loop
                <input
                  type="number"
                  min={1}
                  max={1000000}
                  value={req.n}
                  onChange={(e) => set({ n: count(e.target.value, 1000000) })}
                />
              </label>
              <label className="field">
                Technicians
                <input
                  type="number"
                  min={1}
                  max={10000}
                  value={req.technicians}
                  onChange={(e) => set({ technicians: count(e.target.value, 10000) })}
                />
              </label>
              <label className="field">
                Deadline
                <select
                  value={req.deadlineH ?? ""}
                  onChange={(e) =>
                    set({ deadlineH: e.target.value ? Number(e.target.value) : null })
                  }
                >
                  <option value="">None</option>
                  <option value="8">One working day (8 h)</option>
                  <option value="16">Two working days (16 h)</option>
                  <option value="40">One working week (40 h)</option>
                </select>
              </label>
              <label className="fleet-check">
                <input
                  type="checkbox"
                  checked={req.repairMinutes === 0}
                  onChange={(e) => set({ repairMinutes: e.target.checked ? 0 : null })}
                />
                Repair needs no technician time (an illustration)
              </label>
            </section>
          </>
        )}
      </aside>
    </>
  );
}
