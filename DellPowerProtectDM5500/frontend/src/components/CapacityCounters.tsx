import type { Arithmetic, CapacityPhase, CapacityState } from "../types";

const PHASE_LABEL: Record<CapacityPhase, string> = {
  racked: "racked, off",
  stack: "first boot",
  licensed: "permanent licence",
  fill: "full at 24 TB",
  cache: "cache SSD fitted",
  drives: "ten drives fitted",
  ladder: "licence climbing",
  "enclosure-1": "first enclosure",
  "enclosure-2": "second enclosure",
  "enclosure-3": "third enclosure",
  steady: "largest build",
};

export function CapacityCounters({
  state,
  arithmetic,
  stepIndex,
  stepCount,
}: {
  state: CapacityState | null;
  arithmetic: Arithmetic | null;
  stepIndex: number;
  stepCount: number;
}) {
  const row = (label: string, value: string, className?: string) => (
    <div className="stat">
      <span>{label}</span>
      <span className={className}>{value}</span>
    </div>
  );
  const s = state;
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      {row("phase", s ? PHASE_LABEL[s.phase] : "—")}
      {row("step", stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—")}
      {row("drives fitted", s ? `${s.rawTb} TB` : "—", "raw-value")}
      {row("allowed by Dell", s ? `${s.allowedTb} TB` : "—", "allowed-value")}
      {row("licensed", s ? `${s.licensedTb} TB` : "—", "licensed-value")}
      {row("stored (example)", s ? `${s.storedTb} TB` : "—")}
      {row("last licence step", s && s.lastStepTb > 0 ? `${s.lastStepTb} TB` : "—", "last-step-value")}
      {row("drives that add nothing yet", s ? String(s.idleDrives) : "—", "idle-value")}
      {row("metadata cache", s ? `${s.cacheTb} TB` : "—")}
      {row("cache per TB allowed", s ? `${s.cacheGbPerTb} GB` : "—")}
      {row("enclosures", s ? `${s.enclosures} of 3` : "—")}
      {row("elapsed (example)", s ? `day ${s.elapsedDays}` : "—")}
      {s && s.stepsBought.length > 0 && (
        <div className="mini formula">
          Licences bought at this step: {s.stepsBought.join(", ")} TB.
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Every count is computed from what is fitted and licensed. Drive counts,
        limits and licence steps are Dell's
        {arithmetic ? `, including the ${arithmetic.cacheRuleTb} TB cache rule` : ""}. What
        is stored, the days and the order a customer grows in are examples.
      </div>
    </div>
  );
}
