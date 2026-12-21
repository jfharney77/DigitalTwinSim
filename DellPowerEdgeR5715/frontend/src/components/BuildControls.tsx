import type { Build, BuildRow, ProcessorId } from "../types";
import { NICS_GBE, PORTS, PROCESSORS, READERS, STRIPS_KIB, changed, stripLabel } from "../backupClock";

const CORES: Record<string, number> = { "9015": 8, "9135": 16, "9255": 24, "9335": 32 };
const JOB: Record<string, string> = { ingest: "ingest", restore: "restore", verify: "verify" };

// The reader's own build. Every choice is looked up in the engine's grid
// (GET /api/builds); nothing is computed here.
export function BuildControls({
  build,
  row,
  storyRow,
  onBuild,
  onReset,
}: {
  build: Build;
  row: BuildRow | null;
  storyRow: BuildRow | null;
  onBuild: (b: Build) => void;
  onReset: () => void;
}) {
  const moved = row && storyRow ? changed(storyRow, row) : [];
  const same = row !== null && storyRow !== null && JSON.stringify(row) === JSON.stringify(storyRow);
  return (
    <div className="an-panel build-controls">
      <h2>Your build</h2>
      <label className="field">
        Processor
        <select
          aria-label="Processor"
          value={build.processor}
          onChange={(e) => onBuild({ ...build, processor: e.target.value as ProcessorId })}
        >
          {PROCESSORS.map((p) => (
            <option key={p} value={p}>
              EPYC {p}, {CORES[p]} cores
            </option>
          ))}
        </select>
      </label>
      <label className="field">
        Network link
        <select aria-label="Network link" value={build.nicGbe} onChange={(e) => onBuild({ ...build, nicGbe: Number(e.target.value) })}>
          {NICS_GBE.map((n) => (
            <option key={n} value={n}>
              {n} GbE
            </option>
          ))}
        </select>
      </label>
      <label className="field">
        Ports in use
        <select aria-label="Ports in use" value={build.ports} onChange={(e) => onBuild({ ...build, ports: Number(e.target.value) })}>
          {PORTS.map((n) => (
            <option key={n} value={n}>
              {n}
            </option>
          ))}
        </select>
      </label>
      <label className="field">
        RAID strip size (model input)
        <select aria-label="RAID strip size" value={build.stripKib} onChange={(e) => onBuild({ ...build, stripKib: Number(e.target.value) })}>
          {STRIPS_KIB.map((n) => (
            <option key={n} value={n}>
              {stripLabel(n)}
            </option>
          ))}
        </select>
      </label>
      <label className="field">
        Verify read threads
        <select
          aria-label="Verify read threads"
          value={build.verifyReaders}
          onChange={(e) => onBuild({ ...build, verifyReaders: Number(e.target.value) })}
        >
          {READERS.map((n) => (
            <option key={n} value={n}>
              {n}
              {n === 1 ? " (Proxmox's default)" : ""}
            </option>
          ))}
        </select>
      </label>
      <p className="mini build-effect">
        {same
          ? "This is the build the story plays."
          : moved.length === 0
            ? "Against the story's build this changes none of the three times."
            : `Against the story's build this changes: ${moved.map((m) => JOB[m]).join(", ")}.`}
      </p>
      {!same && (
        <div className="btnrow">
          <button onClick={onReset}>Back to the story&apos;s build</button>
        </div>
      )}
    </div>
  );
}
