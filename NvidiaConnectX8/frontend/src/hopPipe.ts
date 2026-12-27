// The path as a pipe (DCI-359): each hop is a length of pipe as thick as its
// ceiling, and what gets through end to end is as thick as the thinnest one.
// Pure layout, so it can be tested without a browser. Every rate comes from
// the backend's plan (app/pcie.py); nothing is computed here but geometry.

export interface PipeHop {
  id: string;
  label: string;
  gbps: number;
  limiting: boolean;
  role: string;
  link: string;
}

export interface PipeSegment {
  id: string;
  x: number;
  w: number;
  // Thickness of the hop's own ceiling and of the flow through it.
  thickness: number;
  flow: number;
  limiting: boolean;
  role: string;
  link: string;
  gbps: number;
}

export interface Pipe {
  segments: PipeSegment[];
  pathGbps: number;
  // What the thickest drawn hop stands for, Gb/s.
  fullGbps: number;
}

// The port spans the cable between the two servers, so it is drawn twice as
// long as a PCIe hop. Lengths are not to scale; only thickness means anything.
const SPAN: Record<string, number> = { port: 2 };

/** Lay the hops out left to right across `width`, at most `maxThickness`
 * thick. Thickness is proportional to Gb/s, with a floor so that a slow hop
 * is still a visible line. */
export function pipe(
  hops: PipeHop[],
  width: number,
  maxThickness: number,
  minThickness = 0.5,
): Pipe {
  if (hops.length === 0) return { segments: [], pathGbps: 0, fullGbps: 0 };
  const fullGbps = Math.max(...hops.map((h) => h.gbps));
  const pathGbps = Math.min(...hops.map((h) => h.gbps));
  const units = hops.reduce((a, h) => a + (SPAN[h.id] ?? 1), 0);
  const thick = (gbps: number) =>
    Math.max(minThickness, (gbps / fullGbps) * maxThickness);
  let x = 0;
  const segments = hops.map((h) => {
    const w = (width * (SPAN[h.id] ?? 1)) / units;
    const seg: PipeSegment = {
      id: h.id,
      x,
      w,
      thickness: thick(h.gbps),
      flow: thick(pathGbps),
      limiting: h.limiting,
      role: h.role,
      link: h.link,
      gbps: h.gbps,
    };
    x += w;
    return seg;
  });
  return { segments, pathGbps, fullGbps };
}

/** One sentence for a screen reader: every hop, then the result. */
export function describe(hops: PipeHop[], lineRateUsedPercent: number): string {
  if (hops.length === 0) return "";
  const parts = hops.map(
    (h) => `${h.label}, ${h.gbps} Gb/s${h.limiting ? ", the slowest" : ""}`,
  );
  const path = Math.min(...hops.map((h) => h.gbps));
  return (
    `The path as a pipe, each hop as thick as its ceiling. ${parts.join("; ")}. ` +
    `${path} Gb/s gets through, ${lineRateUsedPercent}% of the port's rate.`
  );
}
