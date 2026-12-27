import { useEffect, useRef, useState } from "react";
import { fetchAllToAll } from "../api";
import type { AllToAllResponse } from "../types";

const pct = (s: number) => `${Math.round(s * 100)}%`;

// DCI-270: one mixture-of-experts all-to-all, as bytes per pair of GPUs, and
// how long it takes on this mesh and on a hypothetical equal-bandwidth switch.
export function AllToAllPanel({ level }: { level: number }) {
  const [data, setData] = useState<AllToAllResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [kind, setKind] = useState("permutation");
  const [skew, setSkew] = useState(0.5);
  const root = useRef<HTMLElement>(null);

  useEffect(() => {
    let live = true;
    fetchAllToAll()
      .then((d) => {
        if (!live) return;
        setData(d);
        setError(null);
      })
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [level]);

  // #alltoall opens the page at this panel.
  const ready = data !== null;
  useEffect(() => {
    if (ready && window.location.hash === "#alltoall") root.current?.scrollIntoView();
  }, [ready]);

  if (error) return <div className="mini an-error">{error}</div>;
  const pattern = data?.patterns.find((p) => p.id === kind);
  const c = pattern?.cases.find((x) => x.skew === skew);
  if (!data || !pattern || !c) return null;

  const sent = c.megabytes.flatMap((row, i) => row.filter((_, j) => j !== i));
  const most = Math.max(...sent);
  const even = Math.min(...sent) === most;

  return (
    <section className="a2a" ref={root} aria-labelledby="a2a-title">
      <h2 id="a2a-title">Mixture-of-experts traffic on the mesh</h2>
      <p>
        Every GPU holds {data.gigabytesPerGpu} GB of tokens and sends each one to the GPU
        that holds its expert. Suppose half of every GPU's tokens go to one neighbour, a
        different neighbour for each GPU. The load per GPU is perfectly even. Why does it
        take about four times as long as on a switch with the same bandwidth?
      </p>
      <div className="btnrow" role="group" aria-label="Kind of skew">
        {data.patterns.map((p) => (
          <button
            key={p.id}
            className={p.id === kind ? "primary" : ""}
            aria-pressed={p.id === kind}
            onClick={() => setKind(p.id)}
          >
            {p.label}
          </button>
        ))}
      </div>
      <div className="btnrow" role="group" aria-label="Share of tokens skewed">
        <span className="mini">Tokens skewed</span>
        {pattern.cases.map((x) => (
          <button
            key={x.skew}
            className={x.skew === skew ? "primary" : ""}
            aria-pressed={x.skew === skew}
            onClick={() => setSkew(x.skew)}
          >
            {pct(x.skew)}
          </button>
        ))}
      </div>
      <p className="a2a-result" aria-live="polite">
        <strong>
          This mesh: {c.meshMs.toFixed(2)} ms. A hypothetical switch with the same
          bandwidth per GPU: {c.switchMs.toFixed(2)} ms.
        </strong>{" "}
        {c.ratio === 1
          ? "The two take the same time."
          : `The mesh takes ${c.ratio.toFixed(2)} times as long.`}
      </p>
      <p>{pattern.explanation}</p>
      <div className="split-scroll">
        <table className="a2a-grid">
          <caption>
            Megabytes from each GPU (row) to each GPU (column). Outlined cells are the
            fullest links, which set the mesh's time
            {even ? "; here every link is equally full" : ""}. Grey cells stay on the same GPU.
          </caption>
          <thead>
            <tr>
              <th scope="col">From</th>
              {c.megabytes.map((_, j) => (
                <th scope="col" key={j}>
                  to {j + 1}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {c.megabytes.map((row, i) => (
              <tr key={i}>
                <th scope="row">GPU {i + 1}</th>
                {row.map((mb, j) => (
                  <td
                    key={j}
                    className={i === j ? "a2a-home" : mb === most ? "a2a-slowest" : ""}
                    style={
                      i === j
                        ? undefined
                        : {
                            background: `color-mix(in srgb, var(--dell-blue, #0672cb) ${Math.round((mb / 1000 / data.gigabytesPerGpu) * 35)}%, transparent)`,
                          }
                    }
                  >
                    {Math.round(mb)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="mini">
        One link carries {data.linkGbpsEachWay} GB/s each way; a GPU's seven carry{" "}
        {data.gpuGbpsEachWay}. {data.assumption}
      </div>
    </section>
  );
}
