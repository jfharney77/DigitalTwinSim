import type {
  GpuSlot,
  JobState,
  PoolAnatomy,
  PoolRegion,
  ProjectId,
  ProjectState,
  RegionKind,
} from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven map renderer: draws whatever regions the backend sends, so a
// different pool is data (anatomy.py), not code. What is derived here, from
// region kinds and positions:
//   - the control plane down to the department it declares;
//   - each project down to its queue, and each queue down to the one pool
//     band. There is no per-project line below the pool;
//   - the scheduler's own line to the pool: it alone binds a GPU;
//   - the pool to each node, and each node to the checkpoint storage.
// With a trace step (gpus / projects / jobs) it also draws the GPUs inside
// the nodes, coloured by project, the quota read-out in each project, and
// the pending workloads in each queue.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["controlplane", "scheduler", "department", "project", "queue", "pool", "node", "storage"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// One colour per project, used for its GPUs and its queue chips. Shape and
// label carry the same information: a borrowed GPU has a dashed outline and
// every GPU has a title.
export const PROJECT_COLOUR: Record<ProjectId, string> = {
  vision: "#4f7cff",
  nlp: "#c48ac4",
  robotics: "#4fa08a",
};
// The same hues lifted for text on a project's block: the GPU colours are
// for fills and fall to 3.3:1 as text there (DCI-035).
const PROJECT_TEXT: Record<ProjectId, string> = {
  vision: "#9db8ff",
  nlp: "#dcb0dc",
  robotics: "#7fcbb6",
};
const TERMINATING = "#d9a441"; // a workload that has been told to stop

