import type { Scenario, SimState, Workload } from "../types";
import { barGeometry, barScales, beatenBy, beatenTitle, platformShare } from "../legGlyphs";
import type { LegRow } from "../legGlyphs";

// One row per inference leg of the loaded scenario, so a run that rotates
// engines can be compared side by side at the end. A leg's row fills in
// when the cursor reaches the leg's last tick; the running leg shows its
// live values. Every number is read from the trace — nothing is computed
// here beyond picking the tick. The two bars and the "beaten by" tag
// (DCI-286) are drawn from the same ticks by legGlyphs.ts.

const BAR_H = 12;

function row(engine: string, s: SimState): LegRow {
  return {
    engine, tokS: s.tokensPerS, tokJEngine: s.tokensPerJoule,
    tokJSystem: s.systemTokensPerJoule, systemW: s.systemPowerW, dba: s.noiseDba,
  };
}

interface Leg {
  from: number;
  to: number; // last tick of the leg, inclusive
}

export function inferenceLegs(scenario: Scenario, lastT: number): Leg[] {
  const steps: { at: number; w: Workload }[] = [
    { at: 0, w: scenario.workload },
    ...scenario.events
      .filter((e) => e.action === "set-workload" && e.workload)
      .map((e) => ({ at: e.atS, w: e.workload as Workload }))
      .sort((a, b) => a.at - b.at),
  ];
  if (steps.length < 2 || !steps.every((s) => s.w.inference)) return [];
  return steps.map((s, i) => ({
    from: s.at,
    to: i + 1 < steps.length ? steps[i + 1].at - 1 : lastT,
  }));
}

export function LegTable({
  scenario,
  trace,
  cursorT,
}: {
  scenario: Scenario;
  trace: SimState[];
  cursorT: number;
}) {
  if (trace.length === 0) return null;
  const legs = inferenceLegs(scenario, trace[trace.length - 1].t);
  if (legs.length === 0) return null;
  const at = (t: number) => trace[Math.min(t, trace.length - 1)];

  // The tick each row reads: a finished leg's last second, the running
  // leg's cursor, nothing for a leg not yet started.
  const shown = legs.map((leg) => {
    const started = cursorT >= leg.from;
    const done = cursorT >= leg.to;
    const engine = at(leg.to).activeEngine ?? "—";
    const s = started ? at(done ? leg.to : cursorT) : null;
    return { leg, started, done, engine, s, glyph: s ? row(engine, s) : null };
  });
  const glyphs = shown.flatMap((r) => (r.glyph ? [r.glyph] : []));
  const scales = barScales(glyphs);
  // Only finished legs are compared: a leg in its boost window is not its result.
  const finished = shown.flatMap((r) => (r.done && r.glyph ? [r.glyph] : []));
  const beaten = beatenBy(finished);

  return (
    <div className="an-panel leg-table">
      <h2>Results by engine</h2>
      <svg width="0" height="0" aria-hidden="true" focusable="false" className="leg-defs">
        <defs>
          <pattern id="leg-hatch" width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <line className="leg-hatch-line" x1="0" y1="0" x2="0" y2="4" />
          </pattern>
        </defs>
      </svg>
      <table>
        <thead>
          <tr>
            <th>engine</th>
            <th>tok/s</th>
            <th>tok/J engine</th>
            <th>tok/J system</th>
            <th>system W</th>
            <th>dB(A)</th>
          </tr>
        </thead>
        {shown.map(({ leg, started, done, engine, s, glyph }) => {
          const g = glyph ? barGeometry(glyph, scales, 100) : null;
          const by = done ? beaten[engine] ?? null : null;
          const winner = by ? finished.find((r) => r.engine === by) : undefined;
          const share = glyph ? Math.round(platformShare(glyph) * 100) : 0;
          const live = started && !done ? "leg-live" : undefined;
          return (
            <tbody key={leg.from} data-engine={engine} data-beaten-by={by ?? undefined}>
              <tr className={live}>
                <td>
                  {engine.toUpperCase()}
                </td>
                <td>{s ? s.tokensPerS.toFixed(1) : "—"}</td>
                <td>{s ? s.tokensPerJoule.toFixed(2) : "—"}</td>
                <td>{s ? s.systemTokensPerJoule.toFixed(2) : "—"}</td>
                <td>{s ? s.systemPowerW.toFixed(0) : "—"}</td>
                <td>{s ? s.noiseDba.toFixed(0) : "—"}</td>
              </tr>
              {g && s && (
                <tr className="leg-bars-row">
                  <td colSpan={6}>
                    <div className="leg-bars">
                      <span className="leg-bar-name">tok/s</span>
                      <svg
                        className="leg-bar" width="100%" height={BAR_H}
                        role="img" aria-label={`${s.tokensPerS.toFixed(1)} tokens per second`}
                      >
                        <rect className="leg-bar-speed" x={0} y={2} width={`${g.speed}%`} height={BAR_H - 4} rx={1} />
                      </svg>
                      <span className="leg-bar-name">tok/J</span>
                      <svg
                        className="leg-bar" width="100%" height={BAR_H}
                        role="img"
                        aria-label={`${s.tokensPerJoule.toFixed(2)} tokens per joule at the engine, ${s.systemTokensPerJoule.toFixed(2)} for the whole system; the rest of the machine takes ${share}%`}
                      >
                        <rect className="leg-bar-hatch" x={`${g.system}%`} y={2} width={`${Math.max(0, g.engine - g.system)}%`} height={BAR_H - 4} fill="url(#leg-hatch)" />
                        <rect className="leg-bar-system" x={0} y={2} width={`${g.system}%`} height={BAR_H - 4} rx={1} />
                        <rect className="leg-bar-outline" x={0} y={2.5} width={`${g.engine}%`} height={BAR_H - 5} rx={1} />
                      </svg>
                      {by && glyph && winner && (
                        <span className="leg-beaten" title={beatenTitle(glyph, winner)}>
                          beaten by {by.toUpperCase()}
                        </span>
                      )}
                    </div>
                  </td>
                </tr>
              )}
            </tbody>
          );
        })}
      </table>
      <div className="mini">
        Every leg runs one model — ~13B-class, 4-bit weights — at the same
        precision, so the rows compare chips rather than quantizations.
        Each row is the last second of that run; the run in progress shows
        live values. Rates and watts are illustrative estimates.
      </div>
      <div className="mini">
        Hatched: energy per token spent outside the engine. A row is marked
        beaten when another finished row is at least as fast, as efficient
        for the whole system, as low in watts and as quiet (within 0.5 dB(A)).
      </div>
    </div>
  );
}
