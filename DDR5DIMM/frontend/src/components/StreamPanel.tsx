import type { BurstState, ModuleRequest, ModuleVerdict, Options } from "../types";
import { lanes, summary } from "../stream";

const RAIL: Record<BurstState["railMadeOn"], string> = {
  module: "on the module (PMIC)",
  board: "on the motherboard",
  none: "not yet",
};

// The trace step's counters.
export function BurstCounters({
  state: s,
  stepIndex,
  stepCount,
}: {
  state: BurstState | null;
  stepIndex: number;
  stepCount: number;
}) {
  return (
    <div className="an-panel burst-counters">
      <h2>
        Step {stepCount ? stepIndex + 1 : 0} of {stepCount}
      </h2>
      <div className="stat"><span>module</span><span className="generation">{s ? `${s.generation}-${s.mts}` : "—"}</span></div>
      <div className="stat"><span>slot supplies</span><span className="board-volts">{s ? `${s.boardVolts} V` : "—"}</span></div>
      <div className="stat"><span>DRAM rail</span><span className="dram-volts">{s ? (s.dramVolts ? `${s.dramVolts} V, made ${RAIL[s.railMadeOn]}` : "none yet") : "—"}</span></div>
      <div className="stat"><span>channels</span><span className="channels">{s ? `${s.channels} x ${s.busBits} data bits` : "—"}</span></div>
      <div className="stat"><span>lines in flight</span><span className="in-flight">{s ? s.linesInFlight : "—"}</span></div>
      <div className="stat"><span>one burst</span><span className="burst">{s ? (s.burstNs ? `${s.burstNs} ns` : "no data yet") : "—"}</span></div>
      <div className="stat"><span>data / ECC moved</span><span>{s ? `${s.dataBytes} B / ${s.eccBytes} B` : "—"}</span></div>
      <div className="stat"><span>delivered</span><span className="delivered">{s ? `${s.deliveredGbs} GB/s` : "—"}</span></div>
      <div className="stat"><span>peak</span><span className="peak">{s ? `${s.peakGbs} GB/s` : "—"}</span></div>
      <div className="mini">
        Bandwidth is transfer rate x data bits / 8. It is arithmetic: refresh,
        bank conflicts and scheduling take a share no step models.
      </div>
    </div>
  );
}

const SHARES = [50, 60, 75, 90, 100];
const LINES = [64, 1024, 4096, 65536];

// The reader's own stream. Every speed comes from GET /api/options.
export function StreamControls({
  options,
  request,
  onRequest,
}: {
  options: Options | null;
  request: ModuleRequest;
  onRequest: (r: ModuleRequest) => void;
}) {
  const pick = (
    label: string,
    value: number,
    list: { id: number; label: string }[],
    onPick: (v: number) => void,
  ) => (
    <label className="field">
      {label}
      <select aria-label={label} value={value} onChange={(e) => onPick(Number(e.target.value))}>
        {list.map((o) => (
          <option key={o.id} value={o.id}>
            {o.label}
          </option>
        ))}
      </select>
    </label>
  );
  return (
    <div className="an-panel order-panel">
      <h2>Your stream</h2>
      {pick(
        "Speed",
        request.mts,
        (options?.speeds ?? [request.mts]).map((m) => ({ id: m, label: `DDR5-${m}` })),
        (v) => onRequest({ ...request, mts: v }),
      )}
      {pick(
        "Cache lines",
        request.lines,
        LINES.map((n) => ({ id: n, label: n.toLocaleString("en-US") })),
        (v) => onRequest({ ...request, lines: v }),
      )}
      {pick(
        "Share on subchannel A",
        request.shareOnA,
        SHARES.map((p) => ({ id: p, label: `${p}%` })),
        (v) => onRequest({ ...request, shareOnA: v }),
      )}
    </div>
  );
}

// POST /api/module, drawn as one busy bar per subchannel and in words.
export function StreamPanel({ verdict: v }: { verdict: ModuleVerdict }) {
  const W = 100;
  const rows = lanes(v);
  return (
    <section className="an-card stream-panel">
      <h3 className="curve-title">Your stream</h3>
      <svg className="lanes" viewBox={`0 0 ${W} ${rows.length * 10 + 2}`} role="img"
           aria-label={`Busy time of each subchannel: ${rows.map((r) => `${r.label} ${r.text}`).join("; ")}`}>
        {rows.map((r, i) => (
          <g key={r.id} className={`lane lane-${r.id}`}>
            <text className="lane-label" x={0} y={i * 10 + 6}>{r.label}</text>
            <rect className="lane-track" x={26} y={i * 10 + 2} width={W - 27} height={6} rx={0.8} />
            <rect className="lane-busy" x={26} y={i * 10 + 2} width={(W - 27) * r.busy} height={6} rx={0.8}
                  opacity={0.25} />
            <text className="lane-text" x={27.5} y={i * 10 + 6.1}>{r.text}</text>
          </g>
        ))}
      </svg>
      <p className="board-line">
        <strong className="delivered-line">
          {v.request.lines.toLocaleString("en-US")} lines at DDR5-{v.request.mts}: {summary(v)}
        </strong>
        , finished in {v.finishNs.toLocaleString("en-US")} ns. {v.note}
      </p>
      <dl className="board-facts">
        <dt>One burst</dt>
        <dd>{v.burstNs} ns for 64 bytes on one subchannel, {v.subchannelGbs} GB/s each</dd>
        <dt>Beside</dt>
        <dd className="beside">
          One 64-bit bus at {v.request.mts} MT/s: {v.wideBusGbs} GB/s. A DDR4-3200 RDIMM: {v.ddr4Gbs} GB/s.
        </dd>
      </dl>
    </section>
  );
}
