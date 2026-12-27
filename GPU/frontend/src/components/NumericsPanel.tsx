import { useEffect, useState } from "react";
import { fetchNumerics, fetchNumericsStudy } from "../api";
import { cellNote, cellPath, firstWrongDepth, num, orderLabel, pct, pctShort } from "../numerics";
import type {
  AccDType,
  GpuProfile,
  NumericsParams,
  NumericsResponse,
  NumericsStudy,
  Workload,
} from "../types";

// DCI-388: what the accumulator's format does to C. Every figure comes from
// POST /api/numerics (app/numerics.py), which replays this trace's own
// additions with rounded arithmetic, except the one marked "formula", which
// is a worst-case bound. The longer sums are GET /api/numerics/study.
// Derivations: GPU/spec_34_accumulator_numerics.md.

const W = 290;
const H = 130;
const PAD = { l: 36, r: 8, t: 10, b: 20 };

let studyCache: Promise<NumericsStudy> | null = null;

function PathChart({
  path,
  acc,
  i,
  j,
  exactTo,
}: {
  path: { k: number; exact: number; rounded: number }[];
  acc: AccDType;
  i: number;
  j: number;
  exactTo: number;
}) {
  const last = path[path.length - 1];
  const kMax = Math.max(1, last.k);
  const top = Math.max(1, ...path.map((p) => Math.max(p.exact, Number.isFinite(p.rounded) ? p.rounded : 0)));
  const x = (k: number) => PAD.l + ((W - PAD.l - PAD.r) * k) / kMax;
  const y = (v: number) => H - PAD.b - ((H - PAD.t - PAD.b) * Math.min(v, top)) / top;
  const exact = path.map((p, n) => `${n ? "L" : "M"}${x(p.k).toFixed(1)},${y(p.exact).toFixed(1)}`).join(" ");
  // The accumulator holds its value until the next addition: a staircase.
  let stairs = "";
  path.forEach((p, n) => {
    if (!Number.isFinite(p.rounded)) return;
    stairs += n
      ? ` H${x(p.k).toFixed(1)} V${y(p.rounded).toFixed(1)}`
      : `M${x(p.k).toFixed(1)},${y(p.rounded).toFixed(1)}`;
  });
  const first = firstWrongDepth(path);
  const limitShown = exactTo < top;
  return (
    <svg
      className="thermal-strip num-strip"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label={`Running sum of C[${i}][${j}] over ${kMax} ranks: the exact sum ends at ${num(last.exact)}, the ${acc} accumulator at ${num(last.rounded)}. ${first === null ? "They never part." : `They part after rank ${first}.`}`}
    >
      <rect className="th-bg" x={0} y={0} width={W} height={H} rx={3} />
      {limitShown && (
        <>
          <line className="th-limit" x1={PAD.l} x2={W - PAD.r} y1={y(exactTo)} y2={y(exactTo)} />
          <text className="th-label" x={PAD.l + 4} y={y(exactTo) - 4} textAnchor="start">
            {`exact to ${num(exactTo)}`}
          </text>
        </>
      )}
      <path className="th-sink" d={exact} />
      <path className="th-die" d={stairs} />
      <text className="th-label" x={PAD.l - 4} y={y(top) + 4} textAnchor="end">
        {num(Math.round(top))}
      </text>
      <text className="th-label" x={PAD.l - 4} y={y(0) + 3} textAnchor="end">
        0
      </text>
      <text className="th-label" x={x(0)} y={H - 5} textAnchor="start">
        rank 0
      </text>
      <text className="th-label" x={x(kMax)} y={H - 5} textAnchor="end">
        {kMax}
      </text>
      <rect className="th-key-sink" x={PAD.l + 6} y={PAD.t + 2} width={8} height={3} />
      <text className="th-key" x={PAD.l + 18} y={PAD.t + 7}>
        exact
      </text>
      <rect className="th-key-die" x={PAD.l + 54} y={PAD.t + 2} width={8} height={3} />
      <text className="th-key" x={PAD.l + 66} y={PAD.t + 7}>
        {acc}
      </text>
    </svg>
  );
}

