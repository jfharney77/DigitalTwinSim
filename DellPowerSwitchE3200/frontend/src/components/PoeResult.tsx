import type { BundleState, PoeReport, PortPlan } from "../types";

const WHY: Record<Exclude<PortPlan["limitedBy"], "">, string> = {
  budget: "the supplies' budget",
  bundle: "its bundle's temperature",
  current: "the class's current allocation",
};

const watts = (w: number) => `${Math.round(w).toLocaleString()} W`;
const className = (c: number) => (c === 0 ? "off" : `Class ${c}`);

/** 1,2,3,7 -> "1-3, 7" */
function ranges(ports: number[]): string {
  const out: string[] = [];
  let start = ports[0];
  for (let i = 1; i <= ports.length; i++) {
    if (ports[i] !== ports[i - 1] + 1) {
      const end = ports[i - 1];
      out.push(start === end ? `${start}` : `${start}-${end}`);
      start = ports[i];
    }
  }
  return out.join(", ");
}

function turnedDown(ports: PortPlan[]) {
  const groups = new Map<string, { label: string; ports: number[] }>();
  for (const p of ports) {
    if (!p.limitedBy) continue;
    const label = `asked for ${className(p.requestedClass)}, got ${className(
      p.grantedClass,
    )}, limited by ${WHY[p.limitedBy]}`;
    const g = groups.get(label) ?? { label, ports: [] };
    g.ports.push(p.port);
    groups.set(label, g);
  }
  return [...groups.values()];
}

/** Sourced watts split between the devices and the cable, against the budget. */
function WattBar({ report }: { report: PoeReport }) {
  const { pdTotalW, cableTotalW, budgetW } = report.plan;
  const x = (w: number) => (budgetW > 0 ? (600 * w) / budgetW : 0);
  return (
    <svg
      viewBox="0 0 600 46"
      role="img"
      aria-label={`${watts(pdTotalW)} at the devices and ${watts(
        cableTotalW,
      )} in the cable, of a ${watts(budgetW)} budget`}
    >
      <rect className="poe-free" x={0} y={0} width={600} height={22} />
      <rect className="poe-devices" x={0} y={0} width={x(pdTotalW)} height={22} />
      <rect
        className="poe-cable"
        x={x(pdTotalW)}
        y={0}
        width={x(cableTotalW)}
        height={22}
      />
      <text x={0} y={40}>
        devices {watts(pdTotalW)}
      </text>
      <text x={300} y={40} textAnchor="middle">
        cable {watts(cableTotalW)}
      </text>
      <text x={600} y={40} textAnchor="end">
        budget {watts(budgetW)}
      </text>
    </svg>
  );
}

/** One bundle on a temperature scale: estimate band, value and rating. */
function BundleGauge({ bundle }: { bundle: BundleState }) {
  const lo = 20;
  const hi = 100;
  const x = (t: number) =>
    70 + (520 * (Math.min(Math.max(t, lo), hi) - lo)) / (hi - lo);
  const high = bundle.coreCHigh ?? hi;
  const range = `${bundle.coreCLow.toFixed(1)} to ${
    bundle.coreCHigh == null ? "beyond the model" : high.toFixed(1)
  }`;
  return (
    <div className="poe-bundle">
      <div className="poe-bundle-text">
        Bundle {bundle.id}: {bundle.cables} cables, core{" "}
        <strong>{bundle.coreC.toFixed(1)} C</strong> (estimate range {range} C),
        rating {bundle.ratingC} C
      </div>
      <svg
        viewBox="0 0 600 38"
        role="img"
        aria-label={`Bundle ${bundle.id} core ${bundle.coreC.toFixed(
          1,
        )} C, range ${range} C, rating ${bundle.ratingC} C`}
      >
        <rect className="poe-free" x={70} y={8} width={520} height={10} />
        <rect
          className="poe-band"
          x={x(bundle.coreCLow)}
          y={6}
          width={Math.max(1, x(high) - x(bundle.coreCLow))}
          height={14}
        />
        <circle className="poe-core" cx={x(bundle.coreC)} cy={13} r={6} />
        <rect
          className="poe-rating"
          x={x(bundle.ratingC) - 1.5}
          y={2}
          width={3}
          height={22}
        />
        <text x={70} y={32}>
          {lo} C
        </text>
        <text x={x(bundle.ratingC)} y={32} textAnchor="middle">
          rating
        </text>
        <text x={590} y={32} textAnchor="end">
          {hi} C
        </text>
        <text x={0} y={17}>
          room {bundle.ambientC} C
        </text>
      </svg>
    </div>
  );
}

