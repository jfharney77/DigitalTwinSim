// A second model beside the policy (TI-040): two ticks of the loop under
// three ways of scheduling it. Every bar and number comes from
// GET /api/sharing; this draws them and picks which row is shown.
import { useEffect, useRef, useState } from "react";
import { fetchSharing, fetchSharingAt } from "../api";
import { useLevel } from "../level";
import type { SharingResponse, SharingSchedule } from "../types";

const W = 1000;
const LEFT = 120;
const ROW = 22;

const us = (n: number) => n.toLocaleString("en-US");
const ms = (n: number) => `${us(n / 1000)} ms`;

function verdict(s: SharingSchedule, periodUs: number): string {
  if (s.id === "chunked") {
    if (s.runsDry) return "The action buffer runs dry at this h.";
    return (
      `${ms(s.freeGpuUs!)} of GPU time per 100 ms has no policy call on it, ` +
      `in gaps of up to ${ms(s.longestGapUs!)}. No action is missed.`
    );
  }
  const work = `${us(s.workUs)} µs of work in ${us(periodUs)} µs`;
  return s.missed
    ? `Missed by ${us(s.overUs)} µs: ${work}. The next tick is skipped.`
    : `Fits: ${work}. Deadlines missed: 0.`;
}

function Timeline({
  s,
  data,
}: {
  s: SharingSchedule;
  data: SharingResponse;
}) {
  const x = (t: number) => LEFT + (t / data.windowUs) * (W - LEFT - 4);
  const lanes = [
    { id: "policy", label: "policy loop", y: 4 },
    { id: "second", label: "second model", y: 4 + ROW + 4 },
  ] as const;
  const height = 4 + 2 * ROW + 4 + 20;
  return (
    <svg
      className="share-svg"
      viewBox={`0 0 ${W} ${height}`}
      role="img"
      aria-label={`Two ticks, ${s.setting}. ${verdict(s, data.periodUs)}`}
    >
      {lanes.map((lane) => (
        <g key={lane.id}>
          <text x={0} y={lane.y + ROW - 6} className="share-label">
            {lane.label}
          </text>
          <rect
            x={x(0)}
            y={lane.y}
            width={x(data.windowUs) - x(0)}
            height={ROW}
            className="share-track"
          />
          {s.blocks
            .filter((b) => b.lane === lane.id)
            .map((b) => (
              <rect
                key={b.startUs}
                x={x(b.startUs)}
                y={lane.y}
                // An overrun of a few µs is still drawn wide enough to see.
                width={Math.max(x(b.endUs) - x(b.startUs), b.late ? 6 : 1)}
                height={ROW}
                className={`share-bar k-${b.kind}${b.late ? " k-late" : ""}`}
              >
                <title>
                  {`${lane.label}, ${b.late ? "past the deadline" : b.kind}: ${us(b.startUs)} to ${us(b.endUs)} µs`}
                </title>
              </rect>
            ))}
        </g>
      ))}
      {[1, 2].map((tick) => {
        const at = x(tick * data.periodUs);
        return (
          <g key={tick}>
            <line
              x1={at}
              x2={at}
              y1={0}
              y2={height - 18}
              className="share-deadline"
            />
            <text x={at} y={height - 4} textAnchor="end" className="share-label">
              deadline {(tick * data.periodUs) / 1000} ms
            </text>
          </g>
        );
      })}
    </svg>
  );
}

function Choices({
  label,
  rows,
  current,
  name,
  onPick,
}: {
  label: string;
  rows: SharingSchedule[];
  current: SharingSchedule;
  name: (s: SharingSchedule) => string;
  onPick: (s: SharingSchedule) => void;
}) {
  return (
    <div className="btnrow share-choices" role="group" aria-label={label}>
      {rows.map((r) => (
        <button
          key={r.setting}
          className={r.setting === current.setting ? "primary" : ""}
          aria-pressed={r.setting === current.setting}
          onClick={() => onPick(r)}
        >
          {name(r)}
        </button>
      ))}
    </div>
  );
}

