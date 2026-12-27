import type { PowerState, SuppliesResponse, Supply, SupplyStep } from "../types";
import { PHASE_LABEL } from "./PowerCounters";

// DCI-249: which supply and cable feed the machine. The arithmetic is
// backend/app/usbc.py; this only lays it out.

function watts(n: number): string {
  return `${Number(n.toFixed(2))} W`;
}

function Fit({ headroom, over }: { headroom: number; over: number }) {
  return (
    <td className={`src-cell ${over > 0 ? "src-over" : "src-fits"}`}>
      <span className="src-main">
        {over > 0 ? `${watts(over)} short` : `fits, ${watts(headroom)} spare`}
      </span>
    </td>
  );
}

function summary(s: Supply, low: number): string {
  if (s.cableAmps === null || s.contractAmps === null) {
    return `The adapter in the trace. Its ${watts(s.sourceRatingWatts)} rating is taken at the plug.`;
  }
  return (
    `Up to ${Number(s.contractAmps.toFixed(2))} A at 20 V. The board can get ` +
    `${watts(s.boardMaxWatts)}, or ${watts(s.boardMaxLowWatts)} if the supply sits at ${low} V.`
  );
}

export function SupplyPicker({
  data,
  error,
  supplyId,
  cursor,
  trace,
  onSupply,
}: {
  data: SuppliesResponse | null;
  error: string | null;
  supplyId: string;
  cursor: number;
  trace: PowerState[];
  onSupply: (id: string) => void;
}) {
  if (error) return <div className="mini an-error">{error}</div>;
  const supply = data?.supplies.find((s) => s.id === supplyId);
  if (!data || !supply) return null;
  const usbc = supply.cableAmps !== null;
  const rows = supply.steps.filter((r: SupplyStep) => trace[r.step]?.systemWatts > 0);

  return (
    <section className="src supply" aria-labelledby="supply-title">
      <h2 id="supply-title">{data.title}</h2>
      <p>{data.intro}</p>
      <label className="field supply-field">
        Supply and cable
        <select value={supplyId} onChange={(e) => onSupply(e.target.value)}>
          {data.supplies.map((s) => (
            <option key={s.id} value={s.id}>
              {s.name}
            </option>
          ))}
        </select>
      </label>
      <p className="supply-summary" aria-live="polite">
        {summary(supply, data.lowVolts)}
      </p>
      <div className="src-scroll">
        <table>
          <thead>
            <tr>
              <th scope="col">Step of the day</th>
              {usbc ? (
                <>
                  <th scope="col">Supply at {data.nominalVolts} V</th>
                  <th scope="col">Supply at {data.lowVolts} V (estimate)</th>
                </>
              ) : (
                <th scope="col">On the adapter</th>
              )}
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.step} className={r.step === cursor ? "src-now" : ""}>
                <th scope="row">
                  {PHASE_LABEL[r.phase]}
                  <span className="src-note">
                    draws {watts(trace[r.step].systemWatts)}
                  </span>
                </th>
                <Fit headroom={r.headroomWatts} over={r.overWatts} />
                {usbc && <Fit headroom={r.headroomLowWatts} over={r.overLowWatts} />}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p>{data.caveat}</p>
      <p className="src-note">
        {data.figures.map((f) => `${f.label}: ${f.value} (${f.basis})`).join(". ")}.
        The next table compares ratings at the source and leaves the cable out.
      </p>
    </section>
  );
}
