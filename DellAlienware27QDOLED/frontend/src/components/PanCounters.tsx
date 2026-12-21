import type { LinkRow, PanResponse, PanState } from "../types";
import { limitWords, winnerWords } from "../strip";

// The hero counter is how many steps so far the crossover rule and the
// arithmetic have disagreed about which monitor is finer. It exists to read
// 0. Every number is computed by the backend (engine.py, detail.py, link.py);
// nothing is worked out here.

function pct(share: number): string {
  return `${(100 * share).toFixed(0)}%`;
}

function count(n: number): string {
  return n.toLocaleString("en-US");
}

function linkCell(row: LinkRow | undefined) {
  if (!row) return <td>—</td>;
  return (
    <td>
      {row.gbps.toFixed(2)} Gb/s
      <span className="contract-terms">
        {pct(row.share)} of {row.capacityGbps}: {row.fits ? "fits" : "does not fit"}
      </span>
    </td>
  );
}

export function PanCounters({
  state,
  stepIndex,
  stepCount,
  tables,
}: {
  state: PanState | null;
  stepIndex: number;
  stepCount: number;
  tables: PanResponse | null;
}) {
  const panels = tables?.panels ?? [];
  const links = tables?.links ?? [];
  const clocks = [...new Map(links.map((r) => [`${r.panel}-${r.clockBasis}`, r])).values()];
  return (
    <>
      <div className="an-panel">
        <h2>Telemetry</h2>
        <div className="stat">
          <span>step</span>
          <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
        </div>
        <div className="stat">
          <span>wrong calls by the crossover rule</span>
          <span className="hero wrong-calls">{state ? state.wrongCalls : "—"}</span>
        </div>
        <div className="stat">
          <span>speed of the pan</span>
          <span className="hero">{state ? `${state.speedMmS} mm/s` : "—"}</span>
        </div>
        <div className="stat">
          <span>finer at this speed</span>
          <span className="winner">{state ? winnerWords(state.winner) : "—"}</span>
        </div>
        <div className="stat">
          <span>AW2725Q, finest detail</span>
          <span className="hero">{state ? `${state.qDetailMm.toFixed(3)} mm` : "—"}</span>
        </div>
        <div className="stat">
          <span>AW2725Q, what sets it</span>
          <span>{state ? `${limitWords(state.qLimit)} (${state.qMotionMm.toFixed(3)} mm a frame)` : "—"}</span>
        </div>
        <div className="stat">
          <span>AW2725D, finest detail</span>
          <span className="hero">{state ? `${state.dDetailMm.toFixed(3)} mm` : "—"}</span>
        </div>
        <div className="stat">
          <span>AW2725D, what sets it</span>
          <span>{state ? `${limitWords(state.dLimit)} (${state.dMotionMm.toFixed(3)} mm a frame)` : "—"}</span>
        </div>
        <div className="stat">
          <span>AW2725Q over AW2725D</span>
          <span>{state ? `${state.detailRatio.toFixed(2)} (under 1: the 4K panel is finer)` : "—"}</span>
        </div>
        <div className="stat">
          <span>screen widths a second</span>
          <span>{state ? state.screenWidthsPerS.toFixed(3) : "—"}</span>
        </div>
        <div className="stat">
          <span>pixels a second, AW2725Q</span>
          <span>{state ? count(state.qPixelsPerS) : "—"}</span>
        </div>
        <div className="stat">
          <span>pixels a second, AW2725D</span>
          <span>{state ? count(state.dPixelsPerS) : "—"}</span>
        </div>
        <div className="stat">
          <span>pixel response, left out</span>
          <span>{state ? `${state.gtgSmearMm.toFixed(3)} mm` : "—"}</span>
        </div>
        <div className="mini" style={{ marginTop: 8 }}>
          Finest detail is the larger of one pixel and the movement in one
          frame, for an eye that follows the object. The pitches and refresh
          rates are Dell's; the model, the speeds and the step times are this
          twin's. The 0.03 ms pixel response Dell quotes is shown and not added.
        </div>
      </div>
      <div className="an-panel">
        <h2>The two monitors</h2>
        <table className="contract-table">
          <thead>
            <tr>
              <th>Monitor</th>
              <th>Pixel</th>
              <th>Movement sets detail above</th>
            </tr>
          </thead>
          <tbody>
            {panels.map((p) => (
              <tr key={p.id}>
                <td>
                  {p.model}
                  <span className="contract-terms">
                    {p.widthPx} x {p.heightPx}, {p.hz} Hz
                  </span>
                  <span className="contract-terms">${p.priceUsd.toFixed(2)}, read 2026-12-18</span>
                </td>
                <td>
                  {p.pitchMm} mm
                  <span className="contract-terms">{p.ppi} PPI</span>
                  <span className="contract-terms">1 arcminute at {Math.round(p.arcminuteMm)} mm</span>
                </td>
                <td>
                  {p.thresholdMmS.toFixed(1)} mm/s
                  <span className="contract-terms">{count(p.pixelsPerS)} pixels a second</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="mini" style={{ marginTop: 8 }}>
          Resolution, refresh rate, pitch, PPI and price are Dell's. The rest
          is arithmetic. The two cross at {tables ? tables.crossoverMmS.toFixed(1) : "—"} mm/s.
          Still, the 4K panel is {tables ? tables.stillRatio.toFixed(1) : "—"} times finer; above
          both thresholds it smears {tables ? tables.fastBlurRatio.toFixed(2) : "—"} times as far;
          at any speed it asks for {tables ? tables.pixelRatio.toFixed(2) : "—"} times the pixels.
          One arcminute is a convention for normal sight, not a limit on what anyone can see.
        </div>
      </div>
      <div className="an-panel">
        <h2>Does it fit the cable uncompressed?</h2>
        {clocks.map((c) => {
          const rows = links.filter((r) => r.panel === c.panel && r.clockBasis === c.clockBasis);
          const find = (port: string, bits: number) =>
            rows.find((r) => r.port === port && r.bitsPerColour === bits);
          const model = panels.find((p) => p.id === c.panel)?.model ?? c.panel;
          return (
            <table className="contract-table settings-table" key={`${c.panel}-${c.clockBasis}`}>
              <thead>
                <tr>
                  <th>
                    {model}, {c.clockMhz.toFixed(2)} MHz
                    <span className="contract-terms">{c.clockLabel}</span>
                  </th>
                  <th>8 bits a colour</th>
                  <th>10 bits a colour</th>
                </tr>
              </thead>
              <tbody>
                {["dp14", "hdmi21"].map((port) => (
                  <tr key={port}>
                    <td>
                      {find(port, 8)?.portLabel}
                      <span className="contract-terms">{find(port, 8)?.dellSays}</span>
                    </td>
                    {linkCell(find(port, 8))}
                    {linkCell(find(port, 10))}
                  </tr>
                ))}
              </tbody>
            </table>
          );
        })}
        <div className="mini" style={{ marginTop: 8 }}>
          Arithmetic: pixel clock times bits a pixel at full colour, against
          25.92 Gb/s for DisplayPort 1.4 and 42.67 Gb/s for HDMI 2.1. The
          AW2725Q's pixel clock is an estimate under two blanking rules,
          because its guide was not read; the AW2725D's is Dell's own. At the
          3 to 1 that VESA gives as DSC's most, every row fits. Half-resolution
          colour (4:2:0) would also fit HDMI; Dell does not say which is used.
        </div>
      </div>
    </>
  );
}
