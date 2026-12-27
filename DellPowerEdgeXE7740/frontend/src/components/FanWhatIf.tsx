import { useState } from "react";
import type { FanModel } from "../types";
import { fanEstimate, nameplateHeadroom } from "../fanEstimate";
import { headroomText, watts } from "../gridBars";

const CAP_STEP = 5;
const MIN_CAP = 300;

// What the GPU fans might really draw (DCI-244). An estimate, kept apart from
// the nameplate budget: it never changes the walk above it.
export function FanWhatIf({ model }: { model: FanModel }) {
  const [inlet, setInlet] = useState(model.calInletC);
  const [cap, setCap] = useState(model.wideCapWatts);

  const wideW = model.wideCards * cap;
  const narrowW = model.narrowCards * model.narrowCapWatts;
  const builds = [
    { name: `${model.wideCards} cards at ${cap} W`, w: wideW, e: fanEstimate(model, wideW, inlet) },
    {
      name: `${model.narrowCards} cards at ${model.narrowCapWatts} W`,
      w: narrowW,
      e: fanEstimate(model, narrowW, inlet),
    },
  ];
  const fit = model.caps[inlet - model.capsFromInletC] ?? MIN_CAP;
  const fitStep = Math.floor(fit / CAP_STEP) * CAP_STEP;
  const orOver = (w: number | null) => (w === null ? "no figure" : watts(w));

  return (
    <section className="fan-whatif" aria-labelledby="fan-whatif-title">
      <h2 id="fan-whatif-title">What if the fans slowed down? (estimate)</h2>
      <p>{model.intro}</p>
      <div className="fan-inputs">
        <label className="field">
          Inlet air: {inlet} °C
          <input
            type="range"
            min={model.capsFromInletC}
            max={model.capsFromInletC + model.caps.length - 1}
            value={inlet}
            onChange={(e) => setInlet(Number(e.target.value))}
          />
        </label>
        <label className="field">
          Power cap on each double-wide card: {cap} W
          <input
            type="range"
            min={MIN_CAP}
            max={model.wideCapWatts}
            step={CAP_STEP}
            value={cap}
            onChange={(e) => setCap(Number(e.target.value))}
          />
        </label>
      </div>
      <div className="pop-switch">
        <button onClick={() => setCap(fitStep)}>Use a cap that fits</button>
        <button onClick={() => setCap(model.wideCapWatts)}>Remove the cap</button>
      </div>
      <div className="fan-table">
        <table>
          <thead>
            <tr>
              <th scope="col">After a grid loss at 208 V</th>
              {builds.map((b, i) => (
                <th scope="col" key={i}>{b.name}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            <tr>
              <th scope="row">Airflow needed, of full</th>
              {builds.map((b, i) => (
                <td key={i}>{Math.round(b.e.airflow * 100)}%</td>
              ))}
            </tr>
            <tr>
              <th scope="row">Fans, estimate</th>
              {builds.map((b, i) => (
                <td key={i}>{orOver(b.e.fanW)}</td>
              ))}
            </tr>
            <tr>
              <th scope="row">GPU zone load, estimate</th>
              {builds.map((b, i) => (
                <td key={i}>{orOver(b.e.loadW)}</td>
              ))}
            </tr>
            <tr>
              <th scope="row">Headroom, estimate</th>
              {builds.map((b, i) => (
                <td key={i} className="fan-headroom">
                  {b.e.headroomW === null ? "fans cannot carry the heat" : headroomText(b.e.headroomW)}
                </td>
              ))}
            </tr>
            <tr>
              <th scope="row">Headroom at Dell's fan figure</th>
              {builds.map((b, i) => (
                <td key={i}>{headroomText(nameplateHeadroom(model, b.w))}</td>
              ))}
            </tr>
          </tbody>
        </table>
      </div>
      <p>
        One grid then delivers {watts(model.guaranteedWatts)}. At {inlet} °C the
        largest cap that fits is about {fit} W a card. {model.reading}
      </p>
      <p className="mini">{model.caveat}</p>
    </section>
  );
}
