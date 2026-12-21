import { useEffect, useState } from "react";
import { fetchNicFault, fetchNicFaultTable } from "../api";
import { CHOICE_LABEL, breakEvenText, hours, percent, verdict } from "../nicFault";
import type { NicFaultAnswer, NicFaultRequest, NicFaultTable } from "../types";

// One dead SuperNIC (DCI-344): run on seven ports, restart on a spare node,
// or stop for a tray swap. Every number comes from backend/app/nicfault.py
// and every input is the reader's own estimate.

const START: NicFaultRequest = {
  phi: 0.25,
  overlap: false,
  split: "fixed",
  windowH: 12,
  restartH: 0.5,
  trayH: 4,
  abortH: 0,
  spare: true,
};

function Hours({
  label,
  value,
  max,
  step,
  onChange,
}: {
  label: string;
  value: number;
  max: number;
  step: number;
  onChange: (v: number) => void;
}) {
  return (
    <label className="nf-row">
      <span>{label}</span>
      <input
        type="number"
        min={0}
        max={max}
        step={step}
        value={value}
        onChange={(e) => {
          const v = Number(e.target.value);
          if (Number.isFinite(v)) onChange(Math.min(max, Math.max(0, v)));
        }}
      />
    </label>
  );
}

export function NicFaultPanel() {
  const [req, setReq] = useState<NicFaultRequest>(START);
  const [answer, setAnswer] = useState<NicFaultAnswer | null>(null);
  const [table, setTable] = useState<NicFaultTable | null>(null);
  const [error, setError] = useState<string | null>(null);
  const set = (patch: Partial<NicFaultRequest>) => setReq((r) => ({ ...r, ...patch }));

  useEffect(() => {
    fetchNicFaultTable()
      .then(setTable)
      .catch((e) => setError(String(e)));
  }, []);

  useEffect(() => {
    let live = true;
    fetchNicFault(req)
      .then((a) => live && (setAnswer(a), setError(null)))
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [req]);

  return (
    <section className="an-panel nic-fault">
      <h2>Run degraded or repair now</h2>
      <p className="mini">
        GPU 5&apos;s SuperNIC is dead, and replacing it takes the tray with
        all eight GPUs. Every setting below is yours to change; none is a
        Dell or NVIDIA figure.
      </p>
      <label className="nf-row">
        <span>cross-server share of a step: {Math.round(req.phi * 100)}%</span>
        <input
          type="range"
          min={0}
          max={0.6}
          step={0.05}
          value={req.phi}
          onChange={(e) => set({ phi: Number(e.target.value) })}
          aria-label="share of a training step spent on cross-server communication"
        />
      </label>
      <label className="nf-row">
        <span>communication overlaps compute</span>
        <input
          type="checkbox"
          checked={req.overlap}
          onChange={(e) => set({ overlap: e.target.checked })}
        />
      </label>
      <label className="nf-row">
        <span>payload over seven ports</span>
        <select
          value={req.split}
          onChange={(e) => set({ split: e.target.value as NicFaultRequest["split"] })}
        >
          <option value="fixed">one port doubled</option>
          <option value="even">re-cut evenly (8/7)</option>
        </select>
      </label>
      <Hours label="hours to the next window" value={req.windowH} max={720} step={0.5} onChange={(v) => set({ windowH: v })} />
      <Hours label="restart from checkpoint, hours" value={req.restartH} max={48} step={0.1} onChange={(v) => set({ restartH: v })} />
      <Hours label="tray out, back and burn-in, hours" value={req.trayH} max={168} step={0.5} onChange={(v) => set({ trayH: v })} />
      <Hours label="rebuilding the job on seven ports, hours" value={req.abortH} max={48} step={0.1} onChange={(v) => set({ abortH: v })} />
      <label className="nf-row">
        <span>a spare node is free</span>
        <input
          type="checkbox"
          checked={req.spare}
          onChange={(e) => set({ spare: e.target.checked })}
        />
      </label>
      {error && <div className="mini an-error">{error}</div>}
      {answer && (
        <>
          <div className="stat">
            <span>step time on seven ports (healthy = 1)</span>
            <span className="nf-slowdown">{answer.slowdown.toFixed(2)}</span>
          </div>
          <div className="stat">
            <span>job time lost while degraded</span>
            <span className="nf-loss">{percent(answer.lossRate)}</span>
          </div>
          <h3>Job-hours each choice costs</h3>
          {answer.choices.map((c) => (
            <div className="stat nf-choice" key={c.id} data-choice={c.id}>
              <span>
                {CHOICE_LABEL[c.id]}
                {c.id === answer.best ? " (lowest)" : ""}
              </span>
              <span>{c.available ? hours(c.costH) : "no spare"}</span>
            </div>
          ))}
          <p className="nf-verdict">{verdict(answer)}</p>
          <div className="stat">
            <span>a spare node pays off</span>
            <span>{breakEvenText(answer.breakEvenSpareH)}</span>
          </div>
          <div className="stat">
            <span>a tray swap with no spare pays off</span>
            <span>{breakEvenText(answer.breakEvenTrayH)}</span>
          </div>
          {answer.noLossCeiling !== null && (
            <p className="mini">
              With full overlap nothing is lost until the cross-server share
              passes {percent(answer.noLossCeiling)} of the step.
            </p>
          )}
        </>
      )}
      {table && (
        <>
          <h3>Worked table</h3>
          <p className="mini">
            No overlap, one port doubled, restart {hours(table.defaults.restartH)},
            tray swap {hours(table.defaults.trayH)}. Estimates.
          </p>
          <table className="nf-table">
            <thead>
              <tr>
                <th scope="col">share</th>
                <th scope="col">lost</th>
                <th scope="col">spare pays off</th>
                <th scope="col">tray swap pays off</th>
              </tr>
            </thead>
            <tbody>
              {table.rows.map((r) => (
                <tr key={r.phi}>
                  <td>{Math.round(r.phi * 100)}%</td>
                  <td>{percent(r.lossRate)}</td>
                  <td>{r.breakEvenSpareH === null ? "never" : hours(r.breakEvenSpareH)}</td>
                  <td>{r.breakEvenTrayH === null ? "never" : hours(r.breakEvenTrayH)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <ul className="mini nf-notes">
            {table.notes.map((n) => (
              <li key={n}>{n}</li>
            ))}
          </ul>
          <p className="mini">
            {table.sources.map((s) => (
              <span key={s.url}>
                <a href={s.url} target="_blank" rel="noreferrer">
                  {s.label}
                </a>
                .{" "}
              </span>
            ))}
          </p>
        </>
      )}
    </section>
  );
}
