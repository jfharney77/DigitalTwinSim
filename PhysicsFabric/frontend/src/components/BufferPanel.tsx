import {
  CHART_H,
  CHART_W,
  PAD_B,
  PAD_L,
  PAD_R,
  PAD_T,
  alphaLabel,
  crossoverLabel,
  hotPortsForStaticToWin,
  mbY,
  scaleMaxMb,
  sendersLabel,
  seriesPath,
  stopIndex,
  stopX,
  yTicks,
} from "../bufferCurve";
import type { BufferReport, Explain, FabricConfig, PfcReadout } from "../types";

// How the lossless ports share the packet buffer (DCI-139): static slices
// against the dynamic threshold. Every number here comes from POST
// /api/buffer for the build on screen, or from the trace's pfc readout.

const LIMIT = "#2596be";
const RESERVE = "#e8c33d";
const QUIET = "#e07b28";
const SLICE = "#8fa3bd";
const LABEL = "#8a95a5";
const GRID = "#1f2935";
const PLOT_BG = "#0d1420";
const MARK = "#e6edf5";

function Key({ color, dashed = false, children }: { color: string; dashed?: boolean; children: React.ReactNode }) {
  return (
    <span className="buffer-key">
      <span
        className="buffer-swatch"
        style={{ borderTop: `2px ${dashed ? "dashed" : "solid"} ${color}` }}
      />
      {children}
    </span>
  );
}

