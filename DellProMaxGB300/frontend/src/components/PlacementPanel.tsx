import { useEffect, useState } from "react";
import { fetchPlacement } from "../api";
import { useLevel } from "../level";
import type { DeskAnatomy, PlacementCase, PlacementResponse } from "../types";

// DCI-154: fill the HBM by bytes read per token. Every number is read from
// GET /api/placement; the reader picks a context length and where the KV
// cache lives, and the two memories' contents are drawn as stacked fills.

export const FILL = {
  dense: "#4f7cff",
  experts: "#7cc4ff",
  kv: "#ffd23f",
  free: "transparent",
};

function ctxLabel(t: number): string {
  return t === 0 ? "none" : `${t / 1000}k`;
}

type Seg = { key: keyof typeof FILL; gb: number };

function hbmSegs(c: PlacementCase): Seg[] {
  return [
    { key: "dense", gb: c.hbmDenseGb },
    { key: "experts", gb: c.expertsInHbmGb },
    { key: "kv", gb: c.hbmKvGb },
    { key: "free", gb: c.hbmFreeGb },
  ];
}

function lpddrSegs(c: PlacementCase, lpddrGb: number): Seg[] {
  return [
    { key: "experts", gb: c.lpddrExpertsGb },
    { key: "kv", gb: c.lpddrKvGb },
    { key: "free", gb: Math.max(0, lpddrGb - c.lpddrExpertsGb - c.lpddrKvGb) },
  ];
}

function Bar({ segs, total, title }: { segs: Seg[]; total: number; title: string }) {
  return (
    <div className="placement-bar" role="img" aria-label={`${title}: ${segs
      .filter((s) => s.gb > 0)
      .map((s) => `${s.key} ${s.gb} GB`)
      .join(", ")}`}>
      {segs.map((s) =>
        s.gb > 0 ? (
          <span
            key={s.key}
            className={`placement-seg seg-${s.key}`}
            style={{ width: `${(100 * s.gb) / total}%`, background: FILL[s.key] }}
          />
        ) : null,
      )}
    </div>
  );
}

// Stacked fills drawn into the HBM3e and LPDDR5X regions of the map, in the
// anatomy's own units (passed as DeskView's overlay).
export function PlacementFills({
  anatomy,
  c,
  lpddrGb,
  margin,
}: {
  anatomy: DeskAnatomy;
  c: PlacementCase;
  lpddrGb: number;
  margin: number;
}) {
  const hbm = anatomy.regions.find((r) => r.kind === "gpumemory");
  const lp = anatomy.regions.find((r) => r.kind === "cpumemory");
  const strip = (r: typeof hbm, segs: Seg[], total: number) => {
    if (!r) return null;
    const h = Math.min(2.4, r.h * 0.25);
    const y = r.y + margin + r.h - h - 0.6;
    let x = r.x + margin + 0.6;
    const w = r.w - 1.2;
    return (
      <g className="placement-fill" pointerEvents="none">
        <rect x={x} y={y} width={w} height={h} fill="none" stroke="#8494aa" strokeWidth={0.15} />
        {segs.map((s) => {
          const sw = (w * s.gb) / total;
          const el =
            s.gb > 0 && s.key !== "free" ? (
              <rect key={s.key} x={x} y={y} width={sw} height={h} fill={FILL[s.key]} />
            ) : null;
          x += sw;
          return el;
        })}
      </g>
    );
  };
  return (
    <>
      {strip(hbm, hbmSegs(c), c.hbmDenseGb + c.expertsInHbmGb + c.hbmKvGb + c.hbmFreeGb)}
      {strip(lp, lpddrSegs(c, lpddrGb), lpddrGb)}
    </>
  );
}

export function PlacementPanel({
  onShow,
}: {
  onShow: (c: PlacementCase | null, lpddrGb: number) => void;
}) {
  const level = useLevel();
  const [data, setData] = useState<PlacementResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [ctx, setCtx] = useState(128000);
  const [kvInHbm, setKvInHbm] = useState(true);
  const [onMap, setOnMap] = useState(false);
  useEffect(() => {
    fetchPlacement()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);
  const contexts = data ? Array.from(new Set(data.cases.map((c) => c.contextTokens))) : [];
  const cur = data?.cases.find((c) => c.contextTokens === ctx && c.kvInHbm === kvInHbm) ?? null;
  const other = data?.cases.find((c) => c.contextTokens === ctx && c.kvInHbm !== kvInHbm) ?? null;
  useEffect(() => {
    onShow(onMap ? cur : null, data?.lpddrGb ?? 496);
  }, [onMap, cur, data, onShow]);
  if (error) return <div className="an-panel mini">Placement unavailable: {error}</div>;
  if (!data || !cur || !other) return null;
  return (
    <div className="an-panel placement-panel">
      <h2>{data.title}</h2>
      <div className="placement-ctl">
        <label>
          context{" "}
          <select value={ctx} onChange={(e) => setCtx(Number(e.target.value))}>
            {contexts.map((t) => (
              <option key={t} value={t}>
                {ctxLabel(t)}
              </option>
            ))}
          </select>
        </label>
        <label>
          <input
            type="checkbox"
            checked={!kvInHbm}
            onChange={(e) => setKvInHbm(!e.target.checked)}
          />{" "}
          KV in LPDDR5X
        </label>
        <label>
          <input type="checkbox" checked={onMap} onChange={(e) => setOnMap(e.target.checked)} />{" "}
          draw on the map
        </label>
      </div>
      <div className="stat">
        <span>tokens per second</span>
        <span className="placement-rate">{cur.tokensPerSecond}</span>
      </div>
      <div className="stat">
        <span>with the KV cache in {kvInHbm ? "LPDDR5X" : "HBM3e"}</span>
        <span>{other.tokensPerSecond}</span>
      </div>
      <div className="stat">
        <span>KV cache</span>
        <span>{cur.kvCacheGb} GB</span>
      </div>
      <div className="stat">
        <span>read per token, HBM3e / LPDDR5X</span>
        <span>
          {cur.hbmReadGbPerToken} / {cur.lpddrReadGbPerToken} GB
        </span>
      </div>
      <div className="mini">HBM3e, {data.hbmGb} GB</div>
      <Bar segs={hbmSegs(cur)} total={data.hbmGb} title="HBM3e" />
      <div className="mini">LPDDR5X, {data.lpddrGb} GB</div>
      <Bar segs={lpddrSegs(cur, data.lpddrGb)} total={data.lpddrGb} title="LPDDR5X" />
      <div className="placement-key mini">
        <span><i style={{ background: FILL.dense }} /> dense layers</span>
        <span><i style={{ background: FILL.experts }} /> experts</span>
        <span><i style={{ background: FILL.kv }} /> KV cache</span>
        <span><i className="key-free" /> free</span>
      </div>
      <p className="mini">{data.summary}</p>
      <ul className="mini placement-estimates">
        {data.estimates.map((e) => (
          <li key={e}>{e}</li>
        ))}
      </ul>
    </div>
  );
}
