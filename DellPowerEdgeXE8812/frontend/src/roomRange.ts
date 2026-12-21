// DCI-403: the "to the room" counter's text. A range of watts in one unit:
// "157 to 475 W", "0.5 to 8.6 kW". Run the checks with `npm test`.
export function fmtRange(low: number, high: number): string {
  if (high < 1000) return low === high ? `${low} W` : `${low} to ${high} W`;
  const kw = (w: number) => (w / 1000).toFixed(1);
  return kw(low) === kw(high) ? `${kw(high)} kW` : `${kw(low)} to ${kw(high)} kW`;
}