export function BufferPanel({
  report,
  config,
  pfc,
  onChange,
  explains = [],
  explainOn = false,
}: {
  report: BufferReport | null;
  config: FabricConfig;
  /** The trace's readout at the cursor, when the run is lossless Ethernet. */
  pfc: PfcReadout | null;
  onChange: (c: FabricConfig) => void;
  explains?: Explain[];
  explainOn?: boolean;
}) {
  if (!report) return null;
  const rows = report.dynamic;
  const dynamicOn = config.bufferPolicy === "dynamic";
  const alpha = config.bufferAlpha ?? report.defaultAlpha;
  const at = stopIndex(rows, alpha);
  const row = rows[at];
  const max = scaleMaxMb(report);
  const baseY = CHART_H - PAD_B;
  const hot = report.hotPorts;
  const explain = explains.find((e) => e.id === "buffer-sharing");

  const setPolicy = (dynamic: boolean) => {
    const next: FabricConfig = { ...config };
    if (dynamic) next.bufferPolicy = "dynamic";
    else delete next.bufferPolicy;
    onChange(next);
  };
  const setAlpha = (index: number) => {
    const a = rows[index].alpha ?? report.defaultAlpha;
    const next: FabricConfig = { ...config };
    if (a === report.defaultAlpha) delete next.bufferAlpha;
    else next.bufferAlpha = a;
    onChange(next);
  };

  const staticWins = hotPortsForStaticToWin(row.crossoverPorts ?? report.losslessPorts);
  const live = dynamicOn ? pfc : null;

  return (
    <div className="an-panel buffer-sharing" data-policy={dynamicOn ? "dynamic" : "static"}>
      <h2>Buffer sharing</h2>
      <label className="field cfg-row">
        <span className="cfg-label">Buffer policy</span>
        <select
          value={dynamicOn ? "dynamic" : "static"}
          aria-label="How lossless ports share the packet buffer"
          onChange={(e) => setPolicy(e.target.value === "dynamic")}
        >
          <option value="static">Static slices</option>
          <option value="dynamic">Dynamic threshold</option>
        </select>
      </label>
      <label className="field">
        Dynamic threshold α = {row.alpha}
        <input
          type="range" min={0} max={rows.length - 1} step={1} value={at}
          aria-label="Alpha: how many times the free buffer one port may fill"
          aria-valuetext={`alpha ${row.alpha}`}
          onChange={(e) => setAlpha(+e.target.value)}
        />
      </label>
      <table className="buffer-table">
        <thead>
          <tr>
            <td />
            <th scope="col">static slices</th>
            <th scope="col">dynamic, α = {row.alpha}</th>
          </tr>
        </thead>
        <tbody>
          <tr
            className="buffer-first-pause"
            data-static={sendersLabel(report.static.firstPause, report.maxSenders)}
            data-dynamic={sendersLabel(row.firstPause, report.maxSenders)}
          >
            <th scope="row" title="Synchronized senders into one receiver at the first PFC pause, through this leaf's uplinks">first pause, senders</th>
            <td>{sendersLabel(report.static.firstPause, report.maxSenders)}</td>
            <td>{sendersLabel(row.firstPause, report.maxSenders)}</td>
          </tr>
          <tr>
            <th scope="row">XOFF per port, {hot} hot</th>
            <td>{report.static.xoffMb.toFixed(2)} MB</td>
            <td>{row.xoffMb.toFixed(2)} MB</td>
          </tr>
          <tr>
            <th scope="row">one hot port alone</th>
            <td>{report.static.onePortMb.toFixed(2)} MB</td>
            <td>{row.onePortMb.toFixed(2)} MB</td>
          </tr>
          <tr>
            <th scope="row" title={`Of the ${report.poolMb.toFixed(2)} MB the ports share. A static slice is never lent, so nothing is counted as free.`}>left free, {hot} hot</th>
            <td>slices</td>
            <td>{(row.reserveMb ?? 0).toFixed(2)} MB</td>
          </tr>
          <tr>
            <th scope="row" title="What a port that was quiet can queue when its burst starts, before the hot ports have given anything back">quiet port's first fill</th>
            <td>{report.static.victimFillMb.toFixed(2)} MB</td>
            <td>{row.victimFillMb.toFixed(2)} MB</td>
          </tr>
        </tbody>
      </table>
      <svg
        className="buffer-curve" viewBox={`0 0 ${CHART_W} ${CHART_H}`} role="img"
        aria-label={`Buffer sharing against alpha with ${hot} ports hot. From alpha ${rows[0].alpha} to ${rows[rows.length - 1].alpha} the per-port limit rises from ${rows[0].xoffMb} to ${rows[rows.length - 1].xoffMb} megabytes, the free reserve falls from ${rows[0].reserveMb} to ${rows[rows.length - 1].reserveMb}, and the first pause moves from ${rows[0].firstPause} to ${rows[rows.length - 1].firstPause} senders. The static slice is ${report.static.xoffMb} megabytes and pauses at ${report.static.firstPause}.`}
      >
        <rect x={0} y={0} width={CHART_W} height={CHART_H} fill={PLOT_BG} stroke={GRID} strokeWidth={0.5} />
        {yTicks(max).map((v) => (
          <g key={v}>
            <line x1={PAD_L} x2={CHART_W - PAD_R} y1={mbY(v, max)} y2={mbY(v, max)} stroke={GRID} strokeWidth={0.5} />
            <text x={PAD_L - 4} y={mbY(v, max) + 2.5} textAnchor="end" fill={LABEL} fontSize={6.5} fontFamily="monospace">
              {v}
            </text>
          </g>
        ))}
        <text x={3} y={PAD_T + 5} fill={LABEL} fontSize={6.5} fontFamily="monospace">MB</text>
        <rect
          className="buffer-alpha-mark"
          x={stopX(at, rows.length) - 0.6} y={PAD_T} width={1.2} height={baseY - PAD_T}
          fill={MARK} opacity={dynamicOn ? 0.7 : 0.35}
        />
        <line
          x1={PAD_L} x2={CHART_W - PAD_R}
          y1={mbY(report.static.xoffMb, max)} y2={mbY(report.static.xoffMb, max)}
          stroke={SLICE} strokeWidth={0.9} strokeDasharray="3 2"
        />
        <path d={seriesPath(rows.map((r) => r.reserveMb ?? 0), max)} fill="none" stroke={RESERVE} strokeWidth={1.3} />
        <path d={seriesPath(rows.map((r) => r.victimFillMb), max)} fill="none" stroke={QUIET} strokeWidth={1.3} />
        <path d={seriesPath(rows.map((r) => r.xoffMb), max)} fill="none" stroke={LIMIT} strokeWidth={1.4} />
        {rows.map((r, i) => (
          <g key={i}>
            <circle cx={stopX(i, rows.length)} cy={mbY(r.xoffMb, max)} r={i === at ? 2.4 : 1.4} fill={LIMIT} />
            <text x={stopX(i, rows.length)} y={baseY + 9} textAnchor="middle" fill={i === at ? MARK : LABEL} fontSize={6.5} fontFamily="monospace">
              {alphaLabel(r.alpha ?? 1)}
            </text>
            <text x={stopX(i, rows.length)} y={baseY + 20} textAnchor="middle" fill={i === at ? MARK : LABEL} fontSize={6.5} fontFamily="monospace">
              {sendersLabel(r.firstPause, report.maxSenders)}
            </text>
          </g>
        ))}
        <text x={3} y={baseY + 9} fill={LABEL} fontSize={6.5} fontFamily="monospace">α</text>
        <text x={3} y={baseY + 20} fill={LABEL} fontSize={6.5} fontFamily="monospace">pause</text>
      </svg>
      <div className="mini buffer-legend">
        <Key color={LIMIT}>limit per hot port</Key>
        <Key color={RESERVE}>left free</Key>
        <Key color={QUIET}>quiet port's first fill</Key>
        <Key color={SLICE} dashed>static slice</Key>
      </div>
      <div className="mini">
        Against α with {hot} ports hot, in MB. The bottom row is the senders at the first pause.
      </div>
      <div className="mini buffer-crossover">
        A static slice is the larger share only when{" "}
        {staticWins >= report.losslessPorts
          ? `all ${report.losslessPorts} lossless ports`
          : `${staticWins} or more of the ${report.losslessPorts} lossless ports`}{" "}
        are hot at once: more than P − 1/α = {crossoverLabel(row.crossoverPorts ?? 0)}.
        The {report.poolMb.toFixed(2)} MB shared is the buffer less every port's headroom.
      </div>
      {live && live.xoffMb !== undefined && (
        <div className="mini buffer-live">
          This run: dynamic threshold, α = {live.alpha}, {live.hotPorts} uplinks live. Each may hold{" "}
          {live.xoffMb.toFixed(2)} MB, {live.reserveMb?.toFixed(2)} MB stays free, and a quiet port's
          burst can queue {live.victimFillMb?.toFixed(2)} MB before the hot ports give any back.
        </div>
      )}
      {!dynamicOn && (
        <div className="mini buffer-live">
          This run: static slices, {report.static.xoffMb.toFixed(2)} MB a port whether it is busy or idle.
        </div>
      )}
      <div className="mini buffer-estimates">
        The {report.sharedBufferMb} MB buffer{report.alphaEstimated ? " and α are estimates" : " is an estimate"}:
        Dell's SN6000 pages give neither. Static slices, first pause at{" "}
        {sendersLabel(report.static.firstPause, report.maxSenders)} senders, is what this twin showed
        before it modelled the dynamic threshold.
      </div>
      {explainOn && explain && (
        <div className="mini explain-card">
          <div className="explain-eq">{explain.equation}</div>
          <div>{explain.explanation}</div>
          <div className="explain-chain">{explain.inputs.join(" → ")}</div>
        </div>
      )}
    </div>
  );
}
