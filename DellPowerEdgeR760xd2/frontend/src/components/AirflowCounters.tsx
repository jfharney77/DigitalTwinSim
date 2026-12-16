import type { AirflowState, BuildSummary, Setter } from "../types";

const SETTER: Record<Setter, string> = {
  cpu: "a processor",
  "front-disk": "a front-row disk",
  "middle-disk": "a middle-row disk",
  "rear-disk": "a rear disk",
  floor: "nothing (fan floor)",
  "over-limit": "over a limit at full speed",
  "": "—",
};

const t = (v: number | null) => (v === null ? "—" : `${v} °C`);

// What sets the fans, and every temperature the air has reached so far.
export function AirflowCounters({
  build,
  state,
  stepIndex,
  stepCount,
}: {
  build: BuildSummary | null;
  state: AirflowState | null;
  stepIndex: number;
  stepCount: number;
}) {
  return (
    <div className="an-panel">
      <h2>What sets the fans</h2>
      {build && (
        <div className={`verdict ${build.refused ? "verdict-not-supported" : build.setsFans.endsWith("disk") ? "verdict-disk" : "verdict-air"}`}>
          {build.refused ? "Refused by Dell's tables" : `${SETTER[build.setsFans]} · ${build.fanDutyPct} %`}
        </div>
      )}
      {build?.fanFailure && (
        <div className={`verdict ${build.fanFailure.setsFans === "over-limit" ? "verdict-disk" : "verdict-air"}`}>
          {6 - build.fanFailure.fansAlive === 1 ? "one fan" : "two fans"} out: {SETTER[build.fanFailure.setsFans]} · {build.fanFailure.fanDutyPct} %
        </div>
      )}
      <div className="stat">
        <span>step</span>
        <span>
          {stepCount > 0 ? stepIndex + 1 : 0} / {stepCount}
        </span>
      </div>
      <div className="stat"><span>room</span><span>{state ? `${state.inletC} °C` : "—"}</span></div>
      <div className="stat"><span>fan duty</span><span>{state ? `${state.fanDutyPct} %` : "—"}</span></div>
      <div className="stat"><span>air through the box</span><span>{state ? `${state.airflowCfm} CFM` : "—"}</span></div>
      <div className="stat"><span>after the front row</span><span>{t(state?.frontAirC ?? null)}</span></div>
      <div className="stat"><span>after the middle row</span><span>{t(state?.middleAirC ?? null)}</span></div>
      <div className="stat"><span>hottest middle disk</span><span>{t(state?.middleDiskC ?? null)}</span></div>
      <div className="stat"><span>processor case</span><span>{t(state?.cpuCaseC ?? null)}</span></div>
      <div className="stat"><span>rear drive</span><span>{t(state?.rearDiskC ?? null)}</span></div>
      <div className="stat"><span>exhaust</span><span>{t(state?.exhaustC ?? null)}</span></div>
      <div className="stat"><span>heat so far</span><span>{state ? `${state.systemWatts} W` : "—"}</span></div>
      <div className="mini" style={{ marginTop: 8 }}>
        The rules are Dell&apos;s. Disk watts and the 60 °C disk limit are a
        22 TB drive&apos;s datasheet; the airflow, the drive wall&apos;s
        impedance and the 86 °C processor target are the twin&apos;s estimates,
        calibrated to land on Dell&apos;s side of Table 3.
      </div>
    </div>
  );
}

// Dell's tables on this build in this room: one line per part, each with
// its rule and where it was read.
export function RulesPanel({ build }: { build: BuildSummary }) {
  return (
    <section className="an-card verdict-grid-card rules-panel">
      <h3 className="grid-title">Dell&apos;s rules for this build at {build.roomC} °C (ASHRAE {build.ashrae})</h3>
      <p className={`mini verdict-reason ${build.refused ? "verdict-not-supported" : ""}`}>{build.reason}</p>
      {build.ceilingC !== null && (
        <p className="mini">
          Warmest room the tables allow this build: <strong>{build.ceilingC} °C</strong>
          {build.ceilingPart ? `, set by the ${build.ceilingPart}` : ""}.
        </p>
      )}
      <table className="verdict-grid">
        <thead>
          <tr>
            <th scope="col">Part</th>
            <th scope="col">Answer</th>
            <th scope="col">Rule</th>
          </tr>
        </thead>
        <tbody>
          {build.lines.map((l) => (
            <tr key={l.part}>
              <th scope="row">{l.name}</th>
              <td className={l.refused ? "verdict-not-supported" : "verdict-air"}>
                {l.refused ? "not supported" : l.verdict.startsWith("max:") ? `up to ${l.verdict.slice(4)} °C` : "allowed"}
              </td>
              <td className="mini">
                {l.note} <span className="rule-source">({l.table})</span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
