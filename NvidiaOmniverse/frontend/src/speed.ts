// One decimal as the happy path reads, two where the value needs them
// (the collaborative mode's 0.25 m/s).
export function fmtSpeed(v: number): string {
  return v.toFixed(Number.isInteger(v * 10) ? 1 : 2);
}
