import { useEffect, useState } from "react";
import { fetchLoad } from "../api";
import { useLevel } from "../level";
import { longestLine, pickCase, seconds, stageShares, tableRows } from "../loadPick";
import type { LoadResponse } from "../types";

// DCI-279: where the map stage's 240 s comes from. The reader picks how the
// software reads the model and how the drives are laid out; every figure is
// read from GET /api/load. The trace on the page does not change: it plays
// the default row.

export function LoadPanel() {
  const level = useLevel();
  const [data, setData] = useState<LoadResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loader, setLoader] = useState<string | null>(null);
  const [layout, setLayout] = useState<string | null>(null);
  const [drop, setDrop] = useState(true);
  useEffect(() => {
    fetchLoad()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);
  if (error) return <div className="an-panel mini">Load check unavailable: {error}</div>;
  if (!data) return null;
  const base = data.cases.find((c) => c.id === data.defaultId) ?? data.cases[0];
  const c = pickCase(data.cases, loader ?? base.loader, layout ?? base.layout, drop) ?? base;
  return (
    <div className="an-panel load-panel">
      <h2>{data.title}</h2>
      <p className="mini">{data.summary}</p>
      <fieldset className="load-ctl">
        <legend>How the software reads the model</legend>
        {data.loaders.map((o) => (
          <label key={o.id}>
            <input
              type="radio"
              name="load-loader"
              checked={c.loader === o.id}
              onChange={() => setLoader(o.id)}
            />{" "}
            {o.label}
          </label>
        ))}
      </fieldset>
      <fieldset className="load-ctl">
        <legend>Where the model is stored</legend>
        {data.layouts.map((o) => (
          <label key={o.id}>
            <input
              type="radio"
              name="load-layout"
              checked={c.layout === o.id}
              onChange={() => setLayout(o.id)}
            />{" "}
            {o.label}
          </label>
        ))}
      </fieldset>
      <label className="load-drop">
        <input type="checkbox" checked={drop} onChange={(e) => setDrop(e.target.checked)} /> drop
        cached pages once they are copied
      </label>
      <div className="stat">
        <span>model load</span>
        <span className="load-seconds">
          {c.loadSeconds.toFixed(1)} s at {c.rateGbps} GB/s
        </span>
      </div>
      <div className="stat">
        <span>set by</span>
        <span>{c.loadBoundLabel}</span>
      </div>
      <div className="stat">
        <span>drives can stream</span>
        <span>{c.drivesGbps} GB/s (estimate)</span>
      </div>
      <div className="stat">
        <span>LPDDR5X at its peak</span>
        <span className={c.fits ? "" : "load-over"}>
          {c.lpddrPeakGb} of {data.poolGb} GB,{" "}
          {c.fits
            ? c.lpddrMarginGb === 0
              ? "fits with nothing to spare"
              : "fits"
            : `does not fit, ${-c.lpddrMarginGb} GB over`}
        </span>
      </div>
      <div className="stat">
        <span>first token at</span>
        <span>{seconds(c.firstTokenSeconds)}</span>
      </div>
      <div
        className="load-stages"
        role="img"
        aria-label={`Waits before the first token: ${c.stages
          .map((s) => `${s.label} ${s.seconds} seconds`)
          .join(", ")}`}
      >
        {stageShares(c).map((s) => (
          <div key={s.phase} className={`load-stage${s.phase === c.longestStage ? " longest" : ""}`}>
            <span className="load-stage-name">{s.label}</span>
            <span className="load-stage-track">
              <span
                className={`load-stage-bar${s.phase === "map" ? " is-load" : ""}`}
                style={{ width: `${Math.max(1, 100 * s.frac)}%` }}
              />
            </span>
            <span className="load-stage-s">{seconds(s.seconds)}</span>
          </div>
        ))}
      </div>
      <p className="mini load-longest">{longestLine(c)}</p>
      <table className="circuit-table load-table">
        <thead>
          <tr>
            <th>loader and layout</th>
            <th>load</th>
            <th>peak, pages dropped</th>
            <th>peak, pages kept</th>
          </tr>
        </thead>
        <tbody>
          {tableRows(data).map((r) => (
            <tr key={r.id}>
              <th scope="row">
                {r.loader}. {r.layout}.
              </th>
              <td>{seconds(r.drop.loadSeconds)}</td>
              <td className={r.drop.fits ? "" : "over"}>
                {r.drop.lpddrPeakGb} GB, {r.drop.fits ? "fits" : "does not fit"}
              </td>
              <td className={r.keep.fits ? "" : "over"}>
                {r.keep.lpddrPeakGb} GB, {r.keep.fits ? "fits" : "does not fit"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">{data.memoryNote}</p>
      <p className="mini">Estimates behind these figures:</p>
      <ul className="mini placement-estimates">
        {data.estimates.map((e) => (
          <li key={e}>{e}</li>
        ))}
      </ul>
      <p className="mini">
        <a href={data.sourceUrl} target="_blank" rel="noreferrer">
          {data.sourceLabel}
        </a>{" "}
        A PCIe Gen5 x4 link carries {data.linkGbps} GB/s by arithmetic.
      </p>
    </div>
  );
}