/** The faceplate: odd ports above even, each cell naming its granted class. */
function Faceplate({ ports }: { ports: PortPlan[] }) {
  return (
    <svg
      viewBox="0 0 600 64"
      role="img"
      aria-label="Granted class of each port"
      className="poe-faceplate"
    >
      {Array.from({ length: 48 }, (_, i) => {
        const p = ports[i];
        const x = Math.floor(i / 2) * 25;
        const y = (i % 2) * 32;
        const cls = p ? `c${p.grantedClass}` : "empty";
        return (
          <g key={i} className={`poe-port ${cls}${p?.limitedBy ? " cut" : ""}`}>
            <rect x={x + 1.5} y={y + 1.5} width={22} height={28} rx={3} />
            <text x={x + 12.5} y={y + 20} textAnchor="middle">
              {p ? p.grantedClass || "off" : ""}
            </text>
            {p && (
              <title>
                {`Port ${p.port}: ${className(p.grantedClass)}, ${
                  p.cableM
                } m, bundle ${p.bundle}, ${p.pseW.toFixed(
                  1,
                )} W sourced, ${p.cableLossW.toFixed(1)} W in cable`}
              </title>
            )}
          </g>
        );
      })}
    </svg>
  );
}

export function PoeResult({ report }: { report: PoeReport }) {
  const { plan } = report;
  const cuts = turnedDown(plan.ports);
  return (
    <div className="poe-result">
      <section className="an-card">
        <h3>Where the watts go</h3>
        <WattBar report={report} />
        <p className="mini">
          The ports source {watts(plan.pseTotalW)}: {watts(plan.pdTotalW)}{" "}
          reaches the devices and {watts(plan.cableTotalW)} warms the cable.
        </p>
      </section>
      <section className="an-card">
        <h3>Bundle temperatures</h3>
        {plan.bundles.map((b) => (
          <BundleGauge key={b.id} bundle={b} />
        ))}
      </section>
      <section className="an-card">
        <h3>What each port gets</h3>
        <Faceplate ports={plan.ports} />
        <p className="mini">
          Each cell shows the granted class; a dashed edge marks a port that got
          less than it asked for.
        </p>
        {cuts.length === 0 ? (
          <p className="poe-cut">Every port has the class it asked for.</p>
        ) : (
          cuts.map((c) => (
            <p className="poe-cut" key={c.label}>
              <strong>
                {c.ports.length === 1 ? "Port" : "Ports"} {ranges(c.ports)}
              </strong>{" "}
              {c.label}.
            </p>
          ))
        )}
      </section>
    </div>
  );
}

export function PoeFigures({ report }: { report: PoeReport }) {
  const rows: [string, string][] = [
    ["supplies", watts(report.supplyW)],
    ["switch keeps (estimate)", watts(report.switchW)],
    ["PoE budget", watts(report.plan.budgetW)],
    ["Class 8 ports the budget carries (worst-case cable)", `${report.budgetClass8Ports}`],
    ["Class 6 ports the budget carries (worst-case cable)", `${report.budgetClass6Ports}`],
    [
      "largest Class 8 bundle at 100 m",
      report.largestBundleClass8 == null
        ? "none"
        : `${report.largestBundleClass8} cables`,
    ],
    [
      "largest Class 6 bundle at 100 m",
      report.largestBundleClass6 == null
        ? "none"
        : `${report.largestBundleClass6} cables`,
    ],
  ];
  return (
    <section className="an-panel poe-figures">
      <h2>Three limits</h2>
      {rows.map(([label, value]) => (
        <div className="stat" key={label}>
          <span>{label}</span>
          <span>{value}</span>
        </div>
      ))}
    </section>
  );
}
