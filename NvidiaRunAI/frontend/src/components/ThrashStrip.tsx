import { useEffect, useState } from "react";
import { THRASH_DEFAULT, fetchThrash } from "../api";
import { useLevel } from "../level";
import type { ThrashInput, ThrashKind, ThrashResponse, ThrashSweepPoint } from "../types";

// An owner that keeps coming back (TI-054). It sits under the day and does not
// change it: the backend works out what the borrowing sweep keeps when its
// GPUs are taken every few minutes, and serves the strip and both curves.
// Every number drawn here is read from /api/thrash.

const CHOICES: { key: keyof ThrashInput; label: string; values: number[] }[] = [
  { key: "period", label: "Owner returns every (min)", values: [20, 30, 60, 120] },
  { key: "ownerMinutes", label: "Owner job lasts (min)", values: [5, 10, 15] },
  { key: "checkpoint", label: "Borrower saves every (min)", values: [5, 15, 30, 45] },
  { key: "restart", label: "Restart takes (min)", values: [0, 2, 5] },
  { key: "minRuntime", label: "Minimum runtime (min)", values: [0, 20, 25, 32, 60] },
  { key: "grace", label: "Grace to save on exit (min, 0 is off)", values: [0, 1, 2, 5] },
];

const KINDS: { kind: ThrashKind; label: string; colour: string }[] = [
  { kind: "restart", label: "restarting", colour: "var(--dell-muted)" },
  { kind: "saved", label: "work kept", colour: "var(--dell-ok)" },
  { kind: "lost", label: "work thrown away", colour: "var(--dell-error)" },
  { kind: "write", label: "saving on exit", colour: "var(--dell-warning)" },
  { kind: "open", label: "unsaved at 20:00", colour: "var(--sm-edge)" },
  { kind: "owner", label: "the owner's job", colour: "var(--accent)" },
];

const n = (x: number) => x.toLocaleString("en-US");

/** `#thrash=on&tk=15&tm=25` opens the strip with those choices. */
export function thrashFromHash(p: Record<string, string>): {
  open: boolean;
  inputs: ThrashInput;
} {
  const keys: Record<string, keyof ThrashInput> = {
    tp: "period",
    to: "ownerMinutes",
    tk: "checkpoint",
    tr: "restart",
    tm: "minRuntime",
    tg: "grace",
  };
  const inputs = { ...THRASH_DEFAULT };
  for (const [short, key] of Object.entries(keys)) {
    const value = Number(p[short]);
    if (p[short] !== undefined && CHOICES.find((c) => c.key === key)!.values.includes(value)) {
      inputs[key] = value;
    }
  }
  return { open: p.thrash === "on", inputs };
}

function Curve({
  points,
  value,
  current,
  label,
}: {
  points: ThrashSweepPoint[];
  value: (p: ThrashSweepPoint) => number;
  current: number;
  label: string;
}) {
  const top = Math.max(1, ...points.map(value));
  const last = points[points.length - 1].minRuntime;
  const xy = (p: ThrashSweepPoint) => `${p.minRuntime},${52 - (value(p) / top) * 50}`;
  return (
    <svg
      viewBox={`0 0 ${last} 54`}
      preserveAspectRatio="none"
      role="img"
      aria-label={label}
      className="thrash-curve"
    >
      <line x1={0} y1={52} x2={last} y2={52} stroke="var(--sm-edge)" vectorEffect="non-scaling-stroke" />
      <polyline
        points={points.map(xy).join(" ")}
        fill="none"
        stroke="var(--accent)"
        strokeWidth={2}
        vectorEffect="non-scaling-stroke"
      />
      {current <= last && (
        <line
          x1={current}
          y1={0}
          x2={current}
          y2={52}
          stroke="var(--dell-warning)"
          strokeWidth={2}
          vectorEffect="non-scaling-stroke"
        />
      )}
    </svg>
  );
}

