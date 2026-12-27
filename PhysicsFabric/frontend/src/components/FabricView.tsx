import type { MapRegion, FabricMap, SimState } from "../types";
import { MapFrame, useAccessibleMap } from "@twinsim/twin-ui";
import { beadRadius, flowTicks, hatchMarks, hatchSpacing, type Segment } from "../linkGlyphs";
import { lagDescription, lagSummary, lagWires } from "../lagWires";

// Label ink: black or white, whichever contrasts more with the fill under it.
// One of the two always reaches 4.58:1 on any opaque colour, so a label stays
// readable at every point of the activity ramp (DCI-035).
function inkFor(fill: string): string {
  if (!/^#[0-9a-f]{6}$/i.test(fill)) return "#ffffff";
  const lin = (i: number) => {
    const c = parseInt(fill.slice(i, i + 2), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  const l = 0.2126 * lin(1) + 0.7152 * lin(3) + 0.0722 * lin(5);
  return (l + 0.05) / 0.05 >= 1.05 / (l + 0.05) ? "#000000" : "#ffffff";
}

// The product architecture diagram, painted by LOAD (0–100%+) rather
// than temperature: blue idle → green working → yellow busy → red
// saturated; loads past 100% (over-demand) clip into deep red.

const MARGIN = 2.5;

const STOPS: [number, string][] = [
  [0.0, "#2c4fd8"],
  [0.35, "#2596be"],
  [0.6, "#7fbf5a"],
  [0.8, "#e8c33d"],
  [0.92, "#e07b28"],
  [1.0, "#c8281e"],
];

function lerpColor(a: string, b: string, f: number): string {
  const pa = [1, 3, 5].map((i) => parseInt(a.slice(i, i + 2), 16));
  const pb = [1, 3, 5].map((i) => parseInt(b.slice(i, i + 2), 16));
  const c = pa.map((v, i) => Math.round(v + (pb[i] - v) * f));
  return `#${c.map((v) => v.toString(16).padStart(2, "0")).join("")}`;
}

export function loadColor(pct: number): string {
  const f = Math.max(0, Math.min(1, pct / 100));
  for (let i = 1; i < STOPS.length; i++) {
    if (f <= STOPS[i][0]) {
      const [f0, c0] = STOPS[i - 1];
      const [f1, c1] = STOPS[i];
      return lerpColor(c0, c1, (f - f0) / (f1 - f0));
    }
  }
  return STOPS[STOPS.length - 1][1];
}

// DCI-106: what a link carries besides its load colour.
const AMBER = "#e8c33d";
const PANEL = "#0d1420";
// DCI-393: a LAG member no flow is ever hashed onto.
const DARK_WIRE = "#8494aa";
// Where along a link, from its upper end, the bead and the FEC label sit: the
// two strips of the link gap the WORST LINK block leaves open.
const BEAD_AT = 0.16;
const LABEL_AT = 0.74;

function along(l: Segment, f: number): [number, number] {
  return [l.x1 + (l.x2 - l.x1) * f, l.y1 + (l.y2 - l.y1) * f];
}

// The queue bead: the engine's queue rule on this link's load, as a radius.
function QueueBead({
  id, link, pct, mult, at = BEAD_AT,
}: {
  id: string;
  link: Segment;
  pct: number;
  mult: number;
  at?: number;
}) {
  const [cx, cy] = along(link, at);
  return (
    <circle
      className="queue-bead" data-link={id} data-queue={mult}
      cx={cx} cy={cy} r={beadRadius(mult)}
      fill={pct === 0 ? "#2a3a52" : loadColor(pct)} stroke={PANEL} strokeWidth={0.18}
    >
      <title>{`${id}: ${pct.toFixed(0)} %, queue ×${mult.toFixed(2)}`}</title>
    </circle>
  );
}

// The gray link: an amber hatch whose density follows its frame loss, and the
// goodput factor its flows keep. Drawn where the link runs, whatever its load.
function GrayLink({
  id, link, health, drained, labelAt,
}: {
  id: string;
  link: Segment;
  health: NonNullable<SimState["linkHealth"]>;
  drained: boolean;
  // Centre of the label, in the clear margin beside the mesh; a leader runs
  // from it to the link.
  labelAt: [number, number];
}) {
  const spacing = hatchSpacing(health.frameLossRatio);
  const [ax, ay] = along(link, LABEL_AT);
  const [lx, ly] = labelAt;
  const text = `FEC · ${health.goodputFactor.toFixed(2)}`;
  const w = text.length * 0.86 + 1.2;
  const h = drained ? 4.1 : 2.3;
  return (
    <g className="gray-link" data-link={id} data-hatch-spacing={spacing ?? undefined}>
      <title>
        {`${id}: gray link, ${(100 * health.frameLossRatio).toPrecision(2)}% of frames lost, goodput factor ${health.goodputFactor.toFixed(2)}${drained ? ", drained" : ""}`}
      </title>
      {spacing !== null &&
        hatchMarks(link, spacing).map((m, i) => (
          <line
            key={i} className="gray-link-hatch"
            x1={m.x1} y1={m.y1} x2={m.x2} y2={m.y2}
            stroke={AMBER} strokeWidth={0.32} strokeLinecap="round"
          />
        ))}
      <line x1={lx} y1={ly} x2={ax} y2={ay} stroke={AMBER} strokeWidth={0.22} />
      <circle cx={ax} cy={ay} r={0.45} fill={AMBER} stroke={PANEL} strokeWidth={0.15} />
      <rect x={lx - w / 2} y={ly - 1.15} width={w} height={h} rx={0.5} fill={AMBER} stroke={PANEL} strokeWidth={0.2} />
      <text
        className="gray-link-label"
        x={lx} y={ly + 0.55} textAnchor="middle"
        fill={inkFor(AMBER)} fontSize={1.5} fontWeight={700} fontFamily="monospace"
      >
        {text}
      </text>
      {drained && (
        <text
          className="gray-link-drained"
          x={lx} y={ly + 2.35} textAnchor="middle"
          fill={inkFor(AMBER)} fontSize={1.5} fontWeight={700} fontFamily="monospace"
        >
          drained
        </text>
      )}
    </g>
  );
}

// TI-068: which leaves hold the job. One box a leaf, at the leaf's end of its
// uplinks: lit with the job's endpoint count, or empty.
function JobLeaves({ counts }: { counts: number[] }) {
  const slot = 84 / counts.length;
  const w = Math.min(slot - 0.7, 7);
  return (
    <g className="job-leaves" style={{ pointerEvents: "none" }}>
      {counts.map((n, i) => {
        const cx = MARGIN + 8 + (i + 0.5) * slot;
        const fill = n > 0 ? "#ffffff" : PANEL;
        return (
          <g key={i} className={n > 0 ? "job-leaf lit" : "job-leaf"} data-leaf={i} data-endpoints={n}>
            <title>{`leaf ${i}: ${n} of the job's endpoints`}</title>
            <rect
              x={cx - w / 2} y={MARGIN + 25.6} width={w} height={3.2} rx={0.5}
              fill={fill} stroke={n > 0 ? PANEL : "#8494aa"} strokeWidth={0.25}
            />
            <text
              x={cx} y={MARGIN + 27.9} textAnchor="middle"
              fill={inkFor(fill)} fontSize={1.8} fontWeight={700} fontFamily="monospace"
            >
              {n}
            </text>
          </g>
        );
      })}
    </g>
  );
}

// One tick per flow the hash put on the worst link, counted from its leaf
// end, beside a bracket that ends at the fair share.
function FlowTicks({ id, link, ecmp }: { id: string; link: Segment; ecmp: SimState["ecmp"] }) {
  const t = flowTicks(ecmp);
  if (!t || t.ticks === 0) return null;
  const dx = link.x1 - link.x2;
  const dy = link.y1 - link.y2;
  const len = Math.hypot(dx, dy);
  if (!(len > 0)) return null;
  const ux = dx / len, uy = dy / len;      // from the leaf end up the link
  const nx = uy, ny = -ux;                 // across it
  const START = 0.7, STEP = 0.46, REACH = 1.0, OFF = 1.5;
  const at = (d: number, o: number): [number, number] => [
    link.x2 + ux * d + nx * o, link.y2 + uy * d + ny * o,
  ];
  const end = START + Math.max(t.bracket - 0.5, 0.2) * STEP;
  const [b0x, b0y] = at(START - STEP / 2, OFF);
  const [b1x, b1y] = at(end, OFF);
  const [c0x, c0y] = at(START - STEP / 2, OFF - 0.45);
  const [c1x, c1y] = at(end, OFF - 0.45);
  const [mx, my] = at(START + (t.ticks * STEP) / 2, OFF + 1.9);
  return (
    <g className="flow-ticks" data-link={id} data-ticks={t.ticks} data-bracket={t.bracket.toFixed(2)} data-inside={t.inside}>
      <title>
        {`${id}: about ${t.flows} flows hashed here, fair share ${ecmp!.fairFlows.toFixed(0)}`}
      </title>
      {Array.from({ length: t.ticks }, (_, i) => {
        const [ax, ay] = at(START + i * STEP, -REACH);
        const [bx, by] = at(START + i * STEP, REACH);
        return (
          <line
            key={i} className="flow-tick" x1={ax} y1={ay} x2={bx} y2={by}
            stroke={i + 1 > t.bracket + 0.5 ? "#ffffff" : "#aebbcc"} strokeWidth={0.2}
          />
        );
      })}
      <polyline
        className="fair-bracket"
        points={`${c0x},${c0y} ${b0x},${b0y} ${b1x},${b1y} ${c1x},${c1y}`}
        fill="none" stroke="#7fbf5a" strokeWidth={0.25}
      />
      {t.more && (
        <text x={mx} y={my} textAnchor="middle" fill="#ffffff" fontSize={1.4} fontFamily="monospace">
          {t.more}
        </text>
      )}
    </g>
  );
}

export function FabricView({
  anatomy,
  state,
  selected,
  onSelect,
}: {
  anatomy: FabricMap;
  state: SimState | null;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
}) {
  // The keyboard and screen-reader structure of the map (twin-ui: a11y/).
  const a11yMap = useAccessibleMap({ name: anatomy.name, regions: anatomy.regions, selected, onSelect });
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: MapRegion) => r.x + MARGIN;
  const ry = (r: MapRegion) => r.y + MARGIN;
  // DCI-393: with a LAG each spine link is drawn as its wires, and the map
  // gains one legend row and one sentence in its accessible name.
  const lag = lagSummary(state?.ecmp);
  const lagNote = lagDescription(lag);

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={`0 0 ${W} ${H + 12.6 + (lag ? 2.6 : 0)}`}
      aria-label={lagNote ? `${anatomy.name} load map. ${lagNote}` : `${anatomy.name} load map`}
      onClick={() => onSelect?.(null)}
    >
      <rect
        x={0.5} y={0.5} width={W - 1} height={H - 1} rx={1.5}
        fill="#0d1420" stroke="#1f2935" strokeWidth={0.6}
      />
      {state && state.deliveredGbps > 0 && (
        <line
          className="flowline"
          x1={50} y1={H - 6} x2={50} y2={5}
          stroke="#7fbf5a"
          strokeWidth={0.9}
          opacity={0.8}
          style={{ animationDuration: `${Math.max(0.4, 5 / Math.max(state.deliveredGbps / 4000, 0.4))}s` }}
        />
      )}
      {state && Object.keys(state.linkLoad).length > 0 && (() => {
        // V4: the drawn topology. Fabric keys "l{i}-s{j}" run between
        // the leaf band (top edge y=22) and the spine band (bottom edge
        // y=10); campus keys "a{i}-u{j}" run access (y=25) → distribution
        // (y=21). Colors follow the load ramp; the worst link is thick
        // and dashed white; slack (dead) links hang gray.
        const entries = Object.entries(state.linkLoad);
        const fabric = entries[0][0].startsWith("l");
        const worst = Math.max(...entries.map(([, v]) => v));
        // The first link at the worst load carries the flow ticks.
        const worstKey = worst > 0 ? entries.find(([, v]) => v === worst)![0] : null;
        const queue = state.linkQueueMult ?? {};
        const health = state.linkHealth ?? null;
        const drained = state.drainAdvice?.drained ?? false;
        const M = 2.5;
        if (fabric) {
          const leaves = new Set(entries.map(([k]) => k.split("-")[0])).size;
          const spines = new Set(entries.map(([k]) => k.split("-")[1])).size;
          const leafX = (i: number) => M + 8 + ((i + 0.5) * 84) / leaves;
          const spineX = (j: number) => M + 20 + ((j + 0.5) * 60) / spines;
          const whole = (li: number, sj: number): Segment => (
            { x1: spineX(sj), y1: M + 10, x2: leafX(li), y2: M + 22 }
          );
          const litUp = state.ecmp?.litMembers ?? null;
          const litDown = state.ecmp?.downlinkLitMembers ?? null;
          const wiresOf = (li: number, sj: number) =>
            lag ? lagWires(whole(li, sj), lag.members, litUp?.[sj], litDown?.[sj]) : null;
          // Where a link's glyphs sit: on its first wire that carries flows.
          const carrier = (li: number, sj: number): Segment =>
            wiresOf(li, sj)?.find((w) => w.state !== "dark")?.seg ?? whole(li, sj);
          return (
            <g>
              {entries.map(([k, v]) => {
                const [li, sj] = k.split("-").map((t) => parseInt(t.slice(1)));
                const isWorst = v === worst && v > 0;
                const dead = v === 0;
                const wires = wiresOf(li, sj);
                const link = carrier(li, sj);
                return (
                  <g key={k}>
                    {wires ? (
                      <g
                        className="lag-wires" data-link={k} data-members={wires.length}
                        data-dark={dead ? 0 : wires.filter((w) => w.state === "dark").length}
                      >
                        {wires.map((w) => {
                          const dark = !dead && w.state === "dark";
                          const hot = isWorst && w.seg === link;
                          return (
                            <line
                              key={w.member}
                              className={dead ? "lag-wire dead" : `lag-wire ${w.state}`}
                              data-member={w.member}
                              x1={w.seg.x1} y1={w.seg.y1} x2={w.seg.x2} y2={w.seg.y2}
                              stroke={dead ? "#2a3a52" : dark ? DARK_WIRE : loadColor(v)}
                              strokeWidth={hot ? 1.0 : dark ? 0.2 : 0.32}
                              strokeDasharray={dark ? "0.5 0.7" : undefined}
                              opacity={dead ? 0.5 : dark ? 0.75 : 0.95}
                            >
                              <title>
                                {dead
                                  ? `${k} wire ${w.member}: 0%`
                                  : dark
                                    ? `${k} wire ${w.member}: no flow is ever hashed onto this wire`
                                    : `${k} wire ${w.member}: ${v.toFixed(0)}%${
                                        w.state === "one-way" ? (w.up ? ", flows going up only" : ", flows coming down only") : ""
                                      }`}
                              </title>
                            </line>
                          );
                        })}
                      </g>
                    ) : (
                      <line
                        x1={link.x1} y1={link.y1} x2={link.x2} y2={link.y2}
                        stroke={dead ? "#2a3a52" : loadColor(v)}
                        strokeWidth={isWorst ? 1.4 : 0.55}
                        opacity={dead ? 0.5 : 0.9}
                      >
                        <title>{`${k}: ${v.toFixed(0)}%`}</title>
                      </line>
                    )}
                    {isWorst && v > 90 && (
                      <line
                        x1={link.x1} y1={link.y1} x2={link.x2} y2={link.y2}
                        stroke="#ffffff" strokeWidth={0.4}
                        strokeDasharray="1.5 1.5"
                      />
                    )}
                    {k === worstKey && <FlowTicks id={k} link={link} ecmp={state.ecmp} />}
                  </g>
                );
              })}
              {[...entries].sort((a, b) => (queue[b[0]] ?? 1) - (queue[a[0]] ?? 1)).map(([k, v]) => {
                // Largest first, so a small bead is never under a large one.
                if (queue[k] === undefined) return null;
                const [li, sj] = k.split("-").map((t) => parseInt(t.slice(1)));
                return (
                  <QueueBead
                    key={k} id={k} pct={v} mult={queue[k]}
                    link={carrier(li, sj)}
                  />
                );
              })}
              {health && state.grayLink && state.linkLoad[state.grayLink] !== undefined && (() => {
                const [li, sj] = state.grayLink.split("-").map((t) => parseInt(t.slice(1)));
                return (
                  <GrayLink
                    id={state.grayLink} health={health} drained={drained}
                    labelAt={[M + 9, M + 11]}
                    link={{ x1: spineX(sj), y1: M + 10, x2: leafX(li), y2: M + 22 }}
                  />
                );
              })()}
            </g>
          );
        }
        const accesses = new Set(entries.map(([k]) => k.split("-")[0])).size;
        const accX = (i: number) => M + 8 + ((i + 0.5) * 84) / accesses;
        return (
          <g>
            {entries.map(([k, v]) => {
              const [ai, uj] = k.split("-").map((t) => parseInt(t.slice(1)));
              const dead = v === 0;
              // Upper end first: the distribution block.
              const link: Segment = {
                x1: M + 20 + 30 + (accX(ai) - M - 50) * 0.5, y1: M + 21,
                x2: accX(ai) + (uj === 0 ? -1.5 : 1.5), y2: M + 25,
              };
              return (
                <g key={k}>
                  <line
                    x1={link.x2} y1={link.y2} x2={link.x1} y2={link.y1}
                    stroke={dead ? "#2a3a52" : loadColor(v)}
                    strokeWidth={v === worst && v > 0 ? 1.2 : 0.55}
                    opacity={dead ? 0.5 : 0.9}
                  >
                    <title>{`${k}: ${v.toFixed(0)}%`}</title>
                  </line>
                  {queue[k] !== undefined && (
                    // Halfway down, where a pair's two wires have parted.
                    <QueueBead id={k} link={link} pct={v} mult={queue[k]} at={0.55} />
                  )}
                  {health && state.grayLink === k && (
                    <GrayLink id={k} link={link} health={health} drained={drained} labelAt={[M + 9, M + 23]} />
                  )}
                </g>
              );
            })}
          </g>
        );
      })()}
      {anatomy.regions.map((r) => {
        const load = state?.regionLoad[r.id] ?? 0;
        const isSel = r.id === selected;
        const over = load > 100;
        const fill = loadColor(load);
        const ink = inkFor(fill);
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.42, (r.w - 1.4) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.0 && hSize >= 0.95;
        return (
          <g
            key={r.id}
            {...a11yMap.region(r.id)}
            className="an-region"
            onClick={(e) => {
              e.stopPropagation();
              onSelect?.(isSel ? null : r.id);
            }}
          >
            <rect
              x={rx(r)} y={ry(r)} width={r.w} height={r.h} rx={0.8}
              fill={fill}
              stroke={isSel ? "var(--accent)" : over ? "#ffffff" : "#0d1420"}
              strokeWidth={isSel ? 0.6 : over ? 0.5 : 0.3}
              strokeDasharray={over ? "1.2 0.8" : undefined}
            />
            {showLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + (r.h < 6 ? r.h / 2 + hSize * 0.35 : 2.4)}
                textAnchor="middle"
                fill={ink}
                fontSize={Math.max(hSize, 0.95)}
                fontWeight={600}
                letterSpacing={0.1}
              >
                {over ? `${r.label} — SATURATED` : r.label}
              </text>
            )}
            {r.w >= 20 && r.h >= 7 && state && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h - 1.6}
                textAnchor="middle"
                fill={ink}
                fontSize={1.7}
                fontWeight={700}
              >
                {load.toFixed(0)}%
              </text>
            )}
          </g>
        );
      })}
      {state?.job && <JobLeaves counts={state.job.leafEndpoints} />}
      {state && (
        <g className="status-light" data-green={state.statusAllGreen}>
          <circle
            cx={MARGIN + 2.2} cy={MARGIN + 2.4} r={0.9}
            fill={state.statusAllGreen ? "#3fb950" : "#e5534b"} stroke={PANEL} strokeWidth={0.2}
          />
          <text x={MARGIN + 3.8} y={MARGIN + 2.95} fill="#c9d6e6" fontSize={1.5}>
            {state.statusAllGreen ? "status: all green" : "status: fault"}
          </text>
        </g>
      )}
      <g>
        {Array.from({ length: 30 }, (_, i) => (
          <rect
            key={i}
            x={MARGIN + i * 2}
            y={H + 1.2}
            width={2}
            height={2.2}
            fill={loadColor(((i + 0.5) / 30) * 100)}
          />
        ))}
        <text x={MARGIN} y={H + 6.6} fill="#8494aa" fontSize={1.7}>
          idle
        </text>
        <text x={MARGIN + 62} y={H + 6.6} fill="#8494aa" fontSize={1.7}>
          saturated
        </text>
        <text x={W - MARGIN} y={H + 6.6} textAnchor="end" fill="#8494aa" fontSize={1.7}>
          colored by load / fill · click a block
        </text>
        {state?.job && (
          <text className="job-legend" x={MARGIN} y={H + 12} fill="#8494aa" fontSize={1.7}>
            boxes on the leaf tier = the job's endpoints on each leaf
          </text>
        )}
        {state && Object.keys(state.linkQueueMult ?? {}).length > 0 && (
          <text className="glyph-legend" x={MARGIN} y={H + 9.6} fill="#8494aa" fontSize={1.7}>
            bead = queue delay from load · hatch = frame loss
            {state.ecmp ? " · ticks = flows on the worst link, bracket = fair share" : ""}
          </text>
        )}
        {lag && (
          <text className="lag-legend" x={MARGIN} y={H + 14.6} fill="#8494aa" fontSize={1.7}>
            {lag.dark > 0
              ? `thin lines = LAG wires · gray dashed = never chosen by the hash (${lag.dark} of ${lag.wires} a leaf)`
              : `thin lines = LAG wires · all ${lag.wires} a leaf carry flows`}
          </text>
        )}
      </g>
    </svg>
    </MapFrame>
  );
}
