import type { BuildRequest, Options } from "../types";

const BOSS_LABEL: Record<string, string> = { none: "none", "480": "BOSS-N1, 480 GB", "960": "BOSS-N1, 960 GB" };

// The build picker and the playback buttons. Every choice comes from
// GET /api/options, so the page hard-codes no processor, configuration or room.
export function BuildControls({
  options,
  build,
  onBuild,
  failFan,
  canFail,
  onFailFan,
  speed,
  running,
  done,
  phaseLabel,
  onSpeed,
  onRun,
  onPause,
  onStep,
  onReset,
}: {
  options: Options | null;
  build: BuildRequest;
  onBuild: (b: BuildRequest) => void;
  failFan: boolean;
  canFail: boolean;
  onFailFan: (on: boolean) => void;
  speed: number;
  running: boolean;
  done: boolean;
  phaseLabel: string;
  onSpeed: (s: number) => void;
  onRun: () => void;
  onPause: () => void;
  onStep: () => void;
  onReset: () => void;
}) {
  const set = (patch: Partial<BuildRequest>) => onBuild({ ...build, ...patch });
  return (
    <>
      <div className="an-panel order-panel">
        <h2>The build</h2>
        <label className="field">
          Processors (two)
          <select aria-label="Processor power" value={build.tdp} onChange={(e) => set({ tdp: Number(e.target.value) })}>
            {options?.tdps.map((t) => (
              <option key={t} value={t}>
                {t} W
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          Configuration and rear storage
          <select aria-label="Configuration" value={build.config} onChange={(e) => set({ config: e.target.value })}>
            {options?.configs.map((c) => (
              <option key={c.id} value={c.id}>
                {c.label}
              </option>
            ))}
          </select>
        </label>
        <label className="field check">
          <input type="checkbox" checked={build.rear} onChange={(e) => set({ rear: e.target.checked })} /> Rear drive module fitted
        </label>
        <label className="field">
          GPU
          <select aria-label="GPU" value={build.gpu} onChange={(e) => set({ gpu: e.target.value })}>
            {options?.gpus.map((g) => (
              <option key={g} value={g}>
                {g === "a2" ? "NVIDIA A2 (low profile)" : "none"}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          DIMMs
          <select aria-label="DIMM size" value={build.dimmGb} onChange={(e) => set({ dimmGb: Number(e.target.value) })}>
            {options?.dimmsGb.map((d) => (
              <option key={d} value={d}>
                {d} GB
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          Boot module
          <select aria-label="Boot module" value={build.boss} onChange={(e) => set({ boss: e.target.value })}>
            {options?.boss.map((b) => (
              <option key={b} value={b}>
                {BOSS_LABEL[b] ?? b}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          Power supplies
          <select aria-label="Power supplies" value={build.psus} onChange={(e) => set({ psus: Number(e.target.value) })}>
            {options?.psus.map((p) => (
              <option key={p} value={p}>
                {p === 2 ? "two, redundant" : "one"}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          Room temperature
          <select aria-label="Room temperature" value={build.roomC} onChange={(e) => set({ roomC: Number(e.target.value) })}>
            {options?.roomsC.map((t) => (
              <option key={t} value={t}>
                {t} °C
              </option>
            ))}
          </select>
        </label>
        <label className="field check">
          <input type="checkbox" checked={failFan} disabled={!canFail} onChange={(e) => onFailFan(e.target.checked)} /> Fail one fan
        </label>
      </div>
      <div className="an-panel">
        <h2>Playback</h2>
        <div className="btnrow tw-controls-bar">
          {running ? (
            <button className="primary" onClick={onPause}>
              Pause
            </button>
          ) : (
            <button className="primary" onClick={onRun}>
              Run
            </button>
          )}
          <button onClick={onStep}>Step</button>
          <button onClick={onReset}>Reset</button>
        </div>
        <label className="field" style={{ marginTop: 10 }}>
          Speed
          <input type="range" min={1} max={20} value={speed} onChange={(e) => onSpeed(Number(e.target.value))} />
        </label>
        <div className="phase">
          {done ? "✓ " : ""}
          {phaseLabel}
        </div>
        <div className="mini" style={{ marginTop: 8 }}>
          The trace is computed by the backend; Run only plays it back. The
          first two steps are the build and Dell&apos;s tables; the rest follow
          the air through the box at the fan speed the controller settles on.
        </div>
      </div>
    </>
  );
}
