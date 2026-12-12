import type { BuildRequest, Options } from "../types";

// The build picker. Every choice comes from GET /api/options, so the page
// hard-codes no processor, chassis, riser or GPU.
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
  const nums = (xs: number[] | undefined, unit: string) => xs?.map((x) => ({ id: String(x), label: `${x} ${unit}` }));
  return (
    <div className="an-panel order-panel">
      <h2>Your build</h2>
      {pick("Processor", build.cpu, options?.cpus, (v) => set({ cpu: v }))}
      {pick("DIMM label", build.dimmMts, nums(options?.dimmMts, "MT/s"), (v) => set({ dimmMts: Number(v) }))}
      {pick("DIMM size (twelve of them)", build.dimmGb, nums(options?.dimmGb, "GB"), (v) => set({ dimmGb: Number(v) }))}
      {pick("Front chassis", build.chassis, options?.chassis, (v) => set({ chassis: v }))}
      <label className="field check">
        <input type="checkbox" checked={build.rear} onChange={(e) => set({ rear: e.target.checked })} /> Rear drives fitted
      </label>
      {pick("Riser configuration", build.riser, options?.risers, (v) => set({ riser: v }))}
      {pick("GPU", build.gpu, options?.gpus, (v) =>
        set({ gpu: v, gpuCount: v === "none" ? 0 : Math.max(1, build.gpuCount) }),
      )}
      {build.gpu !== "none" &&
        pick(
          "How many",
          build.gpuCount,
          [1, 2, 3, 4, 5, 6, 7, 8, 9].map((n) => ({ id: String(n), label: String(n) })),
          (v) => set({ gpuCount: Number(v) }),
        )}
      {pick("Fans", build.fans, options?.fans, (v) => set({ fans: v }))}
      {pick("Heat sink", build.heatsink, options?.heatsinks, (v) => set({ heatsink: v }))}
    </div>
  );
}
