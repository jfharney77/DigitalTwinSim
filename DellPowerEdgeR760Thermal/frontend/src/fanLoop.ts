import type { FanController, ServerConfig } from "./types";

// Fan loop (DCI-098), the frontend's half. Pure: the default-stripping rule
// the backend's serializer also follows, the controller names, and the path
// a fan-speed series draws as. Every number drawn comes from POST
// /api/fanloop; nothing here recomputes the engine.

export const CONTROLLERS: FanController[] = ["integral", "pi", "pi-fixed"];

// A build whose three fan-loop settings are all at their defaults is sent
// without them, as the backend writes it, so a default request is the same
// bytes it was before the settings existed.
export function normalizeFanLoop(config: ServerConfig): ServerConfig {
  const mode = config.fanController ?? "integral";
  const sensor = config.sensorLagS ?? 0;
  const fan = config.fanLagS ?? 0;
  const { fanController: _c, sensorLagS: _s, fanLagS: _f, ...rest } = config;
  if (mode === "integral" && sensor === 0 && fan === 0) return rest;
  return { ...rest, fanController: mode, sensorLagS: sensor, fanLagS: fan };
}

export function controllerName(c: FanController, plain: boolean): string {
  switch (c) {
    case "integral":
      return plain ? "Default (adds the error every second)" : "Integral (default)";
    case "pi":
      return plain ? "PI, tuned to the plant" : "PI, gain scheduled";
    case "pi-fixed":
      return plain ? "PI, one fixed setting" : "PI, fixed gain";
  }
}

// SVG path for a series drawn into a w×h box, values between lo and hi
// mapped bottom to top. Points are one per tick.
export function sparkPath(series: number[], w: number, h: number, lo: number, hi: number): string {
  if (series.length === 0) return "";
  const span = hi - lo || 1;
  const dx = series.length > 1 ? w / (series.length - 1) : 0;
  return series
    .map((v, i) => {
      const y = h - ((Math.min(hi, Math.max(lo, v)) - lo) / span) * h;
      return `${i === 0 ? "M" : "L"}${(i * dx).toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");
}

// What the before/after note says while a run is still moving.
export function stillMovingText(c: FanController | undefined): string {
  return (c ?? "integral") === "integral"
    ? "The fans are still hunting for a minute or so after the event; let the run finish for the settled figure."
    : "The fans may still be settling after the event; let the run finish for the settled figure.";
}
