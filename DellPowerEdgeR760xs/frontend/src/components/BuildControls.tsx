import type { BuildRequest, Options } from "../types";

// The build picker. Every choice comes from GET /api/options.
export function BuildControls({
  options,
  build,
  onBuild,
}: {
  options: Options | null;
  build: BuildRequest;
  onBuild: (b: BuildRequest) => void;
}) {
  const set = (patch: Partial<BuildRequest>) => onBuild({ ...build, ...patch });
  const pick = (
    label: string,
    value: string | number,
    list: { id: string; label: string }[] | undefined,
    onPick: (v: string) => void,
  ) => (
    <label className="field">
      {label}
      <select aria-label={label} value={value} onChange={(e) => onPick(e.target.value)}>
        {list?.map((o) => (
          <option key={o.id} value={o.id}>
            {o.label}
          </option>
        ))}
      </select>
    </label>
  );
  return (
    <div className="an-panel order-panel">
      <h2>Your build</h2>
      {pick("Processors (two)", build.cpu, options?.cpus, (v) => set({ cpu: v }))}
      {pick("DIMMs", build.dimm, options?.dimms, (v) => set({ dimm: v }))}
      {pick("Drive cage", build.config, options?.configs, (v) => set({ config: v }))}
      <label className="field check">
        <input type="checkbox" checked={build.boss} onChange={(e) => set({ boss: e.target.checked })} /> BOSS-N1 boot card
      </label>
      {pick(
        "NVIDIA A2 GPUs",
        build.gpus,
        options?.gpus.map((n) => ({ id: String(n), label: String(n) })),
        (v) => set({ gpus: Number(v) }),
      )}
      {pick(
        "Power supplies",
        build.psus,
        options?.psus.map((n) => ({ id: String(n), label: n === 2 ? "two, redundant" : "one" })),
        (v) => set({ psus: Number(v) }),
      )}
    </div>
  );
}
