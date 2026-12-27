import { useState } from "react";
import type { MemoryBuild } from "../api";
import type { TrainingCase, TrainingResponse } from "../types";

const rankName = (ranks: number) => (ranks === 1 ? "single-rank" : "dual-rank");

const buildName = (c: TrainingCase) => `${c.dimms} ${rankName(c.ranksPerDimm)}`;

// The memory fitted sets the length of the training step (DCI-260). Every
// time comes from GET /api/training; only the yearly sum is done here.
export function TrainingPanel({
  training,
  build,
  onChange,
}: {
  training: TrainingResponse;
  build: MemoryBuild;
  onChange: (b: MemoryBuild) => void;
}) {
  const [reboots, setReboots] = useState(training.rebootsPerYear);
  const isFitted = (c: TrainingCase) =>
    c.dimms === build.dimms && c.ranksPerDimm === build.ranks;
  const fitted = training.cases.find(isFitted);
  if (!fitted) return null;
  const minutes = (reboots * (fitted.fullSeconds - fitted.savedSeconds)) / 60;
  return (
    <section className="an-panel training-panel">
      <h2>Memory fitted</h2>
      <label className="field">
        DIMMs
        <select
          value={`${build.dimms}-${build.ranks}`}
          onChange={(e) => {
            const [dimms, ranks] = e.target.value.split("-").map(Number);
            onChange({ ...build, dimms, ranks });
          }}
        >
          {training.cases.map((c) => (
            <option key={buildName(c)} value={`${c.dimms}-${c.ranksPerDimm}`}>
              {buildName(c)}
            </option>
          ))}
        </select>
      </label>
      <label className="training-saved">
        <input
          type="checkbox"
          checked={build.warm}
          onChange={(e) => onChange({ ...build, warm: e.target.checked })}
        />
        Reuse saved training (memory unchanged)
      </label>
      <p className="training-now">
        Training takes about{" "}
        <strong>{build.warm ? fitted.savedSeconds : fitted.fullSeconds} s</strong>{" "}
        (estimate).
      </p>
      <table>
        <thead>
          <tr>
            <th scope="col">DIMMs</th>
            <th scope="col">Ranks per channel</th>
            <th scope="col">Full</th>
            <th scope="col">Saved</th>
          </tr>
        </thead>
        <tbody>
          {training.cases.map((c) => (
            <tr key={buildName(c)} className={isFitted(c) ? "fitted" : ""}>
              <th scope="row">{buildName(c)}</th>
              <td>{c.ranksPerChannel}</td>
              <td>{c.fullSeconds} s</td>
              <td>{c.savedSeconds} s</td>
            </tr>
          ))}
        </tbody>
      </table>
      <label className="field">
        Reboots a year
        <input
          type="number"
          min={0}
          max={365}
          value={reboots}
          onChange={(e) =>
            setReboots(
              Math.min(365, Math.max(0, Math.round(Number(e.target.value) || 0))),
            )
          }
        />
      </label>
      <p className="training-year">
        Reusing saved training on every reboot saves this server about{" "}
        <strong>{minutes.toFixed(minutes < 10 ? 1 : 0)} minutes</strong> a year.
      </p>
      <p className="mini">
        Channels train at the same time and the ranks on one channel take
        turns, so the fullest channel sets the wait. Changing a DIMM brings
        back the full run. {training.note}
      </p>
    </section>
  );
}
