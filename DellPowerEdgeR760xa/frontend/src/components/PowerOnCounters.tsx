import { MetricReadout } from "@twinsim/twin-ui";
import type { PowerOnState, PowerPhase } from "../types";

const PHASE_LABEL: Record<PowerPhase, string> = {
  racked: "racked, no power",
  power: "power on",
  post: "start-up checks (POST)",
  gpuinit: "GPU driver start",
  load: "job loading",
  sustained: "full load",
  done: "job finished",
};

/** The shared MetricReadout with this twin's rows. */
export function PowerOnCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: PowerOnState | null;
  stepIndex: number;
  stepCount: number;
}) {
  const rise = state?.processorInletAboveRoomC ?? 0;
  return (
    <MetricReadout
      metrics={[
        { label: "added to processor inlet", value: `${rise.toFixed(1)} K` },
        { label: "processor inlet (25 °C room)", value: state ? `${state.processorInletC.toFixed(1)} °C` : "—" },
        { label: "front GPU power", value: `${state?.frontGpuWatts ?? 0} W` },
        { label: "GPU-zone airflow (estimate)", value: `${Math.round(state?.gpuZoneCfm ?? 0)} CFM` },
        {
          label: "card pairs crossing sockets",
          value: state && state.peerPairsTotal > 0
            ? `${state.peerPairsCrossSocket} of ${state.peerPairsTotal}`
            : "not yet enumerated",
        },
        { label: "server power", value: `${state?.powerWatts ?? 0} W` },
        {
          label: "one supply covers it",
          value: state ? `${state.oneSupplyCovers ? "yes" : "no"} (${state.psuRatingW} W)` : "—",
        },
        { label: "phase", value: state ? PHASE_LABEL[state.phase] : "—" },
        { label: "step", value: stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—" },
      ]}
      note={
        <>
          The inlet rise is front GPU watts divided by the heat the estimated
          airflow can carry per degree. Dell publishes no airflow figure for
          this server, so the number is an illustration. Watts other than the
          350 W card assumption are estimates too, and the cards are counted
          from the step where their driver starts.
        </>
      }
    />
  );
}
