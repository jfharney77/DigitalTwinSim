import type { BuildRequest, Options } from "../types";

// The build and room picker. Every choice comes from GET /api/options.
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
    value: string,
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
      <h2>Your build and room</h2>
      {pick("GPU module (four)", build.gpu, options?.gpus, (v) => set({ gpu: v }))}
      {pick("Processors (two)", build.cpu, options?.cpus, (v) => set({ cpu: v }))}
      <label className="field">
        Inlet temperature: {build.inletC} °C
        <input
          type="range"
          aria-label="Inlet temperature"
          min={options?.inletMinC ?? 10}
          max={options?.inletMaxC ?? 45}
          value={build.inletC}
          onChange={(e) => set({ inletC: Number(e.target.value) })}
        />
      </label>
      <label className="field">
        Altitude: {build.altitudeM.toLocaleString("en-US")} m
        <input
          type="range"
          aria-label="Altitude"
          min={0}
          max={options?.altitudeMaxM ?? 3048}
          step={100}
          value={build.altitudeM}
          onChange={(e) => set({ altitudeM: Number(e.target.value) })}
        />
      </label>
    </div>
  );
}
