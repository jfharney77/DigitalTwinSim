import { useEffect, useState } from "react";
import { fetchVibration } from "../api";
import { CHART, bandSentence, choiceSentence, linePath, num, pct, xOf, yOf } from "../fanTone";
import type { VibrationResponse } from "../types";

// Do the chassis's own fans slow its disks? (DCI-323). Every number comes
// from GET /api/vibration; this file only draws and words it.

// Listed in static.json too, so the hosted build has every pair.
const DRIVES = ["exos-x18", "no-feed-forward"];
const FORCINGS = [3, 6, 12];
const FLOOR_Y = CHART.h - CHART.bottom;

function Chart({ v, demandRpm, runRpm }: { v: VibrationResponse; demandRpm: number; runRpm: number }) {
  const at = (rpm: number) =>
    v.sweep.reduce((a, b) => (Math.abs(b.fanRpm - rpm) < Math.abs(a.fanRpm - rpm) ? b : a));
  const summary =
    `Fraction of the bench rate against fan speed, 3,000 to 13,000 rpm. ` +
    bandSentence(v.bandLowRpm, v.bandHighRpm, v.worst.fanRpm, v.worst.writeFraction) +
    ` Reads stay at ${pct(Math.min(...v.sweep.map((r) => r.readFraction)))} or better at every speed.` +
    ` The fan curve asks for ${num(demandRpm)} rpm and the fans run ${num(runRpm)}.`;
  return (
    <svg className="bet-chart fan-chart" viewBox={`0 0 ${CHART.w} ${CHART.h}`} role="img" aria-label={summary}>
      {[1, 0.75, 0.5, 0.25, 0].map((f) => (
        <g key={f}>
          <line className="bet-grid" x1={CHART.left} x2={CHART.w - CHART.right} y1={yOf(f)} y2={yOf(f)} />
          <text x={CHART.left - 8} y={yOf(f) + 4} textAnchor="end">
            {f * 100}%
          </text>
        </g>
      ))}
      {[3000, 5000, 7000, 9000, 11000, 13000].map((n) => (
        <text key={n} x={xOf(n)} y={FLOOR_Y + 18} textAnchor="middle">
          {num(n)}
        </text>
      ))}
      <text x={CHART.left} y={14}>Share of the bench rate</text>
      <text x={CHART.w - CHART.right} y={CHART.h - 4} textAnchor="end">Fan speed, rpm</text>

      {v.bandLowRpm !== null && v.bandHighRpm !== null && (
        <>
          <rect
            className="fan-band"
            x={xOf(v.bandLowRpm)}
            y={CHART.top}
            width={xOf(v.bandHighRpm) - xOf(v.bandLowRpm)}
            height={FLOOR_Y - CHART.top}
          />
          <text
            x={Math.min(CHART.w - CHART.right - 150, Math.max(CHART.left + 150, (xOf(v.bandLowRpm) + xOf(v.bandHighRpm)) / 2))}
            y={32}
            textAnchor="middle"
          >
            Writes under 90%: {num(v.bandLowRpm)} to {num(v.bandHighRpm)} rpm
          </text>
        </>
      )}
      <path className="bet-line fan-read" d={linePath(v.sweep, (i) => v.sweep[i].readFraction)} />
      <path className="bet-line bet-tail" d={linePath(v.sweep, (i) => v.sweep[i].writeFraction)} />
      <line className="bet-move" x1={xOf(demandRpm)} x2={xOf(demandRpm)} y1={CHART.top} y2={FLOOR_Y} />
      <circle className="bet-fit" cx={xOf(demandRpm)} cy={yOf(at(demandRpm).writeFraction)} r={5} />
      {runRpm !== demandRpm && (
        <circle className="bet-trace fan-run" cx={xOf(runRpm)} cy={yOf(at(runRpm).writeFraction)} r={6.5} />
      )}
    </svg>
  );
}

function Picker<T extends string | number>({
  label,
  values,
  value,
  text,
  onPick,
}: {
  label: string;
  values: T[];
  value: T;
  text: (v: T) => string;
  onPick: (v: T) => void;
}) {
  return (
    <div className="sweep-buttons" role="group" aria-label={label}>
      <span className="mini">{label}</span>
      {values.map((x) => (
        <button
          key={x}
          type="button"
          aria-pressed={x === value}
          className={x === value ? "active" : ""}
          onClick={() => onPick(x)}
        >
          {text(x)}
        </button>
      ))}
    </div>
  );
}

