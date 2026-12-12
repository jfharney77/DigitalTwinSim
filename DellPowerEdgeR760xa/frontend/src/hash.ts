// The trace page's deep links: #step=N, #phase=<name>, #build=<id>, joined
// with "&".
export const DEFAULT_BUILD = "dw4";

export function hashParams(): URLSearchParams {
  return new URLSearchParams(window.location.hash.replace(/^#/, ""));
}

export function buildFromHash(): string {
  return hashParams().get("build") ?? DEFAULT_BUILD;
}
