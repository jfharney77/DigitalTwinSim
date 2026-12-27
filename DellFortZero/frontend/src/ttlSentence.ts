// Which knob sets the exposure of a stolen grant, in one sentence. Pure, so
// the rule is unit-tested (ttlSentence.test.ts).
export function dominantKnob(
  ttlS: number,
  detectDelayS: number | null,
  meanDecisionS: number | null,
): string {
  const load =
    meanDecisionS === null
      ? " The policy engine cannot carry this lifetime: renewals arrive faster than it decides."
      : "";
  if (detectDelayS === null) {
    return `With no push revocation the TTL is the security knob: a stolen grant stays usable for half of it on average.${load}`;
  }
  // Exposure is D - D^2/(2T). A one percent change in D moves it more than a
  // one percent change in T exactly while D < 2T/3.
  if (detectDelayS < (2 * ttlS) / 3) {
    return `The detection delay dominates: speeding up revocation cuts exposure more than shortening the grant does, for a theft that is detected.${load}`;
  }
  return `The TTL still dominates: the detector is slow beside the grant's life, so expiry does most of the work.${load}`;
}
