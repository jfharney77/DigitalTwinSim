import type { BoardRequest, BoardVerdict, Options, PopulateState } from "../types";

// The trace step's counters.
export function PopulateCounters({
  state: s,
  stepIndex,
  stepCount,
  growing,
}: {
  state: PopulateState | null;
  stepIndex: number;
  stepCount: number;
  growing: boolean;
}) {
  return (
    <div className="an-panel populate-counters">
      <h2>
        Step {stepCount ? stepIndex + 1 : 0} of {stepCount}
      </h2>
      <div className="stat"><span>modules</span><span className="modules">{s ? (s.dimms ? `${s.dimms} x ${s.dimmGb} GB` : "none") : "—"}</span></div>
      <div className="stat"><span>capacity</span><span className="capacity">{s ? `${s.capacityGb.toLocaleString("en-US")} GB` : "—"}</span></div>
      <div className="stat"><span>bandwidth ceiling</span><span className="ceiling">{s ? `${s.ceilingGbs} GB/s` : "—"}</span></div>
      <div className="stat"><span>read it all once</span><span className="sweep">{s?.sweepSeconds != null ? `${s.sweepSeconds} s at least` : "—"}</span></div>
      <div className="stat"><span>per core</span><span>{s ? `${s.perCoreGbs} GB/s on ${s.cores} cores` : "—"}</span></div>
      <div className="stat"><span>empty slots</span><span>{s ? s.spareSlots : "—"}</span></div>
      {growing && <div className="stat"><span>modules taken out</span><span className="removed">{s ? s.modulesRemoved : "—"}</span></div>}
      <div className="mini">
        The ceiling is channels with a module x 4800 MT/s x 8 bytes. It is
        arithmetic, and a program gets less.
      </div>
    </div>
  );
}

// The reader's own board. Every choice comes from GET /api/options.
export function BoardControls({
  options,
  board,
  onBoard,
}: {
  options: Options | null;
  board: BoardRequest;
  onBoard: (b: BoardRequest) => void;
}) {
  const pick = (
    label: string,
    value: string | number,
    list: { id: string; label: string }[],
    onPick: (v: string) => void,
  ) => (
    <label className="field">
      {label}
      <select aria-label={label} value={value} onChange={(e) => onPick(e.target.value)}>
        {list.map((o) => (
          <option key={o.id} value={o.id}>
            {o.label}
          </option>
        ))}
      </select>
    </label>
  );
  return (
    <div className="an-panel order-panel">
      <h2>Your board</h2>
      {pick(
        "Module size",
        board.dimmGb,
        (options?.dimmGb ?? []).map((g) => ({ id: String(g), label: `${g} GB` })),
        (v) => onBoard({ ...board, dimmGb: Number(v) }),
      )}
      {pick(
        "Modules fitted",
        board.dimms,
        (options?.counts ?? []).map((n) => ({ id: String(n), label: String(n) })),
        (v) => onBoard({ ...board, dimms: Number(v) }),
      )}
      {pick("Processor", board.cpu, options?.cpus ?? [], (v) => onBoard({ ...board, cpu: v }))}
    </div>
  );
}

const BASIS: Record<string, string> = {
  read: "On Dell's shop page.",
  derived: "Worked out from Dell's maximum.",
  quoted: "Quoted, not read again.",
};

// POST /api/board, in words.
export function BoardPanel({ verdict: v }: { verdict: BoardVerdict }) {
  return (
    <section className="an-card board-panel">
      <h3 className="curve-title">Your board</h3>
      <p className="board-line">
        <strong>
          {v.board.dimms} x {v.board.dimmGb} GB: {v.capacityGb.toLocaleString("en-US")} GB at {v.ceilingGbs} GB/s at most
        </strong>
        , or {v.perCoreGbs} GB/s for each of the EPYC {v.board.cpu}&apos;s {v.cores} cores. Reading all of it once takes at
        least {v.sweepSeconds} seconds.
      </p>
      <dl className="board-facts">
        <dt>To double it to {v.growth.targetGb.toLocaleString("en-US")} GB</dt>
        <dd className="growth">{v.growth.text}</dd>
        {v.balanceNote && (
          <>
            <dt>Uneven board</dt>
            <dd>{v.balanceNote}</dd>
          </>
        )}
        <dt>Module</dt>
        <dd>
          {BASIS[v.moduleBasis] ?? ""} {v.moduleNote}
        </dd>
        <dt>Heat sink for {v.cpuWatts} W</dt>
        <dd className="heatsink">
          {v.heatsinks.length > 1 ? `Either ${v.heatsinks.join(" or ")}.` : `${v.heatsinks[0]} only.`}
          {v.cpuListed ? "" : " Dell's page marks this processor as no longer available."}
        </dd>
        <dt>Room temperature and liquid cooling</dt>
        <dd>{v.thermalNote}</dd>
      </dl>
    </section>
  );
}
