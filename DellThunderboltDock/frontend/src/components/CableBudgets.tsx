import type { DockAnatomy, DockState, RegionKind } from "../types";
import { kindStyles } from "@twinsim/twin-ui";
import {
  ADAPTER_RATING_W, LANES, LANE_GBPS, PUBLISHED_MAXIMA_W, laneFill, pour, strokeFor,
} from "../budgets";
import type { StrandKind } from "../budgets";

// Two layers inside DockView's SVG (DCI-276), in the map's own units with the
// margin already applied by the caller: the watt bar under the adapter, and the
// cable's four lanes opened out in the empty band below the dock.
const STYLE = kindStyles<RegionKind>(["host", "pd", "network"]);
const DIM = "#8494aa";

const STRAND: Record<StrandKind, { label: string; fill: string }> = {
  display: { label: "displays", fill: "var(--accent)" },
  pcie: { label: "PCIe", fill: STYLE.pd.stroke },
  ethernet: { label: "Ethernet", fill: STYLE.network.stroke },
  usb: { label: "USB", fill: STYLE.host.stroke },
  upstream: { label: "back to laptop", fill: DIM },
};

const BAR = { x: 88, bottom: 44, top: 25, w: 3 };

export function WattBar({ state }: { state: DockState }) {
  const y = (w: number) => BAR.bottom - (w / PUBLISHED_MAXIMA_W) * (BAR.bottom - BAR.top);
  const parts = [
    { label: "laptop", watts: state.hostWatts, fill: STYLE.pd.stroke },
    { label: "ports", watts: state.downstreamWatts, fill: STYLE.host.stroke },
    { label: "dock", watts: state.dockWatts, fill: DIM },
  ];
  let base = 0;
  return (
    <g className="watt-bar" data-adapter={state.adapterWatts}>
      <title>{`The adapter delivers ${state.adapterWatts} W of its ${ADAPTER_RATING_W} W rating`}</title>
      <defs>
        <pattern id="tb-ghost" width="0.9" height="0.9" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <line x1="0" y1="0" x2="0" y2="0.9" stroke={DIM} strokeWidth="0.3" />
        </pattern>
      </defs>
      <rect x={BAR.x} y={BAR.top} width={BAR.w} height={BAR.bottom - BAR.top} fill="none" stroke="#34465e" strokeWidth={0.2} />
      <rect x={BAR.x} y={BAR.top} width={BAR.w} height={y(ADAPTER_RATING_W) - BAR.top} fill="url(#tb-ghost)" />
      {parts.map((p, i) => {
        const from = base;
        base += p.watts;
        return (
          <g key={p.label}>
            <rect x={BAR.x} y={y(base)} width={BAR.w} height={y(from) - y(base)} fill={p.fill} />
            <rect x={BAR.x} y={46 + i * 1.9} width={1.1} height={1.1} fill={p.fill} />
            <text x={BAR.x + 1.8} y={47 + i * 1.9} fontSize={1.3} fill={DIM}>{`${p.label} ${p.watts} W`}</text>
          </g>
        );
      })}
      <line x1={BAR.x - 0.6} x2={BAR.x + BAR.w + 0.6} y1={y(ADAPTER_RATING_W)} y2={y(ADAPTER_RATING_W)} stroke="var(--accent)" strokeWidth={0.3} />
      <text x={BAR.x + 4} y={25.2} fontSize={1.2} fill={DIM}>max 370.5 W</text>
      <text x={BAR.x + 4} y={28} fontSize={1.2} fill={DIM}>rated 330 W</text>
    </g>
  );
}

const TUBE = { x: 6, y: 48.6, w: 52, lane: 1.3 };

