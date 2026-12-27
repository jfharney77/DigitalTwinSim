import type {
  Constant,
  CutChoice,
  CutOutcome,
  CutRow,
  CutSummary,
  ScenarioInfo,
} from "../types";

const OUTCOME: Record<CutOutcome, string> = {
  "rode-through": "rode through",
  "shut-down-cleanly": "shut down cleanly",
  "stopped-hard": "stopped hard",
};

// Downtime from minutes up to days, without rounding a short cut to nothing.
export function duration(hours: number): string {
  if (hours === 0) return "none";
  const minutes = hours * 60;
  if (minutes < 60) return `${Number(minutes.toFixed(1))} min`;
  return `${Number(hours.toFixed(2))} h`;
}

const cutName = (m: number) => (m >= 60 ? `${m / 60} hours` : `${m} minutes`);

export function ScenarioPanel({
  scenarios,
  choice,
  onPick,
}: {
  scenarios: ScenarioInfo[];
  choice: CutChoice | null;
  // null returns to the year.
  onPick: (choice: CutChoice | null) => void;
}) {
  const info = scenarios[0];
  if (!info) return null;
  const group = <T extends string | number>(
    title: string,
    values: T[],
    current: T,
    name: (v: T) => string,
    pick: (v: T) => void,
  ) => (
    <>
      <div className="mini scenario-label">{title}</div>
      <div className="btnrow" role="group" aria-label={title}>
        {values.map((v) => (
          <button
            key={v}
            className={current === v ? "primary" : ""}
            aria-pressed={current === v}
            onClick={() => pick(v)}
          >
            {name(v)}
          </button>
        ))}
      </div>
    </>
  );
  return (
    <div className="an-panel scenario-panel">
      <h2>When the power goes</h2>
      <div className="btnrow">
        <button
          className={choice === null ? "primary" : ""}
          aria-pressed={choice === null}
          onClick={() => onPick(null)}
        >
          The year
        </button>
        <button
          className={choice ? "primary" : ""}
          aria-pressed={choice !== null}
          onClick={() => onPick(choice ?? { cut: 240, ups: 0, restart: "last" })}
        >
          {info.title}
        </button>
      </div>
      <p className="mini">{info.summary}</p>
      {choice && (
        <>
          {group("Length of the cut", info.cutMinutesChoices, choice.cut, cutName, (cut) =>
            onPick({ ...choice, cut }),
          )}
          {group(
            "UPS usable energy",
            info.upsWhChoices,
            choice.ups,
            (w) => (w === 0 ? "No UPS" : `${w} Wh`),
            (ups) => onPick({ ...choice, ups }),
          )}
          {group(
            "BIOS AC Power Recovery",
            info.restartChoices,
            choice.restart,
            (r) => (r === "on" ? "On" : "Last"),
            (restart) => onPick({ ...choice, restart }),
          )}
        </>
      )}
    </div>
  );
}

export function CutTables({
  cut,
  rows,
  constants,
}: {
  cut: CutSummary;
  rows: CutRow[];
  constants: Constant[];
}) {
  const cell = (outcome: CutOutcome, hours: number) =>
    `${OUTCOME[outcome]}, ${hours === 0 ? "no downtime" : `${duration(hours)} down`}`;
  return (
    <div className="an-card uc-build office-tables" data-tables="cut">
      <h3>This cut</h3>
      <p className="mini" data-cut-outcome={cut.outcome}>
        {cutName(cut.cutMinutes)} without mains,{" "}
        {cut.upsWh === 0
          ? "no UPS"
          : `${cut.upsWh} Wh of UPS good for about ${cut.rideMinutes} minutes at ${cut.wallWatts} W`}
        : the server {OUTCOME[cut.outcome]} and was down for{" "}
        {duration(cut.downtimeMinutes / 60)}.
      </p>
      <h3>Every build through a short cut and a long one</h3>
      <p className="mini">
        The six builds have no UPS. The last row is the traced build behind
        one. A spare supply and a second T160 on the same socket change
        nothing. Times are illustrative; AC Power Recovery is at{" "}
        {cut.restart === "on" ? "On" : "Last"}.
      </p>
      <table>
        <thead>
          <tr>
            <th>Build</th>
            <th>2 minute cut</th>
            <th>4 hour cut</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id} data-cut-row={r.id}>
              <td>{r.name}</td>
              <td>{cell(r.shortOutcome, r.shortDowntimeHours)}</td>
              <td>{cell(r.longOutcome, r.longDowntimeHours)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <h3>Where the power-cut numbers come from</h3>
      <table>
        <thead>
          <tr>
            <th>Constant</th>
            <th>Value</th>
            <th>Basis</th>
          </tr>
        </thead>
        <tbody>
          {constants.map((c) => {
            const link = c.source.match(/https:[^\s)]+/)?.[0];
            const text = c.source.replace(/\s*\(?https:[^\s)]+\)?/, "").trim();
            return (
              <tr key={c.name}>
                <td>{c.name}</td>
                <td>
                  {c.value} {c.unit}
                </td>
                <td>
                  {c.estimated ? text : `Dell ${text}`}{" "}
                  {link && (
                    <a href={link} target="_blank" rel="noreferrer">
                      Dell page
                    </a>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
