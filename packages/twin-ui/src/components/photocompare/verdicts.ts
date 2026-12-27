// The photo comparison's verdicts, shared by the panel that loads them and the
// drawings that can colour themselves by them (IsoView). One store per page,
// like the isometric view's; whether to show them is kept across twins.
import { useSyncExternalStore } from "react";

export type Verdict =
  | "match"
  | "moved"
  | "wrong_size"
  | "wrong_count"
  | "not_visible"
  | "absent"
  | "not_physical";

export const VERDICT_LABEL: Record<Verdict, string> = {
  match: "Matches the photo",
  moved: "In a different place",
  wrong_size: "A different size",
  wrong_count: "A different number",
  absent: "Not in the photo",
  not_visible: "Hidden in this photo",
  not_physical: "Not a physical part",
};

/** Outline colours on the dark diagram ground (#0d1420); each clears 4.5:1. */
export const VERDICT_COLOUR: Record<Verdict, string> = {
  match: "#3fb950",
  moved: "#f0b429",
  wrong_size: "#f0b429",
  wrong_count: "#f0b429",
  absent: "#ff6b6b",
  not_visible: "#8b98a9",
  not_physical: "#8b98a9",
};

/** Verdicts that say nothing about the part, drawn faded. */
export const SILENT = new Set<Verdict>(["not_visible", "not_physical"]);

const KEY = "twin-photo-verdicts";

function readShow(): boolean {
  try {
    return window.localStorage.getItem(KEY) === "on";
  } catch {
    return false;
  }
}

interface State {
  verdicts: Record<string, Verdict> | null;
  show: boolean;
}

let current: State | null = null;
const listeners = new Set<() => void>();
const snapshot = (): State => (current ??= { verdicts: null, show: readShow() });
const subscribe = (fn: () => void) => {
  listeners.add(fn);
  return () => listeners.delete(fn);
};
function update(next: State) {
  current = next;
  listeners.forEach((fn) => fn());
}

/** The panel publishes the loaded report here (null when there is none). */
export function setPhotoVerdicts(verdicts: Record<string, Verdict> | null): void {
  const prev = snapshot().verdicts;
  if (JSON.stringify(prev) === JSON.stringify(verdicts)) return;
  update({ ...snapshot(), verdicts });
}

export function setShowPhotoVerdicts(show: boolean): void {
  try {
    window.localStorage.setItem(KEY, show ? "on" : "off");
  } catch {
    // Private mode: the choice lasts for this page only.
  }
  update({ ...snapshot(), show });
}

/** The verdicts on this page, and whether the reader wants them drawn. */
export function usePhotoVerdicts(): State & { setShow: (show: boolean) => void } {
  const state = useSyncExternalStore(subscribe, snapshot);
  return { ...state, setShow: setShowPhotoVerdicts };
}

/** For tests: forget everything. */
export function resetPhotoVerdicts(): void {
  current = null;
  listeners.forEach((fn) => fn());
}
