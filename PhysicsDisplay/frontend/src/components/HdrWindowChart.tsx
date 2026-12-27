import type { HdrWindow, SimState } from "../types";

// TI-032: achievable HDR luminance against how much of the screen is bright,
// drawn under the zone grid. The curve is the backend's (GET /api/hdr-window);
// the dot is the trace's current frame, and only when it shows HDR.

const W = 320, H = 130, L = 38, R = 8, T = 8, B = 28;

export function HdrWindowChart({ data, state, dimming }: {
  data: HdrWindow; state: SimState | null; dimming: boolean;
}) {
  const c = data.classes.find((x) => x.model === "miniled-32");
  if (!c) return null;
  const curve = dimming ? c.dimmingOn : c.dimmingOff ?? c.dimmingOn;
  const x = (pct: number) => L + ((pct - 2) / 98) * (W - L - R);
  const y = (nits: number) => T + (1 - nits / c.peakNits) * (H - T - B);
  const showing = state?.on && state.content === "hdr";
  const lit = showing ? Math.round(state.litFraction * 100) : null;
  const nits = showing ? state.peakNits ?? c.peakNits : null;
  return (
    <figure className="hdr-window">
      <figcaption>
        <strong>HDR peak by window size</strong>
        <span className="mini badge-estimate">
          {dimming ? "estimate: backlight ceiling" : "model's choice: held at SDR level"}
        </span>
      </figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img"
           aria-label={`HDR luminance against lit share of the screen, local dimming ${
             dimming ? "on" : "off"}: ${Math.round(curve[0].nits)} nits at 2 percent, ${
             Math.round(curve[curve.length - 1].nits)} nits at 100 percent`}>
        {[0, c.peakNits / 2, c.peakNits].map((v) => (
          <text key={v} x={L - 5} y={y(v) + 3} textAnchor="end">{v}</text>
        ))}
        {[2, 50, 100].map((v) => (
          <text key={v} x={x(v)} y={H - 15}
                textAnchor={v === 100 ? "end" : "middle"}>{v}%</text>
        ))}
        <text x={(L + W - R) / 2} y={H - 3} textAnchor="middle">
          share of the screen lit (vertical: nits)
        </text>
        <polyline className="hdr-window-curve"
                  points={curve.map((p) => `${x(p.litPct)},${y(p.nits)}`).join(" ")} />
        {lit !== null && nits !== null && (
          <circle className="hdr-window-now" cx={x(lit)} cy={y(nits)} r={4} />
        )}
      </svg>
      <div className="mini">
        {showing
          ? `Now: ${Math.round(nits!)} nits with ${lit}% lit${state.limited ? ", held below the peak" : ""}.`
          : "Choose HDR content to place the current frame on the curve."}
      </div>
      <div className="mini">{data.note}</div>
    </figure>
  );
}
