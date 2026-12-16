import { kindStyles } from "@twinsim/twin-ui";
import { axis, laneChips, laneTotals, steadySpan } from "../actorLanes";
import type { Lane } from "../actorLanes";
import type { OnboardState, RegionKind } from "../types";
import { elapsed } from "./OnboardCounters";
import "./ActorStrip.css";

// DCI-261. Who acted, and for how long, on the trace's own clock. Each lane
// borrows the colour of the map block its work lights.
const LANES: { id: Lane; label: string; kind: RegionKind }[] = [
  { id: "site", label: "Person at the site", kind: "network" },
  { id: "device", label: "The device", kind: "identity" },
  { id: "orchestrator", label: "Orchestrator", kind: "orchestrator" },
  { id: "office", label: "Person at head office", kind: "catalog" },
];
const STYLE = kindStyles(LANES.map((l) => l.kind));

const CHIP_TEXT: Partial<Record<string, string>> = {
  power: "plug in",
  attest: "prove identity",
  onboard: "claim",
  provision: "install OS and platform",
  blueprint: "blueprint",
  workload: "start apps",
  quarantine: "refused",
  recovered: "check and set up the replacement",
  waiting: "set up three devices",
  proving: "prove identity",
  claimed: "claim",
  managed: "set up the fourth",
};

const W = 800;
const LEFT = 150; // lane labels
const RIGHT = 24;
const TOP = 26; // room for the gap label
const LANE_H = 34;
const CHIP_H = 22;
const GAP_W = 96; // the broken stretch of axis
const INSTANT_W = 18; // an act whose length the trace does not give
const FONT = 12;
const TICK_ROOM = 48;

const span = (s: number) => elapsed(s).replace("t+", "");