function StudyTable({ study }: { study: NumericsStudy }) {
  const at = (k: number) => study.positive.find((r) => r.k === k);
  const big = at(4096);
  const centred = study.centred.find((r) => r.k === 4096);
  const bound = study.bounds.find((r) => r.k === 1024);
  const stag = (acc: AccDType, from: number) =>
    study.stagnation.find((r) => r.acc === acc && r.fromValue === from);
  const s512 = stag("fp16", 512);
  const s1024 = stag("fp16", 1024);
  const drift = study.drift.find((r) => r.acc === "fp16" && r.k === 4096);
  const driftBf = study.drift.find((r) => r.acc === "bf16" && r.k === 4096);
  return (
    <div className="num-study" data-seed={study.seed} data-trials={study.trials}>
      <p className="mini">
        {`Sums of K products of two random values between 0 and 1, inputs rounded to bf16. Mean error as a share of the sum over ${study.trials} seeded trials (computed). These describe this data, not any GPU.`}
      </p>
      <table className="droop-table num-table">
        <thead>
          <tr>
            <th>K</th>
            <th>fp16</th>
            <th>bf16</th>
            <th>fp16, 16 a step</th>
            <th>fp16, √K blocks</th>
          </tr>
        </thead>
        <tbody>
          {study.positive.map((r) => (
            <tr key={r.k}>
              <td>{num(r.k)}</td>
              <td>{pctShort(r.fp16Running)}</td>
              <td>{pctShort(r.bf16Running)}</td>
              <td>{pctShort(r.fp16Chunk16Fp32)}</td>
              <td>{pctShort(r.fp16BlockedSqrt)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {big && (
        <p className="mini num-study-read">
          {`At K = 4,096 the running fp16 sum is ${pct(big.fp16Running)} off and the same sum in √K blocks ${pct(big.fp16BlockedSqrt)}. An fp32 accumulator is ${pct(big.fp32Running)} off, and split-K over 16 workers with an fp32 reduction ${pct(big.fp16Split16)}.`}
        </p>
      )}
      {s512 && s1024 && drift && driftBf && (
        <p className="mini">
          {`Why: the terms average 0.25. An fp16 sum between 512 and 1,024 moves in steps of ${s512.spacing}, so ${(100 * s512.lost).toFixed(1)}% of the terms vanish and it gains ${s512.mean.toFixed(3)} a term. Between 1,024 and 2,048 it gains ${s1024.mean.toFixed(3)}, and from 2,048 nothing. That model ends K = 4,096 at ${Math.round(drift.modelEnd)} against ${num(drift.exactMean)} for fp16 and at ${Math.round(driftBf.modelEnd)} for bf16.`}
        </p>
      )}
      {centred && (
        <p className="mini">
          {`With values centred on zero the sum does not grow, and the running fp16 sum at K = 4,096 is ${pct(centred.fp16Running)} off.`}
        </p>
      )}
      {bound && (
        <p className="mini">
          {`Worst case at K = 1,024 (formula): ${pct(bound.fp16Running)} for the running fp16 sum, ${pct(bound.fp16BlockedSqrt)} in √K blocks.`}
        </p>
      )}
    </div>
  );
}

export function NumericsPanel({
  profile,
  workload,
  unavailable,
  a,
  b,
  traceLength,
  cursor,
  initiallyOn,
  onResult,
}: {
  profile: GpuProfile;
  workload: Workload;
  unavailable: string | null; // why this run cannot be replayed, or null
  a: number[][];
  b: number[][];
  traceLength: number;
  cursor: number;
  initiallyOn: boolean;
  onResult: (r: NumericsResponse | null) => void;
}) {
  const [on, setOn] = useState(initiallyOn);
  const [params, setParams] = useState<NumericsParams>({
    accDtype: "bf16",
    chunkSum: false,
    splitK: 1,
  });
  const [data, setData] = useState<NumericsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [longer, setLonger] = useState(false);
  const [study, setStudy] = useState<NumericsStudy | null>(null);

  const key = JSON.stringify(workload);
  useEffect(() => {
    if (!on || unavailable) {
      setData(null);
      onResult(null);
      return;
    }
    let live = true;
    fetchNumerics(profile, workload, {
      ...params,
      splitK: Math.min(params.splitK, workload.K || workload.N),
    })
      .then((r) => {
        if (!live) return;
        setData(r);
        setError(null);
        onResult(r);
      })
      .catch((e) => {
        if (!live) return;
        setData(null);
        setError(String(e));
        onResult(null);
      });
    return () => {
      live = false;
    };
    // `key` stands for the workload's content; onResult is a state setter.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [on, unavailable, profile, key, params]);

  useEffect(() => {
    if (!longer || study) return;
    studyCache ??= fetchNumericsStudy();
    studyCache.then(setStudy).catch((e) => setError(String(e)));
  }, [longer, study]);

  const set = (patch: Partial<NumericsParams>) => setParams((p) => ({ ...p, ...patch }));
  const toggle = (
    <label className="num-open">
      <input
        type="checkbox"
        className="num-toggle"
        checked={on}
        onChange={(e) => setOn(e.target.checked)}
      />{" "}
      Round C the way the accumulator would
    </label>
  );
  const longerButton = (
    <button type="button" className="num-longer" onClick={() => setLonger((v) => !v)}>
      {longer ? "Hide longer sums" : "Show longer sums"}
    </button>
  );
  const studyBlock = longer && (study ? <StudyTable study={study} /> : <p className="mini">Computing…</p>);

  if (!on || unavailable || !data) {
    return (
      <div className="an-panel num-panel">
        <h2>Numerics</h2>
        {toggle}
        <p className="mini">
          {!on
            ? "The C panel shows exact sums whatever the dtype. Turn this on to see what a narrower accumulator would hold."
            : unavailable ?? error ?? "Replaying the additions…"}
        </p>
        {longerButton}
        {studyBlock}
      </div>
    );
  }

  const aligned = data.states === traceLength;
  const at = Math.min(cursor, data.states - 1);
  const stalledSoFar = aligned
    ? data.stalledAdds.slice(0, at + 1).reduce((s, v) => s + v, 0)
    : data.stalledAddsTotal;
  const shown = data.worstCell ?? { i: 0, j: 0, exact: data.cExact[0][0], rounded: data.cRounded[0][0], relErr: 0 };
  const fits = a.length === data.m && (b[0]?.length ?? 0) === data.n && (a[0]?.length ?? 0) === data.k;
  const path = fits ? cellPath(data, a, b, shown.i, shown.j) : null;
  const exact = data.wrongCellsFinal === 0;
  const smallest = data.stall.find((s) => s.what === "smallest");
  const scalar = data.maxStepRanks === 1;

  return (
    <div
      className="an-panel num-panel"
      data-wrong={data.wrongCellsFinal}
      data-cells={data.cells}
      data-order={data.order}
      data-digest={data.digest.slice(0, 12)}
    >
      <h2>Numerics</h2>
      {toggle}
      <div className="num-controls">
        <label>
          Accumulator
          <select
            className="num-acc"
            value={params.accDtype}
            onChange={(e) => set({ accDtype: e.target.value as AccDType })}
          >
            <option value="fp32">fp32</option>
            <option value="fp16">fp16</option>
            <option value="bf16">bf16</option>
          </select>
        </label>
        <label>
          Split-K
          <select
            className="num-split"
            value={params.splitK}
            onChange={(e) => set({ splitK: Number(e.target.value) })}
          >
            <option value={1}>off</option>
            {[2, 4, 8, 16].filter((w) => w <= data.k).map((w) => (
              <option key={w} value={w}>
                {w} workers
              </option>
            ))}
          </select>
        </label>
      </div>
      <label className="num-chunk-label">
        <input
          type="checkbox"
          className="num-chunk"
          checked={params.chunkSum}
          onChange={(e) => set({ chunkSum: e.target.checked })}
        />{" "}
        Sum each step&apos;s ranks first
      </label>
      <p className="mini num-bits">
        {`${data.accDtype} keeps ${Math.round(-Math.log2(data.bound.unitRoundoff))} significant bits; inputs are ${data.inputDtype}.`}
      </p>
      {params.chunkSum && scalar && (
        <p className="mini">
          A scalar step adds one rank, so there is nothing to sum first. Switch
          the execution path to tensor cores to see this change C.
        </p>
      )}
      <div className="stat num-wrong-now">
        <span>cells off the exact sum, now (computed)</span>
        <span>
          {aligned ? num(data.wrongCells[at]) : "—"} of {num(data.cells)}
        </span>
      </div>
      <div className="stat num-wrong-final">
        <span>at the end (computed)</span>
        <span>
          {num(data.wrongCellsFinal)} of {num(data.cells)}
        </span>
      </div>
      <div className="stat num-err">
        <span>largest error so far (computed)</span>
        <span>{pct(aligned ? data.maxRelErr[at] : data.worstRelErr)}</span>
      </div>
      <div className="stat num-bound">
        <span>worst case (formula)</span>
        <span>{pct(data.bound.value)}</span>
      </div>
      <div className="stat num-stalled">
        <span>additions that changed nothing, so far (computed)</span>
        <span>{num(stalledSoFar)}</span>
      </div>
      {path && <PathChart path={path} acc={data.accDtype} i={shown.i} j={shown.j} exactTo={data.integersExactTo} />}
      <p className="mini num-worst">
        {data.worstCell
          ? `Drawn: C[${shown.i}][${shown.j}], the cell furthest off at the end: ${cellNote(shown.exact, shown.rounded, data.accDtype)}, ${pct(shown.relErr)}.`
          : `Drawn: C[0][0]. No cell is off: the two lines are one.`}
      </p>
      {data.termsAreIntegers && (
        <p className="mini num-integers">
          {`The operands are whole numbers from 1 to 9, exact in every format here, so each partial sum is a whole number. ${data.accDtype} holds every whole number up to ${num(data.integersExactTo)}, and the largest cell is ${num(data.largestExact)}. ${
            data.largestExact <= data.integersExactTo
              ? "So this accumulator is exact at this size."
              : exact
                ? "No cell landed between two values this time."
                : "Past that, a sum is rounded to the nearest value the format has."
          }`}
          {smallest && !exact ? ` From ${num(smallest.fromValue)} up, adding ${num(smallest.term)} changes nothing.` : ""}
        </p>
      )}
      <p className="mini num-order">
        {`Order of additions: ${orderLabel(data.order, data.maxStepRanks)}. `}
        {data.order === "chunked"
          ? "A step never crosses a k-tile, so with this switch on a tile under 16 ranks shortens the steps and C changes with it."
          : "Tile size, double buffering and tile order decide which bytes move and when. They never reorder one cell's additions, so C stays the same: change the tile size and this fingerprint does not move."}
        {` Fingerprint of C: ${data.digest.slice(0, 8)}.`}
      </p>
      {params.chunkSum && (
        <p className="mini">
          Summing a step&apos;s ranks in fp32 first is a modelling switch. Whether a
          given GPU does it is not claimed here.
        </p>
      )}
      {data.split && (
        <p className="mini num-split-read">
          {`Split-K, ${data.split.workers} workers each keeping a ${data.accDtype} sum, added in fp32 (computed off the trace): ${num(data.split.wrongCells)} of ${num(data.cells)} cells off, largest error ${pct(data.split.maxRelErr)}.`}
        </p>
      )}
      {longerButton}
      {studyBlock}
    </div>
  );
}
