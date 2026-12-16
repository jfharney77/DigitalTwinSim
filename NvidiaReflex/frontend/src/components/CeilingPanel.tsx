import { hostedHref } from "@twinsim/twin-ui";
import type { CeilingStudy } from "../types";

// The cap table (TI-030). Every number is from the backend.

const num = (n: number) => (Number.isInteger(n) ? `${n}` : n.toFixed(2));

export function CeilingPanel({ study }: { study: CeilingStudy }) {
  return (
    <section className="ceiling-panel" aria-label="The cap at each refresh rate">
      <h3>The cap at each refresh rate</h3>
      <p>{study.summary}</p>
      <div className="ceiling-scroll">
        <table className="contract-table">
          <thead>
            <tr>
              <th>Display</th>
              <th>Cap (estimate)</th>
              <th>Frames a second, off and capped</th>
              <th>Frames given up</th>
              <th>Wait removed</th>
              <th>Click to photons sooner by</th>
            </tr>
          </thead>
          <tbody>
            {study.rows.map((r) => (
              <tr key={r.refreshHz} data-hz={r.refreshHz}>
                <td>{r.refreshHz} Hz</td>
                <td>{r.capFps}</td>
                <td>
                  {num(r.vsyncFps)} and {num(r.reflexFps)}
                </td>
                <td>{num(r.framesGivenUp)}</td>
                <td>{num(r.waitRemovedMs)} ms</td>
                <td>{num(r.savedMs)} ms</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mini">
        Cap rule: {study.capRule}. {study.modelNote}
      </p>
      <p className="mini">
        {study.rangeNote}{" "}
        <a href={hostedHref("NvidiaGSync", 5278, "#lab=cap-under-the-ceiling")}>
          Open the G-SYNC cap lab
        </a>
      </p>
    </section>
  );
}
