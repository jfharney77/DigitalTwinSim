import { useState } from "react";
import { coresText, flowsText, packetsText } from "../slowPathText";
import type { SlowPathData } from "../types";

/** How long a connection must be for the free Arm cores to keep the link full.
 *  Every figure is computed by the backend (app/slowpath.py); the slider only
 *  picks a position. */
export function SlowPathPanel({ data }: { data: SlowPathData }) {
  const [frameId, setFrameId] = useState(data.defaultFrameId);
  const [packets, setPackets] = useState(data.defaultPacketsPerFlow);

  const frame = data.frames.find((f) => f.id === frameId) ?? data.frames[0];
  const found = frame.points.findIndex((p) => p.packetsPerFlow === packets);
  const index = found >= 0 ? found : frame.points.length - 1;
  const point = frame.points[index];
  const short = !point.atLineRate;
  // The gauge is the free cores; past full it stays full and the text says
  // how many times over.
  const fill = Math.min(1, point.coresNeeded / data.freeCores);
  const over = point.coresNeeded / data.freeCores;

  return (
    <section className="slowpath" aria-labelledby="slowpath-title">
      <h3 id="slowpath-title">{data.title}</h3>
      <p>{data.explain}</p>
      <div className="slowpath-inputs">
        <label className="field">
          Packets per flow: <strong>{packetsText(point.packetsPerFlow)}</strong>
          <input
            type="range"
            className="slowpath-slider"
            min={0}
            max={frame.points.length - 1}
            value={index}
            aria-valuetext={`${packetsText(point.packetsPerFlow)} packets per flow`}
            onChange={(e) => setPackets(frame.points[Number(e.target.value)].packetsPerFlow)}
          />
        </label>
        <label className="field">
          Frame size
          <select value={frame.id} onChange={(e) => setFrameId(e.target.value)}>
            {data.frames.map((f) => (
              <option key={f.id} value={f.id}>
                {f.label}
              </option>
            ))}
          </select>
        </label>
      </div>
      <div
        className="slowpath-gauge"
        role="meter"
        aria-label="Arm cores needed against cores free"
        aria-valuemin={0}
        aria-valuemax={data.freeCores}
        aria-valuenow={Math.min(point.coresNeeded, data.freeCores)}
        aria-valuetext={`${coresText(point.coresNeeded)} cores needed, ${data.freeCores} free`}
      >
        <span className={short ? "over" : ""} style={{ width: `${fill * 100}%` }} />
      </div>
      <dl className="slowpath-readout">
        <dt>Arm cores needed at line rate</dt>
        <dd className="slowpath-cores">
          {coresText(point.coresNeeded)} of {data.freeCores} free
          {short ? ` (${over.toFixed(1)} times what is free)` : ""}
        </dd>
        <dt>Delivered rate</dt>
        <dd className="slowpath-delivered">
          {point.deliveredGbps.toLocaleString("en-US", { maximumFractionDigits: 1 })} of{" "}
          {data.lineRateGbps} Gb/s
        </dd>
        <dt>New flows a second at line rate</dt>
        <dd>{flowsText(point.newFlowsPerS)}</dd>
        <dt>Packets the Arm cores see</dt>
        <dd>1 in {packetsText(point.packetsPerFlow)}</dd>
        <dt>Break-even at this frame size</dt>
        <dd className="slowpath-breakeven">
          about {frame.breakEvenPackets.toFixed(0)} packets per flow
        </dd>
      </dl>
      <p>{data.forbiddenNote}</p>
      <p className="mini">
        {data.busyCores} of {data.dpuArmCores} cores run the card's software in this trace
        (illustrative). {data.limits}
      </p>
    </section>
  );
}
