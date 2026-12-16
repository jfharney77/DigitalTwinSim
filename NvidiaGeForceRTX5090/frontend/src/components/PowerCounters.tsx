import { TraceHeroCounters } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import type { PowerPhase, PowerState, SenseRow, SharingRow } from "../types";

const PHASE_LABEL: Record<PowerPhase, string> = {
  seated: "seated — no cable",
  cabled: "cable connected — PC off",
  power: "rails up — slot power only",
  sense: "sense pins read",
  boot: "boot — power-up limit",
  idle: "idle — full limit in force",
  ramp: "load ramping",
  full: "full power — 575 W",
  sustained: "sustained — hours at full power",
  done: "done — back to idle",
  peak: "one millisecond at the peak",
  trip: "supply tripped — PC off",
  ride: "supply rode through",
};

const w = (n: number | undefined) => `${(n ?? 0).toLocaleString("en-US")} W`;
const a = (n: number | undefined) => `${(n ?? 0).toFixed(2)} A`;

export function PowerCounters({
  state,
  stepIndex,
  viz,
  trace,
  stepCount,
}: {
  state: PowerState | null;
  stepIndex: number;
  viz?: Viz | null;
  trace?: readonly object[];
  stepCount: number;
}) {
  const flowing = !!state && state.connectorWatts > 0;
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <TraceHeroCounters specs={viz?.heroCounters} trace={trace ?? []} cursor={stepIndex} />
      <div className="stat">
        <span>phase</span>
        <span>{state ? PHASE_LABEL[state.phase] : "—"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>sense pins (SENSE0/SENSE1)</span>
        <span>{state?.senseCode ?? "unread"}</span>
      </div>
      <div className="stat">
        <span>limit in force</span>
        <span>
          {state?.restartNeeded
            ? "0 W — sense code lost"
            : state?.sensePinsRead
              ? `${w(state.activeLimitWatts)} of ${w(state.sensedLimitWatts)}`
              : "not yet read"}
        </span>
      </div>
      <div className="stat">
        <span>headroom under the limit</span>
        <span>{state?.sensePinsRead ? w(state.headroomWatts) : "—"}</span>
      </div>
      <div className="stat">
        <span>from the slot</span>
        <span>{w(state?.slotWatts)}</span>
      </div>
      <div className="stat">
        <span>through the connector</span>
        <span>{w(state?.connectorWatts)}</span>
      </div>
      {state?.peakDurationMicros ? (
        <div className="stat">
          <span>connector, 1 s average</span>
          <span>{w(state.connectorSustainedWatts)}</span>
        </div>
      ) : null}
      {state?.systemWatts != null && (
        <>
          <div className="stat">
            <span>whole PC asks the supply for</span>
            <span>{w(state.systemWatts)}</span>
          </div>
          <div className="stat">
            <span>supply may give</span>
            <span>
              {state.supplyTripped
                ? "nothing — restart needed"
                : `${w(state.supplyAllowedWatts ?? 0)} ${
                    state.peakDurationMicros
                      ? `for ${state.peakDurationMicros.toLocaleString("en-US")} µs`
                      : "without end"
                  }`}
            </span>
          </div>
        </>
      )}
      <div className="stat">
        <span>card power (the sum)</span>
        <span>{w(state?.cardWatts)}</span>
      </div>
      <div className="stat">
        <span>spent: GPU · memory · regulator loss · rest</span>
        <span>
          {state
            ? `${state.gpuWatts} · ${state.memoryWatts} · ${state.regulatorLossWatts} · ${state.restWatts} W`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>connector current</span>
        <span>{a(state?.connectorAmps)}</span>
      </div>
      <div className="stat">
        <span>per 12 V pin, if shared evenly</span>
        <span>
          {flowing
            ? `${a(state?.evenSharePinAmps)} of ${state?.pinRatingAmps} A · margin ${state?.pinMargin.toFixed(2)}`
            : "—"}
        </span>
      </div>
      {state?.peakDurationMicros ? (
        <div className="mini">
          The pin figure above is momentary. The design guide limits the
          connector's current as an RMS over one second (55 A at 600 W);
          this second is {a(state.connectorRmsAmps)}.
        </div>
      ) : null}
      <div className="stat">
        <span>pins measured individually</span>
        <span>{state ? `${state.pinsMonitoredIndividually} of 6` : "—"}</span>
      </div>
      <div className="stat">
        <span>elapsed (typical)</span>
        <span>{state ? `t+${state.elapsedSeconds}s` : "t+0s"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Sustained draw above the sensed limit, a one-second average, is the
        number this card exists to keep at zero, and it does. Pins measured individually is also zero, and
        there zero is a limitation of the Founders Edition design: the even
        share shown is an assumption the card cannot check. NVIDIA's 575 W,
        the specification's limits and its 9.2 A pin rating are
        published; the slot share, the per-part watts and the timings are
        illustrative.
      </div>
    </div>
  );
}

// Every state of the two sense pins, and what follows for this card.
export function SenseTable({ rows }: { rows: SenseRow[] }) {
  if (rows.length === 0) return null;
  return (
    <div className="an-panel">
      <h2>Every sense code, the same card</h2>
      <table className="fit-table">
        <thead>
          <tr>
            <th>SENSE0/1</th>
            <th>Limit · at power-up</th>
            <th>Card obeys</th>
            <th>Card ignores, sustained</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id} className={r.fitted ? "fit-row fit-fitted" : "fit-row"} title={r.basis}>
              <td>{r.senseCode}</td>
              <td>
                {r.powersOn
                  ? `${r.sustainedLimitWatts} W · ${r.initialLimitWatts} W`
                  : "0 W"}
              </td>
              <td className="fit-yes">
                {r.powersOn
                  ? `${r.cardWatts} W${r.fullPower ? ", full power" : ", capped"}`
                  : "no power"}
              </td>
              <td className={r.ignoredAboveLimitWatts > 0 ? "fit-no" : "fit-yes"}>
                {r.ignoredAboveLimitWatts > 0
                  ? `over by ${r.ignoredAboveLimitWatts} W`
                  : "0 W over"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="mini" style={{ marginTop: 8 }}>
        The limits are the connector specification's. The marked row is the
        cable the trace plays. Card obeys caps the card's power at the
        limit; card ignores puts the full 563 W on the connector regardless
        and shows what the counter would read. ComputerBase measured a 450 W
        cap on two partner cards with three of four 8-pin leads connected;
        the 300 W and 150 W rows are arithmetic only. Hover a
        row for its basis.
      </div>
    </div>
  );
}

// The same total current, shared evenly and unevenly between six pins.
export function SharingTable({ rows }: { rows: SharingRow[] }) {
  if (rows.length === 0) return null;
  return (
    <div className="an-panel">
      <h2>The same total, shared two ways</h2>
      <table className="fit-table">
        <thead>
          <tr>
            <th>Contacts</th>
            <th>Amps on each 12 V pin</th>
            <th>Over 9.2 A</th>
            <th>Sustained above limit</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id} className="fit-row" title={r.basis}>
              <td>{r.name}</td>
              <td>{r.pinAmps.map((x) => x.toFixed(1)).join(" · ")}</td>
              <td className={r.pinsOverRating > 0 ? "fit-no" : "fit-yes"}>
                {r.pinsOverRating} of 6
              </td>
              <td className="fit-yes">{r.aboveSensedLimitWatts} W</td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="mini" style={{ marginTop: 8 }}>
        Both rows carry the same {rows[0].connectorWatts} W (
        {rows[0].connectorAmps} A) and both leave the sustained counter at zero. The
        contact resistances are illustrative; the second row's pattern is
        the one der8auer measured on a Founders Edition with a used cable
        (over 22 A in two wires, about 2 A in the rest), not his values.
        {rows[0].visibleToTheCard
          ? " This card measures each pin and could tell the rows apart."
          : " The Founders Edition joins the six pins before measuring, so it cannot tell these rows apart."}
      </div>
    </div>
  );
}
