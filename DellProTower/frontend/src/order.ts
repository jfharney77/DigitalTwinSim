// The order the page is showing, and its place in the URL hash. Pure: no
// DOM, no fetch. The ids are backend/app/budget.py's.
import type { CardId, CpuId, Order, SupplyId } from "./types";

export const CPUS: readonly CpuId[] = ["i3-14100", "i5-14500", "i7-14700", "ultra5-235", "ultra7-265"];
export const CARDS: readonly CardId[] = ["integrated", "rx-6300", "rtx-a400", "rx-7400", "rtx-5060"];
export const SUPPLIES: readonly SupplyId[] = ["180", "360"];

export const DEFAULT_ORDER: Order = { cpu: "i5-14500", card: "rx-7400", supply: "180" };

// "#card=rtx-5060&supply=360" -> an order; parts the hash does not name, or
// names wrongly, keep their default. Any other hash is the default order.
export function orderFromHash(hash: string): Order {
  const order = { ...DEFAULT_ORDER };
  const body = hash.replace(/^#/, "");
  if (!/^(cpu|card|supply)=/.test(body)) return order;
  for (const pair of body.split("&")) {
    const [key, value] = pair.split("=");
    if (key === "cpu" && (CPUS as readonly string[]).includes(value)) order.cpu = value as CpuId;
    if (key === "card" && (CARDS as readonly string[]).includes(value)) order.card = value as CardId;
    if (key === "supply" && (SUPPLIES as readonly string[]).includes(value)) order.supply = value as SupplyId;
  }
  return order;
}

// The inverse: only the parts that differ from the default, "" for the default.
export function orderHash(order: Order): string {
  const parts = (["cpu", "card", "supply"] as const)
    .filter((k) => order[k] !== DEFAULT_ORDER[k])
    .map((k) => `${k}=${order[k]}`);
  return parts.length ? `#${parts.join("&")}` : "";
}

export function isOrderHash(hash: string): boolean {
  return /^#(cpu|card|supply)=/.test(hash);
}