export function SharingPanel() {
  const [data, setData] = useState<SharingResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  // The picked rows, by position in the choice lists, or a typed kernel.
  const [share, setShare] = useState(2);
  const [h, setH] = useState(1);
  const [kernel, setKernel] = useState(2);
  const [typed, setTyped] = useState("");
  const [own, setOwn] = useState<SharingSchedule | null>(null);
  const [ownNote, setOwnNote] = useState<string | null>(null);
  const level = useLevel();
  const root = useRef<HTMLElement>(null);

  useEffect(() => {
    fetchSharing()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);

  // #sharing opens the loop page at this card. The cards above load at their
  // own pace, so it scrolls a second time once they have settled.
  const ready = data !== null;
  useEffect(() => {
    let again: number | undefined;
    const show = () => {
      if (window.location.hash !== "#sharing") return;
      const go = () => root.current?.scrollIntoView({ block: "start" });
      go();
      again = window.setTimeout(go, 600);
    };
    if (ready) show();
    window.addEventListener("hashchange", show);
    return () => {
      window.clearTimeout(again);
      window.removeEventListener("hashchange", show);
    };
  }, [ready]);

  const tryKernel = () => {
    const value = Number(typed);
    if (!typed.trim() || !Number.isFinite(value) || value < 0) {
      setOwnNote("Enter a length in milliseconds, for example 2.5.");
      return;
    }
    if (data && value * 1000 > data.maxKernelInputUs) {
      setOwnNote(`Enter at most ${data.maxKernelInputUs / 1000} ms.`);
      return;
    }
    fetchSharingAt(value)
      .then((r) => {
        setOwn(r.runToCompletion);
        setOwnNote(null);
      })
      .catch(() =>
        setOwnNote(
          "This copy could not work out that length. Pick one of the listed lengths.",
        ),
      );
  };

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;

  const slice = data.shareChoices[share];
  const blocked = own ?? data.kernelChoices[kernel];
  const gaps = data.horizonChoices[h];

  return (
    <section className="an-card sharing" ref={root}>
      <h2>A second model beside the policy</h2>
      <p>{data.intro}</p>
      <p className="mini">{data.assumption}</p>

      <h3>Time-slice</h3>
      <p>{data.timeSliceNote}</p>
      <Choices
        label="second model's share of the GPU"
        rows={data.shareChoices}
        current={slice}
        name={(r) => `${Number(r.setting.split(" ")[0]) / 10}%`}
        onPick={(r) => setShare(data.shareChoices.indexOf(r))}
      />
      <Timeline s={slice} data={data} />
      <p className={slice.missed ? "share-verdict cf-bad" : "share-verdict"}>
        {verdict(slice, data.periodUs)} The call takes {us(slice.callUs)} µs.
        The largest share that fits is {data.breakEvenSharePermille / 10}%.
      </p>

      <h3>Run to completion</h3>
      <p>{data.runToCompletionNote}</p>
      <Choices
        label="second model's kernel length"
        rows={data.kernelChoices}
        current={blocked}
        name={(r) => ms(r.waitUs)}
        onPick={(r) => {
          setOwn(null);
          setOwnNote(null);
          setKernel(data.kernelChoices.indexOf(r));
        }}
      />
      <div className="share-own">
        <label>
          Your own kernel estimate, ms{" "}
          <input
            type="number"
            min={0}
            max={data.maxKernelInputUs / 1000}
            step={0.1}
            value={typed}
            onChange={(e) => setTyped(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && tryKernel()}
          />
        </label>
        <button onClick={tryKernel}>Work it out</button>
      </div>
      {ownNote && <p className="mini an-error">{ownNote}</p>}
      <Timeline s={blocked} data={data} />
      <p className={blocked.missed ? "share-verdict cf-bad" : "share-verdict"}>
        {verdict(blocked, data.periodUs)} The longest kernel that cannot cause a
        miss is {ms(data.maxKernelUs)}.
      </p>

      <h3>Chunked</h3>
      <p>{data.chunkedNote}</p>
      <Choices
        label="execution horizon h"
        rows={data.horizonChoices}
        current={gaps}
        name={(r) => `h = ${r.horizon}`}
        onPick={(r) => setH(data.horizonChoices.indexOf(r))}
      />
      <Timeline s={gaps} data={data} />
      <p className="share-verdict">{verdict(gaps, data.periodUs)}</p>

      <h3>{data.partition.label}</h3>
      <p>{data.partition.text}</p>

      <p className="mini share-key">
        <span className="share-swatch k-call" /> policy call
        <span className="share-swatch k-stage" /> other stages of the tick
        <span className="share-swatch k-alone" /> second model alone
        <span className="share-swatch k-shared" /> second model during the call
        <span className="share-swatch k-late" /> past the deadline
      </p>
      <p className="mini">{data.limits}</p>
      <p className="mini">{data.scheduling}</p>
      <p className="mini chunk-sources">
        {data.sources.map((s) => (
          <a key={s.url} href={s.url} target="_blank" rel="noreferrer">
            {s.label}
          </a>
        ))}
      </p>
    </section>
  );
}