export function ActorStrip({
  trace,
  cursor,
  onCursor,
}: {
  trace: OnboardState[];
  cursor: number;
  onCursor: (step: number) => void;
}) {
  if (trace.length < 2) return null;
  const chips = laneChips(trace);
  const segments = axis(trace);
  const steady = steadySpan(trace);
  const totals = laneTotals(chips);
  const instants = chips.filter((c) => c.instant);
  const lanes = LANES.filter(
    (l) => l.id !== "office" || chips.some((c) => c.lane === "office"),
  );

  // One scale for every segment, so lengths compare across a break.
  const worked = segments.reduce((n, s) => n + s.end - s.start, 0);
  const breaks = segments.length - 1;
  const scale =
    (W - LEFT - RIGHT - breaks * (GAP_W + INSTANT_W)) / Math.max(1, worked);
  const starts: number[] = [];
  segments.forEach((_, i) => {
    const before = segments[i - 1];
    starts.push(
      before
        ? starts[i - 1] + (before.end - before.start) * scale + GAP_W + INSTANT_W
        : LEFT,
    );
  });
  const x = (t: number) => {
    const i = segments.findIndex((s) => t >= s.start && t <= s.end);
    return starts[i] + (t - segments[i].start) * scale;
  };
  const laneY = (lane: Lane) =>
    TOP + lanes.findIndex((l) => l.id === lane) * LANE_H;
  const bottom = TOP + lanes.length * LANE_H;
  const H = bottom + 24;

  // Both ends of each segment, then every other step time that has room.
  const ticks: { at: number; text: string }[] = [];
  const addTick = (t: number) => {
    const i = segments.findIndex((s) => t >= s.start && t <= s.end);
    const at = x(t);
    if (ticks.some((k) => Math.abs(k.at - at) < TICK_ROOM)) return;
    ticks.push({
      at,
      text: i === 0 ? span(t) : `+${span(t - segments[i].start)}`,
    });
  };
  segments.forEach((s) => [s.start, s.end].forEach(addTick));
  trace.forEach((s) => addTick(s.elapsedSeconds));

  return (
    <section className="actor-strip">
      <h3>Who acted, and for how long</h3>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="list"
        aria-label="Who did each step, in time order"
      >
        <rect width={W} height={H} rx={8} fill="#0d1420" />
        {lanes.map((l) => (
          <g key={l.id} aria-hidden="true">
            <text
              x={12}
              y={laneY(l.id) + LANE_H / 2 + 4}
              fontSize={FONT}
              fill="#dbe4ee"
            >
              {l.label}
            </text>
            {segments.map((s, i) => (
              <rect
                key={s.start}
                x={starts[i] - (i > 0 ? INSTANT_W : 0)}
                y={laneY(l.id) + (LANE_H - CHIP_H) / 2}
                width={
                  (s.end - s.start) * scale + (i > 0 ? INSTANT_W : 0)
                }
                height={CHIP_H}
                fill="#172231"
              />
            ))}
          </g>
        ))}
        {segments.map(
          (s, i) =>
            i > 0 && (
              <g key={s.start} aria-hidden="true">
                <text
                  x={starts[i] - INSTANT_W - GAP_W / 2}
                  y={17}
                  textAnchor="middle"
                  fontSize={FONT}
                  fill="#dbe4ee"
                >
                  {span(s.gapBefore)} later
                </text>
                {[-4, 4].map((dx) => (
                  <line
                    key={dx}
                    className="actor-break"
                    x1={starts[i] - INSTANT_W - GAP_W / 2 + dx - 5}
                    x2={starts[i] - INSTANT_W - GAP_W / 2 + dx + 5}
                    y1={bottom - 2}
                    y2={TOP + 4}
                    stroke="#8fa1b5"
                    strokeWidth={1.2}
                  />
                ))}
              </g>
            ),
        )}
        {steady && (
          <g
            role="listitem"
            aria-label={`${trace[steady.step].label}: steady state, nobody acts, from ${steady.start} seconds`}
          >
            <line
              className="actor-steady"
              x1={x(steady.start)}
              x2={x(steady.end)}
              y1={laneY("orchestrator") + LANE_H / 2}
              y2={laneY("orchestrator") + LANE_H / 2}
              stroke={
                steady.step === cursor ? "#ffffff" : STYLE.orchestrator.stroke
              }
              strokeWidth={3}
            />
          </g>
        )}
        {chips.map((c) => {
          const lane = lanes.find((l) => l.id === c.lane)!;
          const style = STYLE[lane.kind];
          const left = c.instant ? x(c.end) - INSTANT_W : x(c.start);
          const width = c.instant ? INSTANT_W : (c.end - c.start) * scale;
          const text = CHIP_TEXT[c.phase] ?? "";
          const fits = text !== "" && text.length * FONT * 0.56 + 6 <= width;
          const when = c.instant
            ? `at ${elapsed(c.end)}, length not modelled`
            : `${c.start} to ${c.end} seconds`;
          const name = `${trace[c.step].label}: ${lane.label}, ${when}`;
          const current = c.step === cursor;
          return (
            <g key={c.step} role="listitem">
              <g
                className="actor-chip"
                data-lane={c.lane}
                data-step={c.step}
                role="button"
                tabIndex={0}
                aria-label={name}
                aria-current={current ? "step" : undefined}
                onClick={() => onCursor(c.step)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    onCursor(c.step);
                  }
                }}
              >
                <title>{name}</title>
                <rect
                  x={left + 1}
                  y={laneY(c.lane) + (LANE_H - CHIP_H) / 2}
                  width={Math.max(2, width - 2)}
                  height={CHIP_H}
                  rx={3}
                  fill={style.fill}
                  stroke={current ? "#ffffff" : style.stroke}
                  strokeWidth={current ? 2 : 1}
                />
                {fits && (
                  <text
                    x={left + width / 2}
                    y={laneY(c.lane) + LANE_H / 2 + 4}
                    textAnchor="middle"
                    fontSize={FONT}
                    fill={style.text}
                  >
                    {text}
                  </text>
                )}
              </g>
            </g>
          );
        })}
        {ticks.map((k) => (
          <text
            key={k.at}
            x={k.at}
            y={bottom + 15}
            textAnchor="middle"
            fontSize={FONT}
            fill="#a9b8c8"
            aria-hidden="true"
          >
            {k.text}
          </text>
        ))}
      </svg>
      <p className="mini actor-totals">
        {lanes
          .filter((l) => totals[l.id] > 0)
          .map((l) => `${l.label} ${span(totals[l.id])}`)
          .join(" · ")}
        . Times are illustrative.{" "}
        {steady && "The thin line is the managed site, where nobody acts. "}
        {instants.some((c) => c.lane === "site") &&
          "The narrow block is the second visit, to swap the failed unit. Its length is not modelled, so it is left out of the total. The Orchestrator's last block includes the replacement proving its identity. "}
        {instants.some((c) => c.lane === "office") &&
          "The narrow block is head office loading the missing voucher. Its length is not modelled. The fourth device keeps asking for an owner until then. "}
        Select a block to go to that step.
      </p>
    </section>
  );
}
