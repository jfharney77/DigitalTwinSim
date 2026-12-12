import type { BuildRequest, Options } from "./types";

// #build=<v1>/<v2>/... opens the trace page on that build, the values in the
// order GET /api/options lists its fields. The use-case page writes it with
// the field names in the build object's own order, which is the same order.
export function buildHash(build: BuildRequest): string {
  return `build=${Object.values(build).map(encodeURIComponent).join("/")}`;
}

export function buildFromHash(options: Options | null): BuildRequest | null {
  const m = window.location.hash.match(/^#build=(.+)$/);
  if (!m || !options) return null;
  const values = m[1].split("/").map(decodeURIComponent);
  if (values.length !== options.fields.length) return null;
  const out: BuildRequest = {};
  options.fields.forEach((f, i) => (out[f.id] = values[i]));
  return out;
}

export function sameBuild(a: BuildRequest | null, b: BuildRequest | null): boolean {
  if (!a || !b) return false;
  const keys = new Set([...Object.keys(a), ...Object.keys(b)]);
  return [...keys].every((k) => a[k] === b[k]);
}
