// DCI-368. The odds behind the scripted year: every figure is the backend's
// (app/odds.py), and every rate in it is an estimate.
import type { OddsResponse } from "../types";
import { WaitWeek } from "./WaitWeek";

const pct = (v: number, digits = 2) => `${v.toFixed(digits)}%`;
const hrs = (v: number, digits = 1) => `${v.toFixed(digits)} h`;

export function OddsPanel({ odds }: { odds: OddsResponse }) {
  const ranked = [...odds.builds].sort((a, b) => a.rank - b.rank);
  const nbd = odds.waits.find((w) => w.id === "nbd");
  return (
    <div data-panel="odds">
      <h3>{odds.introTitle}</h3>
      <p className="mini">{odds.intro}</p>
      <WaitWeek
        week={odds.week}
        scriptedHours={odds.scriptedWaitHours}
        longHours={odds.longOutageHours}
      />
      <p className="mini wait-key">
        <span className="wk wk-nbd" /> a part by next business day{" "}
        <span className="wk wk-onsite" /> somebody in the office{" "}
        <span className="wk wk-scripted" /> the scripted year&apos;s{" "}
        {odds.scriptedWaitHours} h <span className="wk wk-long" />{" "}
        {odds.longOutageHours} h. {odds.scriptNote}
      </p>
      <table>
        <thead>
          <tr>
            <th>Waiting for</th>
            <th>Mean</th>
            <th>Median</th>
            <th>Shortest to longest</th>
            <th>Longer than {odds.scriptedWaitHours} h</th>
            <th>Longer than 48 h</th>
          </tr>
        </thead>
        <tbody>
          {odds.waits.map((w) => (
            <tr key={w.id} data-wait={w.id}>
              <td>{w.name}</td>
              <td>{hrs(w.meanHours)}</td>
              <td>{hrs(w.medianHours)}</td>
              <td>
                {w.minHours} to {w.maxHours} h
              </td>
              <td>{pct(w.shareOverScriptedPercent, 1)} of faults</td>
              <td>{pct(w.shareOverTwoDaysPercent, 1)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">
        The same builds, ranked. {odds.rankNote} Expected hours are the
        failure rate times the mean outage, added over the parts with no
        spare; the system board is counted here, though the year above
        leaves it out. All figures are estimates.
      </p>
      <table>
        <thead>
          <tr>
            <th>Build</th>
            <th>An outage over {odds.longOutageHours} h within 5 years</th>
            <th>Within 1 year</th>
            <th>Expected unplanned hours a year</th>
            <th>Planned</th>
            <th>The scripted year</th>
          </tr>
        </thead>
        <tbody>
          {ranked.map((b) => (
            <tr key={b.id} data-odds-build={b.id} data-rank={b.rank}>
              <td>
                <strong>{b.name}</strong>
                {b.traced ? " (traced)" : ""}. Parts with no spare:{" "}
                {b.singlePoints.join(", ")}.
              </td>
              <td>
                {b.longOutageFiveYearPercent === 0
                  ? "none: every hour of the week is covered"
                  : pct(b.longOutageFiveYearPercent, 1)}
              </td>
              <td>
                {b.longOutageOneYearPercent === 0 ? "none" : pct(b.longOutageOneYearPercent)}
              </td>
              <td>{hrs(b.expectedUnplannedHours, 2)}</td>
              <td>{b.expectedPlannedHours === 0 ? "none" : hrs(b.expectedPlannedHours, 3)}</td>
              <td>{b.scriptedUnplannedHours} h unplanned</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">
        Where the traced build&apos;s {nbd ? hrs(nbd.meanHours) : ""} mean
        wait goes, part by part. The supply&apos;s rate is raised for the
        hours the closet is hot. Two or more faults in one year have a{" "}
        {pct(odds.builds.find((b) => b.traced)?.twoOrMoreEventsPercent ?? 0, 3)}{" "}
        chance for this build; outages that overlap are left out of the
        figures above, and that is the most they could add.
      </p>
      <table>
        <thead>
          <tr>
            <th>Part with no spare</th>
            <th>Failures a year</th>
            <th>Hot-closet factor</th>
            <th>Mean outage</th>
            <th>Outages over {odds.longOutageHours} h</th>
            <th>Expected hours a year</th>
          </tr>
        </thead>
        <tbody>
          {odds.parts.map((p) => (
            <tr key={p.part} data-odds-part={p.part}>
              <td>{p.part}</td>
              <td>{pct(p.failuresPerYearPercent)} (estimate)</td>
              <td>x{p.temperatureFactor.toFixed(2)}</td>
              <td>{hrs(p.meanOutageHours)}</td>
              <td>{pct(p.shareLongPercent, 1)}</td>
              <td>{hrs(p.expectedHours, 2)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini" data-odds="mirror">
        What the mirror is exposed to. After one drive fails, the mirror has
        one copy for {hrs(odds.mirror.windowHours)} on average: the wait for
        a drive, the half-hour swap and the rebuild. The surviving drive
        failing in that window has a chance of{" "}
        {odds.mirror.secondFailurePerMillion.toFixed(0)} in a million for
        each first failure. An unreadable sector while the rebuild reads the
        whole survivor is far more likely. {odds.mirror.note}
      </p>
      <table>
        <thead>
          <tr>
            <th>Drive</th>
            <th>Class, by its specification</th>
            <th>An unreadable sector in one rebuild</th>
            <th>In a year</th>
          </tr>
        </thead>
        <tbody>
          {odds.mirror.unreadable.map((u) => (
            <tr key={`${u.capacityTb}-${u.driveClass}`} data-ure={`${u.capacityTb}-${u.driveClass.split(" ")[0]}`}>
              <td>{u.capacityTb} TB</td>
              <td>{u.driveClass}</td>
              <td>{pct(u.unreadablePercent, 1)} at most</td>
              <td>{pct(u.perYearPercent)} at most</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">Every input to the odds, and what it rests on.</p>
      <table>
        <thead>
          <tr>
            <th>Input</th>
            <th>Value</th>
            <th>Basis</th>
          </tr>
        </thead>
        <tbody>
          {odds.constants.map((c) => (
            <tr key={c.name}>
              <td>{c.name}</td>
              <td>
                {c.value} {c.unit}
              </td>
              <td>
                {c.estimated ? (
                  c.source
                ) : (
                  <>
                    <a href={c.source.split(" ")[0]} target="_blank" rel="noreferrer">
                      Backblaze Drive Stats
                    </a>
                    {c.source.slice(c.source.indexOf(" "))}
                  </>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
