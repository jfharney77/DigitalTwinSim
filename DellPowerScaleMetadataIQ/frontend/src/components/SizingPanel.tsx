import { useEffect, useRef, useState } from "react";
import { fetchSizing } from "../api";
import { useLevel } from "../level";
import type { SizingInputs, SizingPlan } from "../types";

// The index sizing planner. Every number comes from backend/app/sizing.py;
// this file only formats. /#usecases/sizing scrolls here.

const num = (x: number) => x.toLocaleString("en-US");

// Decimal units, as the planner uses: 1 GB = 1e9 bytes.
function size(bytes: number): string {
  if (bytes >= 1e12)
    return `${(bytes / 1e12).toLocaleString("en-US", { maximumFractionDigits: 2 })} TB`;
  return `${num(Math.round(bytes / 1e9))} GB`;
}

interface SliderProps {
  label: string;
  shown: string;
  value: number;
  min: number;
  max: number;
  step: number;
  onChange: (v: number) => void;
}

function Slider({ label, shown, value, min, max, step, onChange }: SliderProps) {
  return (
    <label className="field">
      <span>
        {label}: <strong>{shown}</strong>
      </span>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        aria-valuetext={shown}
        onChange={(e) => onChange(Number(e.target.value))}
      />
    </label>
  );
}

export function SizingPanel() {
  const [result, setResult] = useState<SizingPlan | null>(null);
  // null until a control moves: the defaults are the backend's.
  const [inputs, setInputs] = useState<SizingInputs | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();
  const root = useRef<HTMLDivElement>(null);
  const wanted = useRef(window.location.hash === "#usecases/sizing");

  useEffect(() => {
    let stale = false;
    fetchSizing(inputs ?? undefined)
      .then((p) => {
        if (stale) return;
        setResult(p);
        setError(null);
      })
      .catch((e) => {
        if (!stale) setError(String(e));
      });
    return () => {
      stale = true;
    };
  }, [inputs, level]);

  // The rest of the page loads above this panel, so wait a beat before
  // bringing a deep-linked reader to it.
  const loaded = result !== null;
  useEffect(() => {
    if (!loaded || !wanted.current) return;
    const t = window.setTimeout(() => {
      wanted.current = false;
      root.current?.scrollIntoView({ block: "start" });
    }, 250);
    return () => window.clearTimeout(t);
  }, [loaded]);

  if (!result) {
    return error ? <div className="mini an-error">{error}</div> : null;
  }
  const values = inputs ?? result.inputs;
  const set = (patch: Partial<SizingInputs>) => setInputs({ ...values, ...patch });

  return (
    <div className="an-card uc-build sizing" ref={root}>
      <h3>Size the index</h3>
      <p className="uc-para">{result.intro}</p>
      {error && <div className="mini an-error">{error}</div>}

      <div className="sizing-controls">
        <Slider
          label="Documents"
          shown={num(values.documents)}
          value={values.documents}
          min={100_000_000}
          max={5_000_000_000}
          step={10_000_000}
          onChange={(documents) => set({ documents })}
        />
        <Slider
          label="Bytes per document"
          shown={num(values.bytesPerDocument)}
          value={values.bytesPerDocument}
          min={200}
          max={1500}
          step={50}
          onChange={(bytesPerDocument) => set({ bytesPerDocument })}
        />
        <Slider
          label="Target shard size"
          shown={`${values.targetShardGb} GB`}
          value={values.targetShardGb}
          min={10}
          max={50}
          step={5}
          onChange={(targetShardGb) => set({ targetShardGb })}
        />
        <Slider
          label="Disk headroom"
          shown={`${values.headroomPercent}% free`}
          value={values.headroomPercent}
          min={0}
          max={50}
          step={5}
          onChange={(headroomPercent) => set({ headroomPercent })}
        />
        <label className="field">
          <span>Replicas</span>
          <select
            value={values.replicas}
            onChange={(e) => set({ replicas: Number(e.target.value) })}
          >
            <option value={0}>0 (no second copy)</option>
            <option value={1}>1 (one second copy)</option>
          </select>
        </label>
        <button disabled={inputs === null} onClick={() => setInputs(null)}>
          Reset inputs
        </button>
      </div>

      <div className="sizing-results">
        <div className="stat">
          <span>Primary data</span>
          <span className="sizing-primary">{size(result.primaryBytes)}</span>
        </div>
        <div className="stat">
          <span>Total disk, with replicas and headroom</span>
          <span className="sizing-total">{size(result.totalDiskBytes)}</span>
        </div>
        <div className="stat">
          <span>Primary shards for the target size</span>
          <span className="sizing-shards">{num(result.primaryShards)}</span>
        </div>
        <div className="stat">
          <span>
            Primary shards to stay under {num(result.documentGuidePerShard)}{" "}
            documents each
          </span>
          <span>{num(result.shardsForDocumentGuide)}</span>
        </div>
        <div className="stat">
          <span>Fewest data nodes</span>
          <span>
            {result.dataNodesMin}, about {size(result.diskPerNodeBytes)} of disk
            each
          </span>
        </div>
        <div className="stat">
          <span>One shard only: share of the hard document limit</span>
          <span>{result.singleShardCapPercent}%</span>
        </div>
        <div className="stat">
          <span>Bytes per document that {size(result.paperDiskBytes)} would allow</span>
          <span>{result.paperDiskBytesPerDocument}</span>
        </div>
        <div className="stat">
          <span>First build again, if rebuilt from the clusters</span>
          <span>{num(result.rebuildMinutes)} minutes</span>
        </div>
      </div>

      <table aria-label="Documents and data per primary shard">
        <thead>
          <tr>
            <th>Shard count</th>
            <th>Shards</th>
            <th>Documents per shard</th>
            <th>Data per shard</th>
            <th>Against the limits</th>
          </tr>
        </thead>
        <tbody>
          {result.layouts.map((l) => (
            <tr key={l.label}>
              <td>{l.label}</td>
              <td>{num(l.shards)}</td>
              <td>{num(l.documentsPerShard)}</td>
              <td>{size(l.bytesPerShard)}</td>
              <td className="uc-why">
                {[
                  l.overTargetSize ? "over the target size" : null,
                  l.overDocumentGuide ? "over the document guide" : null,
                ]
                  .filter(Boolean)
                  .join(", ") || "within both"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <table aria-label="Range of bytes per document">
        <thead>
          <tr>
            <th>Bytes per document</th>
            <th>Primary data</th>
            <th>Total disk</th>
            <th>Shards for the target size</th>
          </tr>
        </thead>
        <tbody>
          {result.ranges.map((r) => (
            <tr key={r.bytesPerDocument}>
              <td>{num(r.bytesPerDocument)}</td>
              <td>{size(r.primaryBytes)}</td>
              <td>{size(r.totalDiskBytes)}</td>
              <td>{num(r.primaryShards)}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <p className="uc-para">{result.estimateNote}</p>
      <p className="uc-para">{result.guideNote}</p>
      <p className="uc-para">{result.capNote}</p>
      <p className="uc-para">{result.hostsNote}</p>
      <p className="uc-para">{result.rebuildNote}</p>

      <details>
        <summary>What the planner assumes</summary>
        <table>
          <thead>
            <tr>
              <th>Input</th>
              <th>Value</th>
              <th>Basis</th>
            </tr>
          </thead>
          <tbody>
            {result.assumptions.map((a) => (
              <tr key={a.name}>
                <td className="uc-part">{a.name}</td>
                <td>{a.value}</td>
                <td className="uc-why">{a.basis}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </div>
  );
}
