// DCI-304: the "returns as" switch. Pure, with no React and no DOM, so
// `npm test` runs it under Node against the backend's own answer.
import type { RewriteCost } from "./types";

export type ReturnsMode = "csv" | "iceberg";

export const ICEBERG_HASH = "#returns=iceberg";

// #returns=iceberg opens the rewritten trace; every other hash is the default.
export function modeFromHash(hash: string): ReturnsMode {
  return hash === ICEBERG_HASH ? "iceberg" : "csv";
}

// Which of the two answers the page shows. The rewritten one is used only once
// it has arrived, so the default trace stays on screen while it loads.
export function pickView<Base, Other>(mode: ReturnsMode, base: Base, other: Other | null): Base | Other {
  return mode === "iceberg" && other !== null ? other : base;
}

const num = (x: number, digits = 2) => x.toLocaleString("en-US", { maximumFractionDigits: digits });
const ORDINAL = ["", "first", "second", "third", "fourth", "fifth"];
export const ordinal = (n: number) => ORDINAL[n] ?? `${n}th`;

// The one-time job, in words.
export function rewriteLine(c: RewriteCost): string {
  return `reads ${num(c.readGb)} GB, writes ${num(c.writeGb)} GB, ${num(c.seconds, 1)} s`;
}

// What each later query gets back.
export function savingLine(c: RewriteCost): string {
  return `${num(c.savedGbPerQuery)} GB and ${num(c.savedSPerQuery, 1)} s`;
}

export function paybackLine(c: RewriteCost): string {
  return `${num(c.paybackQueries)} queries: during the ${ordinal(c.paysBackOnRun)} run`;
}

// Seconds of work saved, net of the rewrite, after `runs` queries. Negative
// until the rewrite has paid for itself.
export function netSavedS(c: RewriteCost, runs: number): number {
  return Math.round((runs * c.savedSPerQuery - c.seconds) * 1000) / 1000;
}
