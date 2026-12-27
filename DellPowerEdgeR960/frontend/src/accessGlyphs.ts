// The arithmetic behind the traffic drawn on the R960 (DCI-216): the ring on
// each processor, the six socket-pair links and the bandwidth gauges. Every
// input is a field of the trace or of the served arithmetic; no number here
// is the twin's own. Pure and type-only, so `npm test` runs it under node.

/** The top of the gauge's bandwidth axis, GB/s. Drawing only. */
export const GAUGE_MAX = 300;

/** Which processors are lit, as socket numbers. */
export function onlineSockets(activeRegions: readonly string[]): number[] {
  return activeRegions
    .map((id) => /^cpu-(\d+)$/.exec(id))
    .filter((m): m is RegExpExecArray => m !== null)
    .map((m) => Number(m[1]))
    .sort((a, b) => a - b);
}

/** A socket's ring: the share of its accesses that stay and that leave. */
export function ringArcs(localPer10k: number) {
  const local = localPer10k / 10000;
  const percent = (x: number) => Math.round(x * 1000) / 10;
  return {
    local,
    remote: 1 - local,
    localPercent: percent(local),
    remotePercent: percent(1 - local),
  };
}

export interface PairLink {
  a: number;
  b: number;
  /** 0 to 1 of the path's capacity, each way. */
  fill: number;
  /** A link touching a socket that is offline carries nothing. */
  dark: boolean;
}

/** One link per pair of sockets, all carrying the same while both ends are up:
 * remote traffic is split evenly over the other sockets. */
export function pairLinks(
  online: readonly number[],
  linkUtilPermille: number,
  sockets = 4,
): PairLink[] {
  const links: PairLink[] = [];
  for (let a = 1; a <= sockets; a++) {
    for (let b = a + 1; b <= sockets; b++) {
      const dark = !online.includes(a) || !online.includes(b);
      links.push({ a, b, dark, fill: dark ? 0 : linkUtilPermille / 1000 });
    }
  }
  return links;
}

export interface GaugeTick {
  /** Position along the axis, 0 to 1; 1 when off the scale. */
  at: number;
  offScale: boolean;
  gbs: number;
}

/** A socket's bandwidth against both ceilings; the binding one is ringed and
 * the bar stops on it. */
export function gauge(
  bandwidthGbs: number,
  channelPeakGbs: number,
  linkCeilingGbs: number,
  limiter: "channels" | "interconnect" | "none",
) {
  const tick = (gbs: number): GaugeTick => ({
    at: Math.min(1, gbs / GAUGE_MAX),
    offScale: gbs > GAUGE_MAX,
    gbs,
  });
  return {
    bar: Math.min(1, bandwidthGbs / GAUGE_MAX),
    channelTick: tick(channelPeakGbs),
    linkTick: tick(linkCeilingGbs),
    ringed: limiter === "interconnect" ? ("links" as const) : ("channels" as const),
  };
}

/** The remote share at which the two ceilings meet: C (n - 1) / B. */
export function flipShare(
  channelPeakGbs: number,
  linkCapacityGbs: number,
  sockets: number,
): number {
  return Math.min(1, (linkCapacityGbs * (sockets - 1)) / channelPeakGbs);
}
