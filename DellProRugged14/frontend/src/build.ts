// Which machine and which weather the shift page is showing. The default,
// a Rugged 14 with two packs on a mild day, is the plain /api/shift.

export interface Setup {
  model: "rb14250" | "ra13250" | "pr713260";
  secondBay: "pack" | "airbay";
  cold: boolean;
  spare: "pocket" | "vehicle20" | "vehicle90";
}

export const DEFAULT_SETUP: Setup = { model: "rb14250", secondBay: "pack", cold: false, spare: "pocket" };

export function isDefault(s: Setup): boolean {
  return !s.cold && s.model === "rb14250" && s.secondBay === "pack";
}

/** `#build=ra13250-airbay` and `#scenario=cold-shift-vehicle90`. */
export function setupFromHash(hash: string): Setup | null {
  const build = hash.match(/^#build=(rb14250|ra13250|pr713260)(-airbay)?$/);
  if (build) {
    return { ...DEFAULT_SETUP, model: build[1] as Setup["model"], secondBay: build[2] ? "airbay" : "pack" };
  }
  const cold = hash.match(/^#scenario=cold-shift(?:-(pocket|vehicle20|vehicle90))?$/);
  if (cold) return { ...DEFAULT_SETUP, cold: true, spare: (cold[1] as Setup["spare"]) ?? "pocket" };
  return null;
}

export function hashFor(s: Setup): string {
  if (s.cold) return `scenario=cold-shift-${s.spare}`;
  if (isDefault(s)) return "";
  return `build=${s.model}${s.secondBay === "airbay" ? "-airbay" : ""}`;
}
