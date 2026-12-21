// Pure helpers for the row map and the ports card: where each cage and each
// endpoint square sits, how many racks a switch's 48 copper ports cover, and
// the words for it. No React, no DOM, so `npm test` (node --test) can run
// them.
import type { PortState, RackRow } from "./types.ts";

export const COPPER_PORTS = 48;
export const UPLINK_GBPS = 200;

export interface RackInput {
  servers: number;
  secondBmc: boolean;
  fabricSwitches: number;
  pdus: number;
  controllers: number;
}

// The same sum as backend/app/budget.py::endpoints.
export function endpointsPerRack(r: RackInput): number {
  return r.servers * (r.secondBmc ? 2 : 1) + r.fabricSwitches + r.pdus + r.controllers;
}

export interface RowPlan {
  perRack: number;
  racks: number;
  used: number;
  spare: number;
  // Gb/s the used copper ports could offer at the very most.
  copperGbps: number;
}

// Whole racks one switch covers, and what is left.
export function rowPlan(r: RackInput, ports = COPPER_PORTS): RowPlan {
  const perRack = endpointsPerRack(r);
  const racks = perRack > 0 ? Math.floor(ports / perRack) : 0;
  const used = racks * perRack;
  return {
    perRack,
    racks,
    used,
    spare: ports - used,
    copperGbps: used,
  };
}

// "39 of 48 ports in use · 9 free" and its variants.
export function portBadge(up: boolean, used: number, failed: number, free: number): string {
  if (!up) return "not powered";
  const failedText = failed > 0 ? ` · ${failed} failed` : "";
  return `${used} of ${COPPER_PORTS} ports in use${failedText} · ${free} free`;
}

export interface Cage {
  kind: "rj45" | "sfp" | "qsfp";
  index: number;
  x: number;
  y: number;
  w: number;
  h: number;
}

// The faceplate inside a switch block at (x, y, w, h): 48 RJ45 in two rows of
// 24 (odd ports on top, as on a real switch), 4 SFP+ in a 2 x 2 block, and
// the 2 QSFP28 at the right. The cages keep to the lower part of the block;
// the name and the badge sit above them.
export function faceplate(x: number, y: number, w: number, h: number): Cage[] {
  const top = y + h * 0.5;
  const rowH = h * 0.17;
  const gap = h * 0.05;
  const left = x + w * 0.03;
  const pitch = (w * 0.74) / 24;
  const cageW = pitch * 0.78;
  const out: Cage[] = [];
  for (let i = 0; i < 48; i += 1) {
    out.push({
      kind: "rj45",
      index: i,
      x: left + Math.floor(i / 2) * pitch,
      y: top + (i % 2) * (rowH + gap),
      w: cageW,
      h: rowH,
    });
  }
  const sfpLeft = left + 24 * pitch + w * 0.015;
  for (let i = 0; i < 4; i += 1) {
    out.push({
      kind: "sfp",
      index: i,
      x: sfpLeft + Math.floor(i / 2) * pitch * 1.15,
      y: top + (i % 2) * (rowH + gap),
      w: cageW * 1.15,
      h: rowH,
    });
  }
  const qLeft = sfpLeft + 2 * pitch * 1.15 + w * 0.015;
  const qW = (x + w * 0.97 - qLeft - w * 0.01) / 2;
  for (let i = 0; i < 2; i += 1) {
    out.push({
      kind: "qsfp",
      index: i,
      x: qLeft + i * (qW + w * 0.01),
      y: top,
      w: qW,
      h: 2 * rowH + gap,
    });
  }
  return out;
}

export interface EndpointSquare {
  // "rack-3:pdu:0": the id the trace uses for an endpoint without a link.
  id: string;
  row: number;
  x: number;
  y: number;
  size: number;
}

export interface RackLayout {
  labels: { text: string; x: number; y: number }[];
  squares: EndpointSquare[];
  fontSize: number;
}

// The endpoint squares inside a rack block: one row per kind of endpoint, a
// label at the left and one square per endpoint.
export function rackLayout(
  rackId: string,
  rows: readonly RackRow[],
  x: number,
  y: number,
  w: number,
  h: number,
): RackLayout {
  const top = y + 5.2;
  const rowH = Math.min(4.2, (h - 6.2) / Math.max(rows.length, 1));
  const size = Math.min(1.9, rowH * 0.6);
  const labelW = 10.5;
  const widest = Math.max(...rows.map((r) => r.count), 1);
  const pitch = Math.min(2.4, (w - labelW - 1.2) / widest);
  const labels: RackLayout["labels"] = [];
  const squares: EndpointSquare[] = [];
  rows.forEach((row, ri) => {
    const cy = top + ri * rowH;
    labels.push({ text: `${row.count} ${row.label}`, x: x + 1.2, y: cy + size * 0.8 });
    for (let i = 0; i < row.count; i += 1) {
      squares.push({
        id: `${rackId}:${row.id}:${i}`,
        row: ri,
        x: x + labelW + i * pitch,
        y: cy,
        size,
      });
    }
  });
  return { labels, squares, fontSize: 1.35 };
}

export type EndpointLook = "dark" | "linked" | "reachable" | "down" | "elsewhere";

// How one rack's endpoints are drawn at one step.
export function endpointLook(
  rackIndex: number,
  racksManaged: number,
  linkedInRack: number,
  reachable: boolean,
  isDown: boolean,
): EndpointLook {
  if (rackIndex >= racksManaged) return "elsewhere";
  if (isDown) return "down";
  if (linkedInRack === 0) return "dark";
  return reachable ? "reachable" : "linked";
}

// One sentence for a screen reader.
export function describeFaceplate(states: readonly PortState[]): string {
  const count = (s: PortState) => states.filter((x) => x === s).length;
  if (states.every((s) => s === "off")) return "The switch is not powered; all 48 copper ports are dark.";
  const failed = count("failed");
  return (
    `48 copper ports: ${count("linked")} linked, ${count("free")} free` +
    (failed > 0 ? `, ${failed} failed.` : ".")
  );
}

export function fmtPct(x: number): string {
  return `${x.toFixed(1)}%`;
}
