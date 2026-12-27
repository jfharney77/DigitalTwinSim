// The data-cap panel's arithmetic (TI-073), the same as backend/app/datacap.py.
// The sliders are recomputed here from the route's GB-an-hour figures, so they
// also work on the hosted site, which holds only the default answer.

export interface Month {
  monthGb: number;
  totalGb: number;
  fits: boolean;
  // The hour of play at which the cap runs out.
  hoursToCap: number;
}

export function month(
  gbPerHour: number,
  hours: number,
  capGb: number,
  otherGb: number,
): Month {
  const monthGb = hours * gbPerHour;
  const totalGb = monthGb + otherGb;
  return {
    monthGb,
    totalGb,
    fits: totalGb <= capGb,
    hoursToCap: Math.max(0, capGb - otherGb) / gbPerHour,
  };
}
