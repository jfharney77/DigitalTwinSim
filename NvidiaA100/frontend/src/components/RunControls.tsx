import type { MatmulRequest, Options } from "../types";

// The matmul picker. Every choice comes from GET /api/options.
export function RunControls({
  options,
  req,
  onReq,
}: {
  options: Options | null;
  req: MatmulRequest;
  onReq: (r: MatmulRequest) => void;
}) {
  const set = (patch: Partial<MatmulRequest>) => onReq({ ...req, ...patch });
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
  const nums = (xs: number[] | undefined, unit: (x: number) => string) =>
    xs?.map((x) => ({ id: String(x), label: unit(x) }));
  return (
    <div className="an-panel order-panel">
      <h2>Your matmul</h2>
      {pick("Products per answer (k)", String(req.k), nums(options?.ks, (x) => x.toLocaleString("en-US")), (v) =>
        set({ k: Number(v) }),
      )}
      {pick(
        "Input signs",
        req.signs,
        options?.signs.map((s) => ({ id: s, label: s === "mixed" ? "mixed, they cancel" : "all positive" })),
        (v) => set({ signs: v }),
      )}
      {pick("Matrix size for the time (n)", String(req.n), nums(options?.ns, (x) => `${x.toLocaleString("en-US")} x ${x.toLocaleString("en-US")}`), (v) =>
        set({ n: Number(v) }),
      )}
    </div>
  );
}
