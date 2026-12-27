import { useEffect, useState } from "react";
import { fetchLayouts } from "../api";
import { useLevel } from "../level";
import type { LayoutsResponse } from "../types";

// Every memory configuration Dell's manual lists, as bandwidth and a graphics
// name, with the twin's two what-ifs marked.

export function LayoutsPage() {
  const [data, setData] = useState<LayoutsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    fetchLayouts()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);

  return (
    <div className="layouts-page">
      <div className="an-hero">
        <h2>What Dell lists</h2>
        <p>{data?.lead ?? ""}</p>
      </div>
      {error && <div className="mini an-error">{error}</div>}
      {data && (
        <>
          <section className="an-card layout-findings">
            {data.findings.map((f) => (
              <div className="stat" key={f.label}>
                <span>{f.label}</span>
                <span>{f.value}</span>
              </div>
            ))}
          </section>
          <section className="an-card layouts-table">
            <h3>Memory configurations</h3>
            <table className="fit-table">
              <thead>
                <tr>
                  <th scope="col">Modules</th>
                  <th scope="col">Type and rate</th>
                  <th scope="col">Chassis</th>
                  <th scope="col">Peak</th>
                  <th scope="col">Graphics name</th>
                  <th scope="col">Ridge point</th>
                  <th scope="col">Pass at {data.workloadFlopPerByte} FLOP/B</th>
                  <th scope="col">In Dell's manual</th>
                </tr>
              </thead>
              <tbody>
                {data.rows.map((r) => (
                  <tr key={r.id} className={r.listedByDell ? "" : "layout-what-if"}>
                    <td>{r.layout}</td>
                    <td>
                      {r.memoryType}, {r.speedMts} MT/s
                    </td>
                    <td>{r.chassis}</td>
                    <td>{r.peakGbps} GB/s</td>
                    <td>{r.graphicsBrand}</td>
                    <td>{r.ridgeFlopPerByte} FLOP/B</td>
                    <td>{r.attainableGflops} GFLOP/s</td>
                    <td>
                      {r.listedByDell ? (r.note ? `Yes, ${r.note}` : "Yes") : "No: the twin's what-if"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="mini">{data.estimateNote}</p>
          </section>
          <section className="an-card">
            <h3>Where the sources differ</h3>
            {data.conflicts.map((t) => (
              <p key={t}>{t}</p>
            ))}
          </section>
          <section className="an-card">
            <h3>What was not read</h3>
            {data.notRead.map((t) => (
              <p key={t}>{t}</p>
            ))}
          </section>
          <section className="an-card">
            <h3>Sources</h3>
            {data.sources.map((s) => (
              <p key={s.url}>
                <a href={s.url} target="_blank" rel="noreferrer">
                  {s.label}
                </a>
              </p>
            ))}
          </section>
        </>
      )}
    </div>
  );
}