export function ThrashStrip({ initial }: { initial: { open: boolean; inputs: ThrashInput } }) {
  const [open, setOpen] = useState(initial.open);
  const [inputs, setInputs] = useState(initial.inputs);
  const [data, setData] = useState<ThrashResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  // A link typed into an open tab, or the back button.
  useEffect(() => {
    const onHash = () => {
      const params = Object.fromEntries(new URLSearchParams(window.location.hash.slice(1)));
      if (params.thrash !== "on") return;
      const next = thrashFromHash(params);
      setOpen(true);
      setInputs(next.inputs);
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  useEffect(() => {
    if (!open) return;
    let stale = false;
    fetchThrash(inputs)
      .then((d) => {
        if (stale) return;
        setData(d);
        setError(null);
      })
      .catch((e) => {
        if (!stale) setError(String(e));
      });
    return () => {
      stale = true;
    };
  }, [open, inputs, level]);

  return (
    <section className="thrash">
      <h2>An owner that keeps coming back</h2>
      <button className="thrash-toggle" aria-expanded={open} onClick={() => setOpen(!open)}>
        {open ? "Hide it" : "Show what the borrower keeps"}
      </button>
      {open && error && <div className="mini an-error">{error}</div>}
      {open && data && (
        <>
          <p className="thrash-intro">{data.intro}</p>
          <div className="thrash-inputs">
            {CHOICES.map((c) => (
              <label key={c.key} className="field">
                {c.label}
                <select
                  name={c.key}
                  value={inputs[c.key]}
                  onChange={(e) => setInputs({ ...inputs, [c.key]: Number(e.target.value) })}
                >
                  {c.values.map((v) => (
                    <option key={v} value={v}>
                      {v}
                    </option>
                  ))}
                </select>
              </label>
            ))}
          </div>
          <div className="thrash-result" aria-live="polite">
            <div className="stat">
              <span>GPU-minutes of work kept by the sweep</span>
              <span>
                {n(data.savedGpuMinutes)} of {n(data.borrowerGpuMinutes)} held
              </span>
            </div>
            <div className="stat">
              <span>busy GPU-minutes that saved nothing</span>
              <span>{n(data.busyGpuMinutesThatSavedNothing)}</span>
            </div>
            <div className="stat">
              <span>work kept per window</span>
              <span>
                {data.savedMinutesPerWindow} min of {data.heldMinutes} held (
                {data.exitSaves ? "saved on exit" : `first save at ${data.firstSaveMinutes}`})
              </span>
            </div>
            <div className="stat">
              <span>owner wait per job</span>
              <span>
                {data.ownerWaitMinutesPerJob} min over {data.ownerJobs} jobs
              </span>
            </div>
            <svg
              viewBox={`0 0 ${data.dayMinutes} 24`}
              preserveAspectRatio="none"
              role="img"
              aria-label={`The sweep's ${data.borrowerGpus} GPUs from 07:00 to 20:00: ${n(data.savedGpuMinutes)} GPU-minutes of work kept, ${n(data.busyGpuMinutesThatSavedNothing)} busy and saving nothing, ${n(data.ownerGpuMinutes)} with the owner.`}
              className="thrash-strip"
            >
              {data.segments.map((s) => (
                <rect
                  key={`${s.window}-${s.kind}`}
                  className={`thrash-${s.kind}`}
                  x={s.start}
                  y={0}
                  width={s.end - s.start}
                  height={24}
                  fill={KINDS.find((k) => k.kind === s.kind)!.colour}
                >
                  <title>
                    {`Window ${s.window}, from ${s.startClock}: ${KINDS.find((k) => k.kind === s.kind)!.label}, ${s.end - s.start} min, ${s.gpusAllocated} GPUs allocated`}
                  </title>
                </rect>
              ))}
            </svg>
            <div className="thrash-axis">
              <span>07:00</span>
              <span>20:00</span>
            </div>
            <div className="legend thrash-legend">
              {KINDS.filter((k) => data.segments.some((s) => s.kind === k.kind)).map((k) => (
                <span key={k.kind}>
                  <i style={{ background: k.colour }} />
                  {k.label}
                </span>
              ))}
            </div>
            <p>{data.verdict}</p>
            <div className="thrash-curves">
              <figure>
                <figcaption>
                  Share of the day the borrower keeps, by minimum runtime 0 to 120 min (highest{" "}
                  {(Math.max(...data.sweep.map((p) => p.savedShare)) * 100).toFixed(0)}%)
                </figcaption>
                <Curve
                  points={data.sweep}
                  value={(p) => p.savedShare}
                  current={data.inputs.minRuntime}
                  label="Share of the day kept by the borrower against the minimum runtime"
                />
              </figure>
              <figure>
                <figcaption>
                  Owner wait per job, by minimum runtime 0 to 120 min (highest{" "}
                  {Math.max(...data.sweep.map((p) => p.ownerWaitMinutes))} min)
                </figcaption>
                <Curve
                  points={data.sweep}
                  value={(p) => p.ownerWaitMinutes}
                  current={data.inputs.minRuntime}
                  label="Owner wait per job against the minimum runtime"
                />
              </figure>
            </div>
            <p>{data.minRuntimeCaption}</p>
            <p>{data.graceCaption}</p>
            <p>{data.guarantee}</p>
          </div>
        </>
      )}
    </section>
  );
}
