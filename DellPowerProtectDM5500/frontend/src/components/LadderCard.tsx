import { useState } from "react";
import type { Arithmetic } from "../types";
import { ladderCells, planFor } from "../slots";
import { BuildsTable } from "./BuildsTable";

const W = 560;
const ZONES = ["Server, 24 TB", "Full server", "+1 enclosure", "+2", "+3"];

// What it takes to reach a size the reader picks, read off the ladder the
// backend serves; then the builds behind it.
export function LadderCard({ arithmetic }: { arithmetic: Arithmetic }) {
  const a = arithmetic;
  const [wanted, setWanted] = useState(25);
  const plan = planFor(wanted, a.ladder);
  const cells = ladderCells(a.ladder, W);
  const set = (v: number) =>
    setWanted(Number.isFinite(v) ? Math.max(1, Math.min(a.maxLicenceTb, Math.round(v))) : 1);
  const zoneMid = (z: number) => {
    const mine = cells.filter((c) => c.zone === z);
    return (mine[0].x + mine[mine.length - 1].x + mine[mine.length - 1].w) / 2;
  };
  return (
    <div className="an-card budget-card ladder-card">
      <h2>What it takes to reach a size</h2>
      <div className="ports-inputs">
        <label className="ports-field ladder-range">
          <span>Backups to keep, in TB after deduplication</span>
          <input
            type="range" min={1} max={a.maxLicenceTb} value={wanted}
            onChange={(e) => set(Number(e.target.value))}
          />
        </label>
        <label className="ports-field">
          <span>TB</span>
          <input
            type="number" min={1} max={a.maxLicenceTb} value={wanted}
            onChange={(e) => set(Number(e.target.value))}
          />
        </label>
      </div>
      <svg
        className="ladder-track"
        viewBox={`0 0 ${W + 20} 76`}
        role="img"
        aria-label={`${a.ladder.length} licence sizes from ${a.defaultLicenceTb} to ${a.maxLicenceTb} terabytes. ${
          plan ? `${wanted} terabytes needs the ${plan.rung.tb} terabyte licence.` : ""
        }`}
      >
        <g transform="translate(10 0)">
          {ZONES.map((z, i) => (
            <text key={z} x={zoneMid(i)} y={13} textAnchor="middle" className="ladder-note">
              {i === 0 ? "24 TB" : z}
            </text>
          ))}
          {cells.map((c) => (
            <rect
              key={c.tb}
              className={`rung rung-zone-${c.zone % 2}${plan && c.tb <= plan.rung.tb ? " rung-on" : ""}`}
              x={c.x + 1} y={22} width={c.w - 2} height={20} rx={2}
            />
          ))}
          <line
            className="ladder-want"
            x1={(wanted / a.maxLicenceTb) * W} x2={(wanted / a.maxLicenceTb) * W} y1={18} y2={48}
          />
          {[24, 96, 144, 192, 240, 256].map((tb) => {
            const c = cells.find((x) => x.tb === tb)!;
            return (
              <text
                key={tb} x={c.x + c.w} y={64}
                textAnchor={tb === a.maxLicenceTb ? "end" : "middle"}
                dx={tb === a.maxLicenceTb ? 6 : tb === 240 ? -4 : 0}
              >
                {tb}
              </text>
            );
          })}
        </g>
      </svg>
      {plan && (
        <>
          <dl className="budget-figures" aria-live="polite">
            <div>
              <dt>Licence to buy</dt>
              <dd className="plan-licence">{plan.rung.tb} TB</dd>
            </div>
            <div>
              <dt>Licence steps in all</dt>
              <dd>{plan.steps}</dd>
            </div>
            <div>
              <dt>Drives fitted</dt>
              <dd className="plan-raw">{plan.rung.rawTb} TB</dd>
            </div>
            <div>
              <dt>Licensed and not needed</dt>
              <dd>{plan.unusedTb} TB</dd>
            </div>
          </dl>
          <p className="plan-parts">
            {plan.parts.length === 0
              ? "The 24 TB server covers it. Slot 3 stays blank and no parts are added."
              : `Beyond the 24 TB server: ${plan.parts.join(", ")}.`}
          </p>
        </>
      )}
      <p className="mini">
        Each cell is one licence, as wide as the terabytes it adds. They are{" "}
        {a.licenceStepTb} TB wide until the last, which is{" "}
        {a.ladder[a.ladder.length - 1].stepTb}, because {a.maxLicenceTb} does not divide by{" "}
        {a.licenceStepTb}. Try 24 and then 25: one more terabyte brings in the cache SSD and
        ten drives.
      </p>

      <h3>The builds behind the ladder</h3>
      <div className="budget-scroll">
        <BuildsTable builds={a.builds} />
      </div>
      <p className="mini">
        {a.note} The first two enclosures add 48 TB each and the third adds 64, from identical
        drives, and Dell does not say why. Cache per terabyte is the server's SSDs over the
        allowance; the enclosures hold hard drives only.
      </p>
    </div>
  );
}
