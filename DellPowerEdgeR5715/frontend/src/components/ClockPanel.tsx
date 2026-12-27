import type { BuildRow, Phase } from "../types";
import { bindingLabel, duration } from "../backupClock";

// The three clocks for one build, with what binds each ringed. The row the
// trace is on is marked, so the table and the playback say the same thing.
export function ClockPanel({ row, phase, edited }: { row: BuildRow; phase: Phase | null; edited: boolean }) {
  const jobs = [
    { id: "ingest", job: "Take in a night's 1.5 TB of new chunks", binding: row.ingestBinding, time: duration(row.ingestMinutes / 60) },
    { id: "restore", job: "Restore 1 TB of one machine's chunks", binding: row.restoreBinding, time: duration(row.restoreHoursPerTb) },
    { id: "verify", job: "Verify all 140 TB stored", binding: row.verifyBinding, time: duration(row.verifyDays * 24) },
  ];
  return (
    <section className="an-panel clock-panel">
      <h2 className="grid-title">Three clocks{edited ? ", for your build" : ""}</h2>
      <table className="clock-table">
        <thead>
          <tr>
            <th scope="col">Job</th>
            <th scope="col">What sets the time</th>
            <th scope="col">Time (estimate)</th>
          </tr>
        </thead>
        <tbody>
          {jobs.map((j) => (
            <tr key={j.id} className={phase === j.id && !edited ? "clock-live" : undefined}>
              <th scope="row">{j.job}</th>
              <td>
                <span className="binding-ring">{bindingLabel(j.binding)}</span>
              </td>
              <td className={`clock-time clock-${j.id}`}>{j.time}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">
        Stages the processor limits: <strong className="cpu-bound">{row.cpuBoundStages}</strong>. At its busiest the
        EPYC {row.processor} has {row.cpuPeakCores} cores working. Every time here is an estimate from a model of the
        drives, not a figure from Dell.
      </p>
    </section>
  );
}
