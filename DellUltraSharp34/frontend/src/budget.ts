// Pure helpers for the marks DCI-237 draws on the map: the bar under it that
// shows how the one cable is shared, and the line of text on each panel.
// No React, no DOM; unit-tested in test/budget.test.ts.

export interface BudgetInput {
  host: string;
  linkGbps: number;
  reservedAGbps: number;
  reservedBGbps: number;
  leftForDataGbps: number;
  hubAskedGbps: number;
  hubDeliveredGbps: number;
  ethernetGbps: number;
  usbCopyGbps: number;
  secondarySupported: string;
}

export type SegmentId = "a" | "b" | "ethernet" | "usb" | "free";

export interface Segment {
  id: SegmentId;
  label: string;
  gbps: number;
  /** Start and end along the bar, 0..1 of the bar's full scale. */
  from: number;
  to: number;
  /** The legend entry under the bar. */
  text: string;
}

export interface Budget {
  /** How much of the bar's scale the cable itself spans (1 for 40 Gb/s). */
  linkFraction: number;
  title: string;
  segments: Segment[];
  /** What the hub asked for and did not get, Gb/s. */
  shortGbps: number;
  verdict: string;
  /** True when the hub got less than it asked for. */
  squeezed: boolean;
  spoken: string;
}

/** The bar is drawn against a Thunderbolt cable's 40 Gb/s whatever the host. */
export const SCALE_GBPS = 40;

const fmt = (n: number) => n.toFixed(2);

export const SEGMENT_LABEL: Record<SegmentId, string> = {
  a: "first picture",
  b: "second picture",
  ethernet: "network",
  usb: "USB copy",
  free: "unused",
};

/** The cable's share-out for a trace state. */
export function budget(s: BudgetInput): Budget {
  const usbAsked = Math.max(0, s.hubAskedGbps - s.ethernetGbps);
  const free = Math.max(0, s.leftForDataGbps - s.hubDeliveredGbps);
  const parts: [SegmentId, number][] = [
    ["a", s.reservedAGbps],
    ["b", s.reservedBGbps],
    ["ethernet", s.ethernetGbps],
    ["usb", s.usbCopyGbps],
    ["free", free],
  ];
  let at = 0;
  const segments = parts.map(([id, gbps]) => {
    const from = at / SCALE_GBPS;
    at += gbps;
    const squeezedUsb = id === "usb" && usbAsked > gbps + 1e-9;
    return {
      id,
      label: SEGMENT_LABEL[id],
      gbps,
      from,
      to: Math.min(1, at / SCALE_GBPS),
      text: squeezedUsb
        ? `${SEGMENT_LABEL[id]} ${fmt(gbps)} of ${fmt(usbAsked)} asked`
        : `${SEGMENT_LABEL[id]} ${fmt(gbps)}`,
    };
  });
  const shortGbps = Math.max(0, Math.round((s.hubAskedGbps - s.hubDeliveredGbps) * 100) / 100);
  const squeezed = shortGbps > 0;
  const thunderbolt = s.host === "thunderbolt";
  const title = thunderbolt
    ? `THE ONE CABLE: ${fmt(s.linkGbps)} Gb/s, Thunderbolt`
    : `THE ONE CABLE: ONE DISPLAYPORT LINK, ${fmt(s.linkGbps)} Gb/s`;
  let verdict: string;
  if (!thunderbolt) {
    verdict =
      s.secondarySupported === "no"
        ? "A USB-C port without Thunderbolt sends one DisplayPort link. It ends at the first monitor."
        : "A USB-C port without Thunderbolt sends one DisplayPort link.";
  } else if (squeezed) {
    verdict = `The hub asks for ${fmt(s.hubAskedGbps)} Gb/s and gets ${fmt(s.hubDeliveredGbps)}. The pictures keep theirs.`;
  } else if (s.hubAskedGbps > 0) {
    verdict = `The hub asks for ${fmt(s.hubAskedGbps)} Gb/s and gets all of it.`;
  } else if (s.reservedAGbps + s.reservedBGbps > 0) {
    verdict = `${fmt(s.leftForDataGbps)} Gb/s at most is left for the hub.`;
  } else {
    verdict = "Nothing is using the cable yet.";
  }
  const said = segments
    .filter((x) => x.gbps > 0)
    .map((x) => `${x.label} ${fmt(x.gbps)}`)
    .join(", ");
  return {
    linkFraction: Math.min(1, s.linkGbps / SCALE_GBPS),
    title,
    segments,
    shortGbps,
    verdict,
    squeezed,
    spoken: `The cable carries ${fmt(s.linkGbps)} gigabits a second. ${said ? `In use: ${said}. ` : ""}${verdict}`,
  };
}

/** What is written on a panel: its refresh rate, or why it is dark. */
export function panelText(hz: number, which: "a" | "b", secondarySupported: string): string {
  if (hz > 0) return `${hz} Hz`;
  if (which === "b" && secondarySupported === "no") return "not supported";
  if (which === "b") return "not connected";
  return "standby";
}
