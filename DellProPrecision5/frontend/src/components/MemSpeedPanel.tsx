import type { MemSpeedResponse } from "../types";
import { oneFaultText, passText, penaltyText, timesText } from "../memSpeedText";

// What 8533 MT/s costs against soldered memory, beside what paging costs
// (DCI-330). Every figure comes from the backend's /api/memspeed.

export function MemSpeedPanel({ data }: { data: MemSpeedResponse }) {
  return (
    <section className="fit memspeed">
      <h3>{data.title}</h3>
      <p>{data.intro}</p>
      <div className="fit-scroll">
        <table className="fit-table memspeed-peers">
          <caption>Transfer rate and peak bandwidth ({data.busBits}-bit bus)</caption>
          <thead>
            <tr>
              <th scope="col">Memory</th>
              <th scope="col">Rate</th>
              <th scope="col">Peak</th>
              <th scope="col">Against this module</th>
            </tr>
          </thead>
          <tbody>
            {data.peers.map((p) => (
              <tr key={`${p.label}-${p.mtps}`} className={p.isThisModule ? "fit-own" : undefined}>
                <th scope="row">
                  {p.label}
                  <span>{p.capacity}</span>
                </th>
                <td>{p.mtps} MT/s</td>
                <td>{p.peakGbPerS.toFixed(1)} GB/s</td>
                <td>{penaltyText(p)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="fit-scroll">
        <table className="fit-table memspeed-work">
          <caption>The most a job slows on the module, against soldered 9600 MT/s</caption>
          <thead>
            <tr>
              <th scope="col">Job</th>
              <th scope="col">Time waiting on memory</th>
              <th scope="col">Slower by at most</th>
            </tr>
          </thead>
          <tbody>
            {data.workloads.map((w) => (
              <tr key={w.label}>
                <th scope="row">{w.label}</th>
                <td>
                  {Math.round(w.memoryShare * 100)}%
                  {w.shareIsEstimate && <span>estimate</span>}
                </td>
                <td>{w.rateLossPercent.toFixed(1)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="fit-scroll">
        <table className="fit-table memspeed-pass">
          <caption>
            One pass over the {data.workingSetGb} GB working set, paging at an
            assumed {data.ssdFaultGbPerS.toFixed(1)} GB/s
          </caption>
          <thead>
            <tr>
              <th scope="col">Memory</th>
              <th scope="col">On the SSD</th>
              <th scope="col">One pass</th>
              <th scope="col">Against 64 GB on this module</th>
              <th scope="col">
                One 4 KiB fault at a time ({data.ssdOneFaultGbPerS.toFixed(2)} GB/s)
              </th>
            </tr>
          </thead>
          <tbody>
            {data.passes.map((row) => (
              <tr key={row.label} className={row.soldered ? undefined : "fit-own"}>
                <th scope="row">{row.label}</th>
                <td>{row.pagedGb} GB</td>
                <td>{passText(row)}</td>
                <td>{timesText(row)}</td>
                <td>{oneFaultText(row)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="fit-note">{data.note}</p>
    </section>
  );
}
