import { useState } from "react";
import type { WaveInfo } from "../types";
import { InfoDot } from "./InfoDot";
import { Leveled } from "./Leveled";

// DCI-024: one thin bar per SM, height = the MACs that SM is given, under
// data-parallel (today's round-robin tile mapping) or stream-K (the K loop
// cut across SMs). Dashed line: the even share, mac_total / S. Hollow bars:
// SMs with no work. Every number comes from summary.waves.

const PER_ROW = 64;

export function SmStrip({ waves }: { waves: WaveInfo }) {
  const [sk, setSk] = useState(false);
  const work = sk ? waves.smWorkMacsSk : waves.smWorkMacs;
  const all = [...waves.smWorkMacs, ...waves.smWorkMacsSk];
  const peak = Math.max(1, ...all);
  const total = waves.smWorkMacs.reduce((a, b) => a + b, 0);
  const even = total / Math.max(1, waves.sms);
  const rows = Math.ceil(work.length / PER_ROW);
  const W = 320;
  const rowH = 44;
  const barMax = 36;
  const perRow = Math.min(PER_ROW, work.length);
  const bw = W / Math.max(1, perRow);
  const H = rows * rowH + 4;
  const pct = Math.round(waves.waveEfficiency * 100);
  const makespan = sk ? waves.makespanSkCycles : waves.makespanDpCycles;
  return (
    <div className="an-panel sm-strip-panel">
      <span className="field-head">
        <h2 className="with-info">Work per SM</h2>
        <InfoDot title="work per SM">
          <Leveled
            novice={
              <>
                <p>
                  Each output tile is handed to one SM, the die's worker crews,
                  in turn. If the tiles do not share out evenly, some crews
                  finish early and wait while the busiest one finishes. Each bar
                  is one SM; its height is how much multiplying it is given. The
                  dashed line is what each would get if the work could be split
                  perfectly.
                </p>
                <p>
                  A bigger tile means fewer tiles. With fewer tiles than SMs,
                  some SMs get nothing at all and are drawn hollow. That is how a
                  bigger tile can make the multiply slower even though it fetches
                  less from memory.
                </p>
                <p>
                  <strong>Stream-K</strong> is another way to share out the
                  work: it cuts each tile's long sum into pieces so every SM gets
                  nearly the same amount. The cost is a little extra memory
                  traffic to add the pieces of a split tile back together.
                </p>
                <p>
                  The animation above shows one tile at a time; these numbers
                  assume every SM works at once.
                </p>
              </>
            }
            standard={
              <>
                <p>
                  Tiles round-robin onto SMs (tile index mod S), so the busiest
                  SM sets the compute time: makespan = its MACs ÷ the per-SM
                  rate. Wave efficiency is the even share ÷ the busiest SM's
                  share: 1 when the tiles split evenly, 1/S with one tile.
                  Occupancy does not help: two resident blocks on one SM share
                  its lanes.
                </p>
                <p>
                  Stream-K cuts the K loop into units and gives each SM an
                  almost equal run of them. A tile split across SMs costs a
                  fix-up: each partial sum goes to memory and back. The launch
                  uses whichever schedule is shorter. The animation draws one
                  tile at a time; these figures assume all SMs run at once.
                </p>
              </>
            }
            expert={
              <p>
                DP makespan = ⌈max_s Σ m·n·K ÷ (eff/S)⌉. Stream-K: K-step
                units, MAC-balanced contiguous runs, fix-up = max over split
                tiles ⌈partials·m·n·8 B ÷ B/cycle⌉. Best of the two is used in
                the waves-aware cycle estimates.
              </p>
            }
          />
        </InfoDot>
      </span>
      <div className="btnrow">
        <button
          className="sm-toggle"
          aria-pressed={sk}
          onClick={() => setSk((v) => !v)}
        >
          Stream-K
        </button>
        <span className="sm-view mini" aria-live="polite">
          {sk ? "showing stream-K" : "showing data-parallel"}
        </span>
      </div>
      <svg
        className="sm-strip"
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`${waves.sms} SMs, ${waves.tiles} tiles, ${waves.waves} wave${
          waves.waves === 1 ? "" : "s"
        }, ${waves.idleSms} idle under data-parallel. ${
          sk ? "Stream-K" : "Data-parallel"
        } makespan ${makespan} cycles.`}
      >
        {Array.from({ length: rows }, (_, r) => {
          const y0 = r * rowH + 4;
          const evenY = y0 + barMax - (even / peak) * barMax;
          return (
            <g key={r}>
              {work.slice(r * PER_ROW, (r + 1) * PER_ROW).map((v, i) => {
                const h = (v / peak) * barMax;
                return (
                  <rect
                    key={i}
                    className={`sm-bar${v === 0 ? " idle" : ""}`}
                    data-sm={r * PER_ROW + i}
                    data-macs={v}
                    x={i * bw + 0.5}
                    y={v === 0 ? y0 + barMax - 3 : y0 + barMax - h}
                    width={Math.max(0.6, bw - 1)}
                    height={v === 0 ? 3 : Math.max(1, h)}
                  />
                );
              })}
              <line
                className="sm-even"
                x1={0}
                x2={W}
                y1={evenY}
                y2={evenY}
              />
            </g>
          );
        })}
      </svg>
      <div className="stat">
        <span>tiles · waves</span>
        <span>
          {waves.tiles} · {waves.waves}
        </span>
      </div>
      <div className="stat">
        <span>idle SMs (data-parallel)</span>
        <span>{waves.idleSms}</span>
      </div>
      <div className="stat sm-eff" data-eff={waves.waveEfficiency}>
        <span>wave efficiency</span>
        <span>{pct}%</span>
      </div>
      <div className="stat">
        <span>makespan, data-parallel</span>
        <span>{waves.makespanDpCycles}</span>
      </div>
      <div className="stat">
        <span>makespan, stream-K</span>
        <span>
          {waves.makespanSkCycles}
          {waves.splitTiles > 0
            ? ` (${waves.splitTiles} split, +${waves.fixupCycles} fix-up)`
            : ""}
        </span>
      </div>
      <div className="stat">
        <span>even spread</span>
        <span>{waves.idealCycles}</span>
      </div>
      <div className="mini sm-caption">
        {`The launch uses ${
          waves.schedule === "stream_k" ? "stream-K" : "data-parallel"
        }. With it, serial cycles become ${waves.serialCyclesWaves} and double-buffered ${waves.pipelinedCyclesWaves}. The animation shows one tile at a time; these numbers assume every SM runs at once.`}
      </div>
    </div>
  );
}
