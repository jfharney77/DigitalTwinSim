// DCI-090: the pure helpers behind the restore-order strip and its controls.
// The engine schedules; nothing here decides an order. These turn a plan
// into a step curve and keep an edited system list one the engine accepts.
import type { PlanPolicy, RestoreOrder, RestorePlan, System } from "./types";

export const POLICY_LABEL: Record<PlanPolicy, string> = {
  "one-block": "One block (everything at the end)",
  "largest-first": "Largest first",
  shared: "Shared pipe (every job at once)",
  "as-planned": "Most cost per pipe hour first",
};

export const ORDER_OPTIONS: { value: RestoreOrder; label: string }[] = [
  { value: "as-planned", label: "Most cost per pipe hour first" },
  { value: "largest-first", label: "Largest first" },
  { value: "shared", label: "Shared pipe (every job at once)" },
];

// The illustrative split the guided scenario ships (backend/app/presets.py),
// as shares of a 200 TB estate. Sizes and costs are inputs, not data.
const ILLUSTRATIVE: System[] = [
  { id: "identity", name: "Identity", tb: 2, costPerH: 5, needs: [] },
  { id: "erp", name: "ERP", tb: 20, costPerH: 40, needs: ["identity"] },
  { id: "email", name: "Email", tb: 30, costPerH: 10, needs: ["identity"] },
  { id: "files", name: "File shares", tb: 100, costPerH: 4, needs: ["identity"] },
  { id: "analytics", name: "Analytics", tb: 48, costPerH: 1, needs: ["identity"] },
];
const ILLUSTRATIVE_TB = 200;

// Sizes rescaled to another estate, rounded down to 0.01 TB so the sum can
// never pass the estate (the engine refuses a list that does; what is left
// over becomes its zero-cost "everything else").
export function scaleSystems(systems: System[], fromTb: number, toTb: number): System[] {
  if (fromTb <= 0 || fromTb === toTb) return systems;
  return systems.map((s) => ({
    ...s,
    tb: Math.max(0.01, Math.floor((s.tb * toTb * 100) / fromTb) / 100),
  }));
}

export function illustrativeSystems(estateTb: number): System[] {
  return scaleSystems(ILLUSTRATIVE.map((s) => ({ ...s, needs: [...s.needs] })), ILLUSTRATIVE_TB, estateTb);
}

// Would making `id` need `need` close a loop? True when `need` already
// depends, directly or through others, on `id`.
export function wouldCycle(systems: System[], id: string, need: string): boolean {
  if (id === need) return true;
  const needs = new Map(systems.map((s) => [s.id, s.needs]));
  const seen = new Set<string>();
  const stack = [need];
  while (stack.length) {
    const at = stack.pop() as string;
    if (at === id) return true;
    if (seen.has(at)) continue;
    seen.add(at);
    for (const n of needs.get(at) ?? []) stack.push(n);
  }
  return false;
}

// The systems `id` may be made to wait for without closing a loop.
export function needChoices(systems: System[], id: string): System[] {
  return systems.filter((s) => s.id !== id && !wouldCycle(systems, id, s.id));
}

export interface CurveStep {
  h: number; // hours after the restore order
  pct: number; // share of the hourly cost back from this hour on
}

// The recovery curve as steps: 0 % at the order, up by each system's share
// of the hourly cost at the hour it lands. Systems landing in the same hour
// (the one-block case) make one step. With no cost entered at all the curve
// is one step to 100 % when the last system lands.
export function curveSteps(backAtH: Record<string, number>, plan: RestorePlan): CurveStep[] {
  const total = plan.totalCostPerH;
  const cost = new Map(plan.systems.map((s) => [s.id, s.costPerH]));
  const hours = [...new Set(Object.values(backAtH))].sort((a, b) => a - b);
  const steps: CurveStep[] = [{ h: 0, pct: 0 }];
  let back = 0;
  for (const h of hours) {
    for (const [id, at] of Object.entries(backAtH)) {
      if (at === h) back += cost.get(id) ?? 0;
    }
    const last = h === hours[hours.length - 1];
    const pct = total > 0 ? (100 * back) / total : last ? 100 : 0;
    steps.push({ h, pct: last ? 100 : Math.round(pct * 10) / 10 });
  }
  return steps;
}

// The share back at `h` hours after the order, read off the steps.
export function shareAt(steps: CurveStep[], h: number): number {
  let pct = 0;
  for (const s of steps) if (s.h <= h) pct = s.pct;
  return pct;
}

// An SVG path for the steps on a w x h box whose x axis ends at xMax hours:
// flat until a system lands, then straight up.
export function stepPath(steps: CurveStep[], xMax: number, w: number, h: number, pad = 3): string {
  if (steps.length === 0 || xMax <= 0) return "";
  const x = (hr: number) => (Math.min(hr, xMax) / xMax) * w;
  const y = (pct: number) => h - pad - (pct / 100) * (h - 2 * pad);
  let d = `M${x(steps[0].h).toFixed(1)},${y(steps[0].pct).toFixed(1)}`;
  let prev = steps[0].pct;
  for (const s of steps.slice(1)) {
    d += ` L${x(s.h).toFixed(1)},${y(prev).toFixed(1)} L${x(s.h).toFixed(1)},${y(s.pct).toFixed(1)}`;
    prev = s.pct;
  }
  d += ` L${w.toFixed(1)},${y(prev).toFixed(1)}`;
  return d;
}

export function policyOutcome(plan: RestorePlan, policy: PlanPolicy) {
  return plan.policies.find((p) => p.policy === policy) ?? null;
}

const whole = (v: number) => Math.round(v).toLocaleString("en-US");

// What the brute-force check found, as one sentence for the strip.
export function verdict(plan: RestorePlan): string {
  if (!plan.bruteForceChecked) {
    return "More than eight systems, so the order was not checked against every allowed order.";
  }
  if (plan.greedyIsOptimal) {
    return "Checked against every allowed order: none costs less than most cost per pipe hour first.";
  }
  const planned = policyOutcome(plan, "as-planned");
  const names = new Map(plan.systems.map((s) => [s.id, s.name]));
  const order = plan.bestOrder.map((id) => names.get(id) ?? id).join(", then ");
  return (
    `A cheaper order exists. Trying every allowed order found ${order}: ` +
    `${whole(plan.bestWeightedDowntime ?? 0)} unit-hours against ` +
    `${whole(planned?.weightedDowntime ?? 0)} for most cost per pipe hour first. ` +
    "The rule can lose when systems wait on each other."
  );
}

// "976 unit-hours, 26% of one block" for the chosen order.
export function againstOneBlock(plan: RestorePlan): string {
  const block = policyOutcome(plan, "one-block");
  if (!block || block.weightedDowntime <= 0) return `${whole(plan.weightedDowntime)} unit-hours`;
  const pct = Math.round((100 * plan.weightedDowntime) / block.weightedDowntime);
  return `${whole(plan.weightedDowntime)} unit-hours, ${pct}% of one block`;
}

export function describeCurve(plan: RestorePlan): string {
  const parts = plan.systems.map((s) => `${s.name} back ${s.backAtH.toFixed(1)} hours after the restore order`);
  return (
    `Recovery curve, ${POLICY_LABEL[plan.policy]}: ${parts.join("; ")}. ` +
    `Dashed line: one block, everything back at ${plan.lastBackAtH.toFixed(1)} hours.`
  );
}
