import { useEffect, useState } from "react";
import { fetchReliability } from "../api";
import { useLevel } from "../level";
import { hoursText, rates, shareText } from "../reliabilityMath";
import type { ReliabilityResponse } from "../types";

// TI-063: the counters' switches and link ends read as failure sources and
// blast radii. Counts and prose are the backend's GET /api/reliability.

function MtbfSlider({
  label,
  choices,
  value,
  onChange,
}: {
  label: string;
  choices: number[];
  value: number;
  onChange: (v: number) => void;
}) {
  return (
    <label className="rl-slider">
      <span>
        {label} (estimate): <strong>{value.toLocaleString("en-US")} h</strong>
      </span>
      <input
        type="range"
        min={0}
        max={choices.length - 1}
        step={1}
        value={choices.indexOf(value)}
        onChange={(e) => onChange(choices[Number(e.target.value)])}
        aria-label={label}
        aria-valuetext={`${value.toLocaleString("en-US")} hours`}
      />
    </label>
  );
}

export function ReliabilityPanel({
  shown,
  onShow,
}: {
  shown: boolean;
  // The regions to outline on the map and their label, or null to clear.
  onShow: (mark: { regions: string[]; label: string } | null) => void;
}) {
  const [data, setData] = useState<ReliabilityResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [switchMtbf, setSwitchMtbf] = useState<number | null>(null);
  const [endMtbf, setEndMtbf] = useState<number | null>(null);
  const level = useLevel();
  useEffect(() => {
    fetchReliability()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);

  if (error) return <p className="mini">{error}</p>;
  if (!data) return null;
  const sm = switchMtbf ?? data.switchMtbfHours;
  const em = endMtbf ?? data.linkEndMtbfHours;
  const cols = data.designs.map((d) => ({ d, r: rates(d, sm, em, data.repairHours) }));
  const [own, other] = data.designs;
  const rows: [string, (c: (typeof cols)[number]) => string][] = [
    ["A switch fails every (est.)", (c) => `${hoursText(c.r.hoursPerSwitchFailure)} h`],
    ["A link end fails every (est.)", (c) => `${hoursText(c.r.hoursPerLinkEndFailure)} h`],
    ["Job stops a week, any failure (est.)", (c) => c.r.interruptsPerWeek.toFixed(1)],
    ["Job stops a week, cut-offs only (est.)", (c) => c.r.cuttingInterruptsPerWeek.toFixed(1)],
    ["Endpoints one leaf cuts off", (c) => c.d.endpointsPerLeaf.toLocaleString("en-US")],
    ["Leaves", (c) => c.d.leaves.toLocaleString("en-US")],
    [
      "Endpoint-hours lost to leaves a year (est.)",
      (c) => Math.round(c.r.strandedEndpointHoursPerYear).toLocaleString("en-US"),
    ],
  ];

  return (
    <section className="an-panel rl-panel">
      <h2>What breaks, and how much it takes with it</h2>
      <p className="mini">
        The full build of {data.endpoints.toLocaleString("en-US")} endpoints.
      </p>
      <table className="rl-table">
        <thead>
          <tr>
            <td />
            {data.designs.map((d) => (
              <th key={d.id} scope="col">
                {d.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map(([name, cell]) => (
            <tr key={name}>
              <th scope="row">{name}</th>
              {cols.map((c) => (
                <td key={c.d.id}>{cell(c)}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <MtbfSlider
        label="Switch MTBF"
        choices={data.switchMtbfChoices}
        value={sm}
        onChange={setSwitchMtbf}
      />
      <MtbfSlider
        label="Link-end MTBF"
        choices={data.linkEndMtbfChoices}
        value={em}
        onChange={setEndMtbf}
      />
      <p className="mini rl-share">{shareText(cols[0].r.linkShare)}</p>
      <button
        className="rl-show"
        aria-pressed={shown}
        onClick={() =>
          onShow(
            shown
              ? null
              : {
                  regions: data.highlightRegions,
                  label: `One leaf and its pod: ${own.endpointsPerLeaf} endpoints (${other.endpointsPerLeaf} with ${other.radix}-port switches)`,
                },
          )
        }
      >
        {shown ? "Clear the outline" : "Outline one leaf's pod on the map"}
      </button>
      <p className="rl-finding">{data.finding}</p>
      <ul className="mini rl-assumptions">
        {data.assumptions.map((a) => (
          <li key={a}>{a}</li>
        ))}
      </ul>
    </section>
  );
}