export function FanTonePanel({ level }: { level: number }) {
  const [drive, setDrive] = useState(DRIVES[0]);
  const [forcing, setForcing] = useState(FORCINGS[0]);
  const [demandRpm, setDemandRpm] = useState(7700);
  const [driveMax, setDriveMax] = useState(60);
  const [v, setV] = useState<VibrationResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let stale = false;
    fetchVibration(drive, forcing)
      .then((r) => {
        if (stale) return;
        setV(r);
        setError(null);
      })
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
  }, [drive, forcing]);

  const demand = v?.demands.find((d) => d.fanRpm === demandRpm) ?? v?.demands[0];
  const choice = demand?.choices.find((c) => c.driveMaxC === driveMax) ?? demand?.choices[0];
  const driveName = (id: string) => v?.drives.find((d) => d.id === id)?.name ?? id;

  return (
    <section className="sweep fan-tone" aria-label="Fan tones and the write rate">
      <h3>Do the fans slow the disks?</h3>
      <p className="mini">
        {level <= 2
          ? "The trace gives every hard disk 200 MB/s. That is a quiet-bench figure, and this box holds sixty disks and its own fans. Each fan hums at a pitch set by its speed and blade count, and the hum shakes the trays the disks sit in. A disk writes tracks about fifty millionths of a millimetre wide. If a shake pushes the writing head too far off its track, the disk stops and waits one full turn, 8.33 thousandths of a second, to try again. Reading tolerates about twice the error, so reads carry on. Nobody publishes how hard this box's fans shake its disks, so that number is yours to move."
          : "The trace's disk ceiling is 60 drives at a bench 200 MB/s. A fan's blade-pass tone turns the drive carrier, the track-following servo rejects most of the motion, and the residual has to stay inside the write-inhibit limit or the drive waits a revolution (8.33 ms at 7,200 rpm) and retries the wedge. The read limit is about twice as wide. The model below follows that chain. Its fan forcing has no published basis, so it is the input to move."}
      </p>
      <Picker label="Drive" values={DRIVES} value={drive} text={driveName} onPick={setDrive} />
      <Picker
        label="Fan forcing at 6,000 rpm"
        values={FORCINGS}
        value={forcing}
        text={(f) => `${f} rad/s²`}
        onPick={setForcing}
      />
      {error && <div className="mini an-error">{error}</div>}
      {v && demand && choice && (
        <>
          <p className="mini fan-verdict">
            <strong>{bandSentence(v.bandLowRpm, v.bandHighRpm, v.worst.fanRpm, v.worst.writeFraction)}</strong>{" "}
            At that speed the {v.poolName}'s write ceiling is {num(v.worst.writeCeilingMbps)} MB/s against{" "}
            {num(v.benchCeilingMbps)} on the bench, and reads are untouched. The tone there is{" "}
            {v.peakAccelRmsRadPerSSq.toFixed(1)} rad/s² RMS
            {v.drive === "exos-x18"
              ? "; Seagate's Exos X18 manual promises more than 90% of write throughput at 12.5 rad/s² of random rotary vibration."
              : "."}
          </p>
          <div className="bet-scroll">
            <Chart v={v} demandRpm={demand.fanRpm} runRpm={choice.runRpm} />
          </div>
          <p className="mini">
            The blue line is writes and the dashed line along the top is reads. The filled dot is the
            speed the fan curve asks for. The open ring, when there is one, is the speed a curve that
            skips the band runs instead.
          </p>
          <Picker
            label="Fan curve asks for"
            values={v.demands.map((d) => d.fanRpm)}
            value={demand.fanRpm}
            text={(n) => `${num(n)} rpm`}
            onPick={setDemandRpm}
          />
          <Picker
            label="Drive temperature limit"
            values={v.driveMaxOptions}
            value={choice.driveMaxC}
            text={(c) => `${c} °C`}
            onPick={setDriveMax}
          />
          <div className="bet-scroll">
            <table className="sweep-out bet-out fan-out">
              <thead>
                <tr>
                  <th scope="col">Fans at</th>
                  <th scope="col">Tone</th>
                  <th scope="col">Left off track</th>
                  <th scope="col">Writes</th>
                  <th scope="col">Reads</th>
                  <th scope="col">Pool write ceiling</th>
                  <th scope="col">Drives at</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <th scope="row">{num(demand.fanRpm)} rpm, as asked</th>
                  <td>{num(demand.bladePassHz)} Hz</td>
                  <td>
                    {demand.residualNm.toFixed(2)} nm, {(demand.residualOverWriteLimit * 100).toFixed(0)}% of the limit
                  </td>
                  <td>{pct(demand.writeFraction)}</td>
                  <td>{pct(demand.readFraction)}</td>
                  <td>{num(demand.writeCeilingMbps)} MB/s</td>
                  <td>{demand.driveTempC.toFixed(1)} °C</td>
                </tr>
                {choice.choice !== "demanded" && (
                  <tr>
                    <th scope="row">{num(choice.runRpm)} rpm, skipping the band</th>
                    <td>{num((choice.runRpm * demand.bladePassHz) / demand.fanRpm)} Hz</td>
                    <td>at the 90% line</td>
                    <td>{pct(choice.writeFraction)}</td>
                    <td>100%</td>
                    <td>{num(choice.writeCeilingMbps)} MB/s</td>
                    <td>{choice.driveTempC.toFixed(1)} °C</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
          <p className="mini fan-choice">
            An inlet of {demand.inletC} °C asks this fan curve for {num(demand.fanRpm)} rpm.{" "}
            {choiceSentence(
              choice.choice,
              demand.fanRpm,
              choice.runRpm,
              choice.driveTempC,
              choice.driveMaxC,
              choice.fanPowerRatio,
            )}
            {v.bandPowerRatio !== null &&
              ` Crossing the whole band, edge to edge, costs ${v.bandPowerRatio.toFixed(2)} times the fan power.`}
          </p>
          <p className="mini">
            These are estimates, not Dell figures. Dell publishes no fan count, fan speed or vibration
            figure for this chassis and names no drive model. The speeds move with the carrier's
            natural frequency and the blade count; the shape (a band, writes hit, reads spared) does
            not. Sourced inputs are marked.
          </p>
          <details className="fan-inputs">
            <summary>The {v.inputs.length} inputs</summary>
            <div className="bet-scroll">
              <table className="sweep-out bet-out">
                <thead>
                  <tr>
                    <th scope="col">Input</th>
                    <th scope="col">Value</th>
                    <th scope="col">Basis</th>
                  </tr>
                </thead>
                <tbody>
                  {v.inputs.map((i) => (
                    <tr key={i.id}>
                      <th scope="row">{i.label}</th>
                      <td>
                        {i.value.toLocaleString("en-US")} {i.unit}
                      </td>
                      <td className="fan-basis">
                        {i.sourced ? "Read from the manual: " : ""}
                        {i.basis}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        </>
      )}
    </section>
  );
}
