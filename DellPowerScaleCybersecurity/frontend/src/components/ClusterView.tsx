import type { PlatformAnatomy, PlatformRegion, RegionKind } from "../types";

// Data-driven map renderer: draws whatever regions the backend sends, so a
// different estate is data (anatomy.py), not code. The links are derived from
// region kinds and from the access map the trace endpoint serves: one path
// per identity down to each share it reaches, shares down to the cluster,
// the cluster down to its snapshots and audit stream, the audit stream down
// to the detector, and the replication link across the air gap.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  user: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  share: { fill: "#1a2630", stroke: "#35566b", text: "#6aa5c4" },
  namespace: { fill: "#12233a", stroke: "#3d5a9e", text: "#4f7cff" },
  audit: { fill: "#161c2a", stroke: "#2b3950", text: "#7c8da6" },
  detector: { fill: "#1c1f3f", stroke: "#5a4fc9", text: "#8f7fff" },
  snapshot: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  siem: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  dr: { fill: "#1b1f27", stroke: "#3a4352", text: "#8793a6" },
  gap: { fill: "#0d1420", stroke: "#4a5a72", text: "#6b7c94" },
  vault: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  user: "#4a3d18",
  share: "#25435a",
  namespace: "#1d3a66",
  audit: "#1f2a40",
  detector: "#2e3370",
  snapshot: "#24452e",
  siem: "#3a3355",
  dr: "#2b3340",
  gap: "#2a2233",
  vault: "#1d4a45",
};

const DENIED = "#e0553d"; // the error colour: a cut path, a locked account

