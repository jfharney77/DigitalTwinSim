// DCI-290: the sums behind the "Fingers and tries" page, so its sliders need
// no round trip. The same sums are in backend/app/biometrics.py;
// biometrics.test.ts holds this file to the backend's served tables.

// Chance a stranger is accepted within `tries` touches against `fingers`
// enrolled templates, every comparison taken as independent (an upper bound).
export const impostorAccept = (far: number, fingers: number, tries: number): number =>
  1 - Math.pow(1 - far, fingers * tries);

// Chance of guessing a random PIN of `digits` digits in `tries` different guesses.
export const pinGuess = (digits: number, tries: number): number => Math.min(1, tries / Math.pow(10, digits));

export interface FleetDay {
  signins: number;
  averageFrr: number;
  firstTryFailures: number;
  fallbacksClustered: number;
  fallbacksIndependent: number;
  ratio: number;
}

export function fallbackRate(
  users: number,
  signins: number,
  tries: number,
  frrGood: number,
  frrBad: number,
  badDay: number,
): FleetDay {
  const total = users * signins;
  const averageFrr = badDay * frrBad + (1 - badDay) * frrGood;
  const fallbacksClustered = total * (badDay * Math.pow(frrBad, tries) + (1 - badDay) * Math.pow(frrGood, tries));
  const fallbacksIndependent = total * Math.pow(averageFrr, tries);
  return {
    signins: total,
    averageFrr,
    firstTryFailures: total * averageFrr,
    fallbacksClustered,
    fallbacksIndependent,
    ratio: fallbacksIndependent > 0 ? fallbacksClustered / fallbacksIndependent : 0,
  };
}

// "1 in 2,000": two significant figures above 100, so 1 in 2,000.49 reads 2,000.
export function oneIn(p: number): string {
  if (p <= 0) return "never";
  if (p >= 1) return "certain";
  const n = 1 / p;
  const digits = Math.max(0, Math.floor(Math.log10(n)) - 1);
  const unit = Math.pow(10, digits);
  return `1 in ${(Math.round(n / unit) * unit).toLocaleString("en-US")}`;
}

// A count per day: whole numbers when large, two figures when small.
export function perDay(v: number): string {
  if (v >= 100) return Math.round(v).toLocaleString("en-US");
  if (v >= 10) return v.toFixed(1);
  if (v >= 0.1) return v.toFixed(2);
  return v === 0 ? "0" : v.toPrecision(2);
}

// Position of a probability on a log axis from 10^lo to 10^hi, clamped to 0..1.
export const logPos = (p: number, lo: number, hi: number): number =>
  Math.min(1, Math.max(0, (Math.log10(p) - lo) / (hi - lo)));

// Rows for labels drawn to the right of their marks: the rightmost mark takes
// the row nearest the axis and each mark to its left the next row up, so no
// mark's line can pass through another mark's label.
export function stackRows(xs: number[]): number[] {
  const rows = new Array<number>(xs.length).fill(0);
  xs.map((x, i) => [x, i] as const)
    .sort((a, b) => b[0] - a[0] || a[1] - b[1])
    .forEach(([, i], row) => {
      rows[i] = row;
    });
  return rows;
}