export function LaneTube({ state, anatomy }: { state: DockState; anatomy: DockAnatomy }) {
  const cable = anatomy.regions.find((r) => r.kind === "cable");
  const f = laneFill(state);
  const pieces = [...pour(f.down, 0), ...pour(f.up, f.lanesDown)];
  const perGbps = TUBE.w / LANE_GBPS;
  const ly = (i: number) => TUBE.y + i * TUBE.lane;
  return (
    <g className="lane-tube" data-lanes-down={f.lanesDown} data-lanes-up={f.lanesUp}>
      <title>{`Toward the dock ${state.tunnelledGbps} of ${state.linkDownGbps} Gb/s; back to the laptop ${state.upstreamGbps} of ${state.linkUpGbps} Gb/s`}</title>
      {cable && (
        <line x1={cable.x + cable.w / 2} x2={cable.x + cable.w / 2} y1={cable.y + cable.h} y2={TUBE.y} stroke="#34465e" strokeWidth={0.25} strokeDasharray="0.8 0.6" />
      )}
      {Array.from({ length: LANES }, (_, i) => {
        const back = f.lanesDown > 0 && i >= f.lanesDown;
        return (
          <g key={i}>
            <rect x={TUBE.x} y={ly(i)} width={TUBE.w} height={TUBE.lane - 0.2} fill="#0d1420" stroke="#34465e" strokeWidth={0.15} />
            {f.lanesDown > 0 && (
              <path
                className="lane-chevron"
                d={`M${TUBE.x - 2.4} ${ly(i) + 0.1} l1 0.45 l-1 0.45`}
                fill="none" stroke="var(--accent)" strokeWidth={0.25}
                style={{ transform: `rotate(${back ? 180 : 0}deg)` }}
              />
            )}
          </g>
        );
      })}
      {pieces.map((p, i) => {
        const w = p.gbps * perGbps;
        const x = p.kind === "upstream" ? TUBE.x + TUBE.w - p.start * perGbps - w : TUBE.x + p.start * perGbps;
        return <rect key={i} x={x} y={ly(p.lane) + 0.1} width={w} height={TUBE.lane - 0.4} fill={STRAND[p.kind].fill} />;
      })}
      <text x={TUBE.x + TUBE.w + 2} y={TUBE.y + 1.1} fontSize={1.3} fill={DIM}>
        {f.lanesDown ? `to dock ${state.tunnelledGbps} of ${state.linkDownGbps} Gb/s` : "no link yet"}
      </text>
      {f.lanesDown > 0 && (
        <text x={TUBE.x + TUBE.w + 2} y={TUBE.y + 3} fontSize={1.3} fill={DIM}>
          {`to laptop ${state.upstreamGbps} of ${state.linkUpGbps} Gb/s`}
        </text>
      )}
    </g>
  );
}

// Power from the stage to the ports runs down the gap beside the port column.
export function PortStub({ state }: { state: DockState }) {
  if (state.downstreamWatts <= 0) return null;
  return (
    <path className="port-stub" d="M61 16 V36 H62 M61 25 H62" fill="none" stroke="#c97a6a" strokeWidth={strokeFor(state.downstreamWatts)}>
      <title>{`The ports draw ${state.downstreamWatts} W`}</title>
    </path>
  );
}

export function BudgetKey({ state }: { state: DockState }) {
  const f = laneFill(state);
  return (
    <div className="mini budget-key">
      {[...f.down, ...f.up].map((s) => (
        <span key={s.kind} className="budget-key-item">
          <i style={{ background: STRAND[s.kind].fill }} />
          {STRAND[s.kind].label} {s.gbps} Gb/s
        </span>
      ))}
      <p>
        Power lines are drawn thicker as they carry more watts. The hatched part of the bar is Dell's
        published maxima, 300 W for a laptop and 70.5 W for the ports, which add to 370.5 W before the
        dock's own draw. The 330 W adapter cannot meet them all at once. Below the map are the cable's four
        lanes; an arrow shows which way each one runs. Tunnels fill the lanes in order here, which is a
        drawing choice, and the trace gives only a total for traffic back to the laptop.
      </p>
    </div>
  );
}