export function PoolView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  gpus,
  projects,
  jobs,
  stranded = false,
  clocks,
}: {
  anatomy: PoolAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel. Without them the
  // map draws exactly as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // Trace mode: the pool's tables at the current step.
  gpus?: GpuSlot[];
  projects?: ProjectState[];
  jobs?: JobState[];
  // DCI-103: idle GPUs are hatched while a whole-server gang waits for a
  // placement that does not exist (gpusStrandedForGangs > 0).
  stranded?: boolean;
  // DCI-128: each workload's clock under a power cap; a bar along the
  // bottom of each of its GPUs, as long as the clock is a share of full.
  clocks?: Record<string, number>;
}) {
  // The reader's camera (pan, zoom) until a tour brings its own; then the
  // keyboard and screen-reader structure of the map (twin-ui: a11y/, panzoom/).
  const panZoom = usePanZoom({
    id: anatomy.name,
    width: anatomy.width,
    height: anatomy.height,
    tourCamera,
  });
  const camera = tourCamera ?? panZoom.camera;
  const a11yMap = useAccessibleMap({
    name: anatomy.name,
    regions: anatomy.regions,
    active,
    selected,
    onSelect,
    panZoom,
  });
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: PoolRegion) => r.x + MARGIN;
  const ry = (r: PoolRegion) => r.y + MARGIN;
  const mid = (r: PoolRegion) => rx(r) + r.w / 2;

  const isOn = (r: PoolRegion) => active?.has(r.id) ?? false;
  const of = (...kinds: RegionKind[]) =>
    anatomy.regions.filter((r) => kinds.includes(r.kind));
  const control = of("controlplane")[0];
  const scheduler = of("scheduler")[0];
  const department = of("department")[0];
  const pool = of("pool")[0];
  const storage = of("storage")[0];
  const projectRegions = of("project");
  const queues = of("queue");
  const nodes = of("node");

  const under = (r: PoolRegion, set: PoolRegion[]) =>
    set.find((p) => p.x <= r.x + r.w / 2 && r.x + r.w / 2 <= p.x + p.w);

  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const projectOf = (r: PoolRegion) => projects?.find((p) => p.region === r.id);
  const queueOf = (r: PoolRegion) => projects?.find((p) => p.queueRegion === r.id);
  const jobName = (id: string | null) => jobs?.find((j) => j.id === id)?.name ?? id ?? "";

  // The GPUs inside a node: two rows of four, from the trace's GPU table.
  const renderGpus = (node: PoolRegion) => {
    const mine = (gpus ?? []).filter((g) => g.nodeRegion === node.id);
    if (mine.length === 0) return null;
    const cols = Math.ceil(mine.length / 2);
    const padX = 1.4;
    const top = ry(node) + 4.2;
    const cellW = (node.w - 2 * padX) / cols;
    const cellH = (node.h - 5.4) / 2;
    const box = (i: number) => ({
      x: rx(node) + padX + (i % cols) * cellW,
      y: top + Math.floor(i / cols) * cellH,
    });
    // DCI-103: each multi-GPU workload's cells in this server are outlined
    // as one shape. A workload whose GPUs are also in another server gets a
    // broken outline: its gradient exchange crosses the network.
    const owners = [...new Set(mine.filter((g) => g.jobId).map((g) => g.jobId as string))];
    const gangs = owners.flatMap((id) => {
      const idx = mine.map((g, i) => (g.jobId === id ? i : -1)).filter((i) => i >= 0);
      const all = (gpus ?? []).filter((g) => g.jobId === id);
      if (all.length < 2) return [];
      const servers = new Set(all.map((g) => g.nodeRegion)).size;
      const xs = idx.map((i) => box(i).x);
      const ys = idx.map((i) => box(i).y);
      const job = jobs?.find((j) => j.id === id) as (JobState & { stepSlowdown?: number | null }) | undefined;
      const sigma = job?.stepSlowdown;
      const x0 = Math.min(...xs) + 0.12;
      const y0 = Math.min(...ys) + 0.12;
      return [
        <rect
          key={`gang-${id}`}
          className={servers > 1 ? "gang-outline gang-split" : "gang-outline"}
          x={x0}
          y={y0}
          width={Math.max(...xs) + cellW - 0.12 - x0}
          height={Math.max(...ys) + cellH - 0.12 - y0}
          rx={0.6}
          fill="none"
          stroke={servers > 1 ? "#e8eef7" : "#8494aa"}
          strokeWidth={servers > 1 ? 0.3 : 0.18}
          strokeDasharray={servers > 1 ? "0.9 0.7" : undefined}
          pointerEvents="none"
        >
          <title>
            {servers > 1
              ? `${jobName(id)}: split across ${servers} servers${
                  sigma ? `, each step about x${sigma.toFixed(2)} (estimate)` : ""
                }`
              : `${jobName(id)}: on one server`}
          </title>
        </rect>,
      ];
    });
    const anySplit = owners.some(
      (id) => new Set((gpus ?? []).filter((g) => g.jobId === id).map((g) => g.nodeRegion)).size > 1,
    );
    const cells = mine.map((g, i) => {
      const { x: cx, y: cy } = box(i);
      const colour = g.project ? PROJECT_COLOUR[g.project] : "#3a4352";
      const stopping = g.status === "terminating";
      return (
        <rect
          key={g.index}
          className="gpu-cell"
          data-status={g.status}
          data-over={g.overQuota ? "true" : undefined}
          x={cx + 0.35}
          y={cy + 0.35}
          width={cellW - 0.7}
          height={cellH - 0.7}
          rx={0.4}
          fill={g.project ? colour : "#11161f"}
          fillOpacity={g.project ? (g.overQuota ? 0.35 : 0.8) : 1}
          stroke={stopping ? TERMINATING : colour}
          strokeWidth={g.overQuota || stopping ? 0.35 : 0.2}
          strokeDasharray={g.overQuota ? "0.8 0.5" : undefined}
        >
          <title>
            {g.status === "idle"
              ? `GPU ${g.index + 1}: idle`
              : `GPU ${g.index + 1}: ${jobName(g.jobId)} (${g.project})${
                  g.overQuota ? ", over quota (borrowed)" : ", within quota"
                }${stopping ? ", told to stop" : ""}`}
          </title>
        </rect>
      );
    });
    const hatch = stranded
      ? mine.map((g, i) =>
          g.status === "idle" ? (
            <rect
              key={`hatch-${g.index}`}
              className="gpu-stranded"
              x={box(i).x + 0.35}
              y={box(i).y + 0.35}
              width={cellW - 0.7}
              height={cellH - 0.7}
              fill="url(#stranded-hatch)"
              pointerEvents="none"
            />
          ) : null,
        )
      : [];
    const bars = clocks
      ? mine.map((g, i) =>
          g.jobId && clocks[g.jobId] !== undefined ? (
            <rect
              key={`clock-${g.index}`}
              className="gpu-clock"
              x={box(i).x + 0.6}
              y={box(i).y + cellH - 1.0}
              width={(cellW - 1.2) * clocks[g.jobId]}
              height={0.35}
              fill="#e8eef7"
              pointerEvents="none"
            />
          ) : null,
        )
      : [];
    return (
      <>
        {cells}
        {hatch}
        {bars}
        {gangs}
        {anySplit && (
          <text
            className="gang-split-label"
            x={rx(node) + node.w / 2}
            y={ry(node) + node.h - 0.4}
            textAnchor="middle"
            fill="#e8eef7"
            fontSize={1.05}
          >
            a gang here spans servers
          </text>
        )}
      </>
    );
  };

  const renderRegion = (r: PoolRegion) => {
    const style = KIND_STYLE[r.kind];
    const isSel = r.id === selected;
    const isActive = isOn(r);
    const look = regionLook?.(r.id);
    const len = r.label.length || 1;
    const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
    const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.0;
    const stroke = isSel || isActive ? "var(--accent)" : style.stroke;
    const textFill = isSel || isActive ? "var(--accent)" : style.text;
    const p = r.kind === "project" ? projectOf(r) : undefined;
    const q = r.kind === "queue" ? queueOf(r) : undefined;
    const waiting = q ? (jobs ?? []).filter((j) => j.project === q.id && j.status === "pending") : [];
    const tall = r.kind === "project" || r.kind === "node";
    return (
      <g
        key={r.id}
        {...a11yMap.region(r.id)}
        className={isActive ? "an-region region-active" : "an-region"}
        data-kind={r.kind}
        onClick={(e) => {
          e.stopPropagation();
          onSelect?.(isSel ? null : r.id);
        }}
        onMouseMove={(e) => onHover?.(r.id, e.clientX, e.clientY)}
        onMouseLeave={() => onHover?.(null, 0, 0)}
        style={
          look
            ? {
                opacity: look.opacity,
                transform: `translate(${look.dx}px, ${look.dy}px)`,
              }
            : undefined
        }
      >
        <rect
          x={rx(r)}
          y={ry(r)}
          width={r.w}
          height={r.h}
          rx={0.8}
          fill={isActive ? KIND_ACTIVE_FILL[r.kind] : style.fill}
          stroke={stroke}
          strokeWidth={isSel || isActive ? 0.5 : 0.25}
          // A queue is a waiting line, not a container of GPUs.
          strokeDasharray={r.kind === "queue" ? "0.6 0.6" : undefined}
        />
        {showLabel && (
          <text
            x={rx(r) + r.w / 2}
            y={ry(r) + (tall ? 2.8 : r.h / 2 + hSize * 0.35)}
            textAnchor="middle"
            fill={textFill}
            fontSize={hSize}
            letterSpacing={0.12}
          >
            {q && waiting.length > 0 ? "" : r.label}
          </text>
        )}
        {p && (
          <>
            <text
              x={rx(r) + r.w / 2}
              y={ry(r) + 5.4}
              textAnchor="middle"
              fill={PROJECT_TEXT[p.id]}
              fontSize={1.7}
              letterSpacing={0.1}
            >
              {p.allocated} running · quota {p.quota}
            </text>
            <text
              x={rx(r) + r.w / 2}
              y={ry(r) + 7.6}
              textAnchor="middle"
              fill={p.overQuota > 0 ? "#e0c070" : "#a3afc0"}
              fontSize={1.4}
              letterSpacing={0.1}
            >
              {p.overQuota > 0
                ? `${p.overQuota} over quota (borrowed)`
                : p.unusedQuota > 0
                  ? `${p.unusedQuota} of its quota unused`
                  : "at quota"}
            </text>
          </>
        )}
        {q &&
          waiting.map((j, i) => (
            <g key={j.id}>
              <rect
                x={rx(r) + 1 + i * 16}
                y={ry(r) + 1}
                width={15}
                height={r.h - 2}
                rx={0.5}
                fill={PROJECT_COLOUR[j.project]}
                fillOpacity={0.25}
                stroke={PROJECT_COLOUR[j.project]}
                strokeWidth={0.25}
              />
              <text
                x={rx(r) + 8.5 + i * 16}
                y={ry(r) + r.h / 2 + 0.5}
                textAnchor="middle"
                fill="#d5dbe6"
                fontSize={1.3}
              >
                waiting: {j.gpus} GPUs
              </text>
              <title>
                {j.name}: pending, {j.gpus} GPUs
                {j.entitled ? ", inside its project's quota" : ", over quota"}
              </title>
            </g>
          ))}
        {r.kind === "node" && renderGpus(r)}
      </g>
    );
  };

  const wire = (lit: boolean, colour: string) => ({
    stroke: lit ? colour : "#2b3950",
    strokeWidth: lit ? 0.45 : 0.2,
  });

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name}: three project queues over one pool of four GPU nodes`}
      onClick={() => onSelect?.(null)}
    >
      <defs>
        <pattern id="stranded-hatch" width={0.9} height={0.9} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <line x1={0} y1={0} x2={0} y2={0.9} stroke="#d9a441" strokeWidth={0.3} />
        </pattern>
      </defs>
      <rect
        x={0.5}
        y={0.5}
        width={W - 1}
        height={H - 1}
        rx={1.5}
        fill="#0d1420"
        stroke="#1f2935"
        strokeWidth={0.6}
      />

      {/* The control plane declares the department and its projects. */}
      {control && department && (
        <line
          x1={mid(control)}
          y1={ry(control) + control.h}
          x2={mid(control)}
          y2={ry(department)}
          {...wire(isOn(control) && isOn(department), "#8f7fff")}
        />
      )}
      {department &&
        projectRegions.map((p) => (
          <line
            key={`dept-${p.id}`}
            x1={mid(p)}
            y1={ry(department) + department.h}
            x2={mid(p)}
            y2={ry(p)}
            {...wire(isOn(department) && isOn(p), "#7c8da6")}
          />
        ))}
      {/* Project to its queue, and every queue down to the one pool. */}
      {projectRegions.map((p) => {
        const q = under(p, queues);
        if (!q || !pool) return null;
        const lit = isOn(p) && isOn(pool);
        return (
          <g key={`q-${p.id}`}>
            <line x1={mid(p)} y1={ry(p) + p.h} x2={mid(p)} y2={ry(q)} {...wire(lit, "#8fa8e0")} />
            <line x1={mid(q)} y1={ry(q) + q.h} x2={mid(q)} y2={ry(pool)} {...wire(lit, "#8fa8e0")} />
          </g>
        );
      })}
      {/* The scheduler's own line: it alone binds a workload to a GPU. It
          runs down the gap between two projects to the pool. */}
      {scheduler && pool && department && (
        <polyline
          fill="none"
          points={(() => {
            const gaps = projectRegions
              .map((p) => rx(p) + p.w + 1)
              .filter((x) => x < rx(pool) + pool.w - 2);
            const gx = gaps.length ? gaps[gaps.length - 1] : mid(scheduler);
            const y1 = ry(scheduler) + scheduler.h;
            const yBend = ry(department) + department.h + 1;
            return `${mid(scheduler)},${y1} ${mid(scheduler)},${ry(department)} ` +
              `${gx},${yBend} ${gx},${ry(pool)}`;
          })()}
          strokeDasharray="1 0.8"
          {...wire(isOn(scheduler) && isOn(pool), "#6ab585")}
        />
      )}
      {/* The pool to each node, and each node to shared storage. */}
      {pool &&
        nodes.map((n) => (
          <line
            key={`pool-${n.id}`}
            x1={mid(n)}
            y1={ry(pool) + pool.h}
            x2={mid(n)}
            y2={ry(n)}
            {...wire(isOn(pool) && isOn(n), "#4fa08a")}
          />
        ))}
      {storage &&
        nodes.map((n) => (
          <line
            key={`store-${n.id}`}
            x1={mid(n)}
            y1={ry(n) + n.h}
            x2={mid(n)}
            y2={ry(storage)}
            {...wire(isOn(storage) && isOn(n), "#c9a94f")}
          />
        ))}

      {anatomy.regions.map(renderRegion)}

      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        DECLARED ↑ — projects and quotas
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        SHARED ↓ — one pool, no per-project GPUs
      </text>
    </svg>
    </MapFrame>
  );
}
