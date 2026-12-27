// The line under the health tile: the three component scores, and which one
// set "worst" (the minimum). Pure, so test/healthLine.test.ts reads it.
export function componentLine(components: Record<string, number>): string {
  const entries = Object.entries(components);
  const low = Math.min(...entries.map(([, v]) => v));
  const scores = entries.map(([k, v]) => `${k} ${v.toFixed(0)}`).join(" · ");
  if (low >= 100) return `${scores}. Nothing below 100.`;
  const names = entries.filter(([, v]) => v === low).map(([k]) => k);
  return `${scores}. Worst: ${names.join(" and ")}.`;
}