export function ClusterView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera,
  regionLook,
  access,
  denied,
  suspect,
}: {
  anatomy: PlatformAnatomy;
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
  // Which identity reaches which shares; without it no access paths are drawn.
  access?: Record<string, string[]>;
  // Identities currently locked out: drawn dashed in the error colour, with
  // their paths cut.
  denied?: Set<string>;
  // The identity the detector has an event open against (not yet denied).
  suspect?: string | null;
}) {
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: PlatformRegion) => r.x + MARGIN;
  const ry = (r: PlatformRegion) => r.y + MARGIN;
  const mid = (r: PlatformRegion) => rx(r) + r.w / 2;
  const cy = (r: PlatformRegion) => ry(r) + r.h / 2;

  const isOn = (r: PlatformRegion) => active?.has(r.id) ?? false;
  const of = (...kinds: RegionKind[]) =>
    anatomy.regions.filter((r) => kinds.includes(r.kind));
  const byId = new Map(anatomy.regions.map((r) => [r.id, r]));
  const users = of("user");
  const shares = of("share");
  const cluster = of("namespace")[0];
  const audit = of("audit")[0];
  const detector = of("detector")[0];
  const snapshots = of("snapshot")[0];
  const siem = of("siem")[0];
  const dr = of("dr")[0];
  const gap = of("gap")[0];
  const vault = of("vault")[0];

  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const renderRegion = (r: PlatformRegion) => {
    const style = KIND_STYLE[r.kind];
    const isSel = r.id === selected;
    const isActive = active?.has(r.id) ?? false;
    const isDenied = denied?.has(r.id) ?? false;
    const isGap = r.kind === "gap";
    const look = regionLook?.(r.id);
    const len = r.label.length || 1;
    const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
    const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
    const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
    const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.05;
    const fontSize = hSize;
    const stroke = isDenied
      ? DENIED
      : isSel || isActive
        ? "var(--accent)"
        : style.stroke;
    const textFill = isDenied
      ? DENIED
      : isSel || isActive
        ? "var(--accent)"
        : style.text;
    const cls = [
      "an-region",
      isActive ? "region-active" : "",
      isDenied ? "region-denied" : "",
    ]
      .filter(Boolean)
      .join(" ");
    return (
      <g
        key={r.id}
        className={cls}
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
                // A locked-out account stays readable in the tour even
                // though it is not one of the lit regions.
                opacity: isDenied ? Math.max(look.opacity, 0.9) : look.opacity,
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
          strokeWidth={isSel || isActive || isDenied ? 0.5 : 0.25}
          // The gap is a link that is usually closed; a locked account is
          // drawn dashed, distinct from an active one.
          strokeDasharray={isDenied || (isGap && !isActive) ? "1.2 0.9" : undefined}
        />
        {showVLabel && (
          <text
            x={rx(r) + r.w / 2}
            y={ry(r) + r.h / 2}
            textAnchor="middle"
            fill={textFill}
            fontSize={vSize}
            letterSpacing={0.2}
            transform={`rotate(-90 ${rx(r) + r.w / 2} ${ry(r) + r.h / 2})`}
          >
            {r.label}
          </text>
        )}
        {showLabel && (
          <text
            x={rx(r) + r.w / 2}
            y={ry(r) + (r.h < 8 ? r.h / 2 + fontSize * 0.35 : 2.6)}
            textAnchor="middle"
            fill={textFill}
            fontSize={fontSize}
            letterSpacing={0.12}
          >
            {r.label}
          </text>
        )}
        {isDenied && (
          <text
            x={rx(r) + r.w / 2}
            y={ry(r) + r.h - 0.9}
            textAnchor="middle"
            fill={DENIED}
            fontSize={1.0}
            letterSpacing={0.08}
          >
            LOCKED OUT
          </text>
        )}
      </g>
    );
  };

  const dim = "#2b3950";

  return (
    <svg
      viewBox={viewBox}
      aria-label={`${anatomy.name} map`}
      onClick={() => onSelect?.(null)}
    >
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

      {/* Access paths: each identity down to each share its groups reach.
          A denied identity's paths are cut short and drawn in the error
          colour; everyone else's are untouched. */}
      {access &&
        users.flatMap((u) =>
          (access[u.id] ?? []).map((sid) => {
            const s = byId.get(sid);
            if (!s) return null;
            const isDenied = denied?.has(u.id) ?? false;
            const isSuspect = suspect === u.id && !isDenied;
            const lit = isOn(u) && isOn(s);
            // Land each path on the share at a point under the identity, so
            // paths from different identities do not pile onto one line.
            const tx = Math.min(Math.max(mid(u), rx(s) + 1.5), rx(s) + s.w - 1.5);
            const y1 = ry(u) + u.h;
            const y2 = ry(s);
            if (isDenied) {
              // One short stub per denied identity, ending in a bar: the
              // path is cut at the share, whichever shares it led to.
              if (sid !== (access[u.id] ?? [])[0]) return null;
              const ym = y1 + (y2 - y1) * 0.5;
              return (
                <g key={`acc-${u.id}-cut`} stroke={DENIED} strokeWidth={0.45}>
                  <line x1={mid(u)} y1={y1} x2={mid(u)} y2={ym} strokeDasharray="0.8 0.6" />
                  <line x1={mid(u) - 1.4} y1={ym} x2={mid(u) + 1.4} y2={ym} />
                </g>
              );
            }
            return (
              <line
                key={`acc-${u.id}-${sid}`}
                x1={mid(u)}
                y1={y1}
                x2={tx}
                y2={y2}
                stroke={isSuspect ? DENIED : lit ? "#c9a94f" : dim}
                strokeWidth={lit || isSuspect ? 0.4 : 0.2}
              />
            );
          }),
        )}

      {/* Shares onto the one file system. */}
      {cluster &&
        shares.map((s) => {
          const lit = isOn(s) && isOn(cluster);
          return (
            <line
              key={`sh-${s.id}`}
              x1={mid(s)}
              y1={ry(s) + s.h}
              x2={mid(s)}
              y2={ry(cluster)}
              stroke={lit ? "#6aa5c4" : dim}
              strokeWidth={lit ? 0.45 : 0.2}
            />
          );
        })}

      {/* Off the data path: the cluster's snapshots and its audit stream,
          and the detector reading that stream. Dashed: nothing a file
          request travels along. */}
      {cluster &&
        [snapshots, audit].map(
          (r) =>
            r && (
              <line
                key={`off-${r.id}`}
                x1={mid(r)}
                y1={ry(cluster) + cluster.h}
                x2={mid(r)}
                y2={ry(r)}
                stroke={isOn(r) ? KIND_STYLE[r.kind].text : dim}
                strokeWidth={isOn(r) ? 0.45 : 0.2}
                strokeDasharray="1 0.8"
              />
            ),
        )}
      {audit && detector && (
        <line
          x1={mid(audit)}
          y1={ry(audit) + audit.h}
          x2={mid(audit)}
          y2={ry(detector)}
          stroke={isOn(audit) && isOn(detector) ? "#8f7fff" : dim}
          strokeWidth={isOn(audit) && isOn(detector) ? 0.45 : 0.2}
          strokeDasharray="1 0.8"
        />
      )}
      {detector && siem && (
        <line
          x1={rx(siem) + siem.w}
          y1={cy(siem)}
          x2={rx(detector)}
          y2={cy(detector)}
          stroke={isOn(siem) ? "#8a7ab5" : dim}
          strokeWidth={isOn(siem) ? 0.45 : 0.2}
          strokeDasharray="1 0.8"
        />
      )}
      {cluster && dr && (
        <polyline
          points={`${rx(cluster) - 1.2},${cy(cluster)} ${rx(cluster) - 1.2},${cy(dr)} ${rx(dr)},${cy(dr)}`}
          fill="none"
          stroke={isOn(dr) ? "#8793a6" : dim}
          strokeWidth={isOn(dr) ? 0.45 : 0.2}
          strokeDasharray="1 0.8"
        />
      )}
      {cluster && (
        <line
          x1={rx(cluster) - 1.2}
          y1={cy(cluster)}
          x2={rx(cluster)}
          y2={cy(cluster)}
          stroke={dr && isOn(dr) ? "#8793a6" : dim}
          strokeWidth={dr && isOn(dr) ? 0.45 : 0.2}
        />
      )}

      {/* The replication link: cluster to gap to vault. Solid only on the
          step where the gap is open. */}
      {cluster && gap && vault && (
        <g
          stroke={isOn(gap) && isOn(vault) ? "#4fa08a" : dim}
          strokeWidth={isOn(gap) && isOn(vault) ? 0.5 : 0.2}
          strokeDasharray={isOn(gap) ? undefined : "1 0.8"}
        >
          <line
            x1={rx(cluster) + cluster.w}
            y1={cy(cluster)}
            x2={rx(gap)}
            y2={cy(cluster)}
          />
          <line
            x1={rx(gap) + gap.w}
            y1={cy(cluster)}
            x2={rx(vault)}
            y2={cy(cluster)}
          />
        </g>
      )}

      {anatomy.regions.map(renderRegion)}

      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        DATA PATH ↓ identities, shares, cluster — the detector reads beside it
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        VAULT → behind the gap
      </text>
    </svg>
  );
}
