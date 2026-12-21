// What the map says about the USB-C cable's pairs at one step. Pure: the
// carry of each pair comes from the trace (backend/app/link.py decides it);
// this only turns it into the words and the count the drawing shows.

export type Carry = "dp" | "usb3" | "idle";

const PAIR_ID = /^pair-([1-4])$/;

// The carry of a region if it is one of the four fast pairs, else null.
export function carryOf(regionId: string, pairs: readonly Carry[] | undefined): Carry | null {
  const m = PAIR_ID.exec(regionId);
  if (!m || !pairs) return null;
  return pairs[Number(m[1]) - 1] ?? null;
}

export function carryWord(carry: Carry): string {
  if (carry === "dp") return "picture";
  if (carry === "usb3") return "USB 3";
  return "unused";
}

// The label drawn on a pair: its name and what it carries.
export function pairLabel(name: string, carry: Carry | null): string {
  return carry ? `${name}: ${carryWord(carry)}` : name;
}

// One sentence for a screen reader, e.g. "Of the four fast pairs, 2 carry
// picture and 2 carry USB 3."
export function pairsSentence(pairs: readonly Carry[] | undefined): string {
  if (!pairs || pairs.length === 0) return "";
  const dp = pairs.filter((p) => p === "dp").length;
  const usb = pairs.filter((p) => p === "usb3").length;
  if (dp === 0 && usb === 0) return "None of the USB-C cable's four fast pairs is in use.";
  const usbPart = usb === 0 ? "none carries USB 3" : `${usb} carry USB 3`;
  return `Of the USB-C cable's four fast pairs, ${dp} carry picture and ${usbPart}.`;
}
