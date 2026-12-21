import type { ContrastResponse, PanelModel, SimState } from "../types";

// DCI-397: the contrast the viewer sees against the room's light. The curves
// are the backend's (GET /api/contrast), drawn at full brightness; the dot is
// the trace's current frame at its own brightness. The vertical axis is
// logarithmic because the range runs from 2,000:1 to under 100:1.

const W = 320, H = 150, L = 40, R = 8, T = 8, B = 28;
const Y_MIN = 50;
const fmt = (n: number) => Math.round(n).toLocaleString("en-US");

export function ContrastChart({ data, model, state }: {
  data: ContrastResponse; model: PanelModel; state: SimState | null;
}) {
  const c = data.classes.find((x) => x.model === model);
  if (!c) return null;
  // The top of the axis is the class's native contrast (2,000:1 for the IPS
  // Black class, 3,000:1 for the VA class).
  const Y_MAX = Math.max(2000, c.nativeContrast);
  const maxLux = c.curve[c.curve.length - 1].lux;
  const x = (lux: number) => L + (Math.min(lux, maxLux) / maxLux) * (W - L - R);
  const y = (v: number) => {
    const clamped = Math.min(Y_MAX, Math.max(Y_MIN, v));
    return T + (1 - Math.log(clamped / Y_MIN) / Math.log(Y_MAX / Y_MIN)) * (H - T - B);
  };
  const line = (pick: (r: ContrastResponse["classes"][0]["curve"][0]) => number) =>
    c.curve.map((r) => `${x(r.lux).toFixed(1)},${y(pick(r)).toFixed(1)}`).join(" ");
  const band = [
    ...c.curve.map((r) => `${x(r.lux).toFixed(1)},${y(r.contrastLowReflectance).toFixed(1)}`),
    ...[...c.curve].reverse().map((r) => `${x(r.lux).toFixed(1)},${y(r.contrastHighReflectance).toFixed(1)}`),
  ].join(" ");
  const now = state?.on && state.contrastSeen != null && state.ambientLux != null
    ? { lux: state.ambientLux, seen: state.contrastSeen } : null;
  const office = c.table.find((r) => r.lux === 300);
  const pct = (v: number) => `${+(v * 100).toFixed(1)}%`;
  return (
    <figure className="contrast-chart">
      <figcaption>
        <strong>Contrast you see by room light</strong>
        <span className="mini badge-estimate">
          estimate: screen reflectance {pct(data.reflectance)}, band {pct(data.reflectanceLow)} to {pct(data.reflectanceHigh)}
        </span>
      </figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img"
           aria-label={`Contrast seen against room light at full brightness: ${
             fmt(c.nativeContrast)} to 1 in the dark${office
             ? `, ${fmt(office.contrast)} to 1 at 300 lux, where an ordinary IPS panel shows ${fmt(office.ordinary)} to 1`
             : ""}`}>
        {[50, 100, 300, 1000, Y_MAX].map((v) => (
          <text key={v} x={L - 5} y={y(v) + 3} textAnchor="end">{fmt(v)}:1</text>
        ))}
        {[0, 300, 500, maxLux].map((v) => (
          <text key={v} x={x(v)} y={H - 15}
                textAnchor={v === maxLux ? "end" : v === 0 ? "start" : "middle"}>{fmt(v)}</text>
        ))}
        <text x={(L + W - R) / 2} y={H - 3} textAnchor="middle">
          room light on the screen, lux (vertical: contrast, log scale)
        </text>
        <polygon className="contrast-band" points={band} />
        <polyline className="contrast-ordinary" points={line((r) => r.ordinary)} />
        <polyline className="contrast-curve" points={line((r) => r.contrast)} />
        {now && <circle className="contrast-now" cx={x(now.lux)} cy={y(now.seen)} r={4} />}
      </svg>
      <div className="mini contrast-key">
        <span><i className="key-line key-solid" /> this panel, {fmt(c.nativeContrast)}:1 native (Dell)</span>
        <span><i className="key-line key-dashed" /> ordinary IPS, {fmt(data.ordinaryContrast)}:1 (estimate)</span>
        <span><i className="key-band" /> reflectance band</span>
      </div>
      <div className="mini">
        {now
          ? `Now: ${fmt(now.seen)}:1 at ${fmt(now.lux)} lux and ${state!.whiteNits?.toFixed(0)} nits of white.`
          : "The screen is asleep: there is no picture to place on the curve."}
        {" "}Curves are drawn at full brightness ({fmt(c.whiteNits)} nits). Half of the
        advantage over ordinary IPS is gone by {fmt(c.halfAdvantageLux)} lux
        ({fmt(c.halfAdvantageLuxHighReflectance)} to {fmt(c.halfAdvantageLuxLowReflectance)} across the band).
      </div>
      <div className="mini">{data.equation}. {data.note}</div>
    </figure>
  );
}
