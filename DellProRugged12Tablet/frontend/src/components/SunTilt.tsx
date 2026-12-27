import { useEffect, useRef, useState } from "react";
import { fetchSun } from "../api";
import { useLevel } from "../level";
import type { SunReading, SunResponse } from "../types";

// A side view of the tablet under parallel rays. The rays stay put and the
// tablet turns, so the number that hit the face falls as the cosine does.
// Every watt, nit and degree comes from /api/sun; only the drawing is here.

const PIVOT = { x: 190, y: 215 };
const HALF = 110; // half the tablet's drawn length
const ARC = 140;
const PX_PER_W = 1.2;
const STEP = 5;
const SUNS = [
  { direct: 1000, label: "Clear sun, 1,000 W/m²" },
  { direct: 500, label: "Weaker sun, 500 W/m²" },
];

const rad = (deg: number) => (deg * Math.PI) / 180;
// A point `r` from the pivot, `deg` degrees clockwise from straight up.
const at = (deg: number, r: number) => ({
  x: PIVOT.x + r * Math.sin(rad(deg)),
  y: PIVOT.y - r * Math.cos(rad(deg)),
});

function Flow({ x, watts, name, kind }: { x: number; watts: number; name: string; kind: string }) {
  const w = watts * PX_PER_W;
  return (
    <g>
      <text x={x} y={62} textAnchor="middle">
        {name}
      </text>
      <text x={x} y={79} textAnchor="middle">
        {watts.toFixed(1)} W
      </text>
      <g className={`sun-flow-${kind}`}>
        <rect x={x - w / 2} y={92} width={w} height={118} stroke="none" />
        <polygon points={`${x - w / 2 - 7},210 ${x + w / 2 + 7},210 ${x},232`} stroke="none" />
      </g>
    </g>
  );
}

function Drawing({
  data,
  reading,
  onAngle,
}: {
  data: SunResponse;
  reading: SunReading;
  onAngle: (deg: number) => void;
}) {
  const svg = useRef<SVGSVGElement>(null);
  const dragging = useRef(false);
  const a = reading.angleDeg;
  const release = data.releaseAngleDeg;

  const drag = (e: React.PointerEvent) => {
    const m = svg.current?.getScreenCTM();
    if (!m) return;
    const p = new DOMPoint(e.clientX, e.clientY).matrixTransform(m.inverse());
    onAngle((Math.atan2(p.x - PIVOT.x, PIVOT.y - p.y) * 180) / Math.PI);
  };

  const rays = [];
  for (let dx = -HALF + 11; dx < HALF; dx += 22) {
    const hit = Math.abs(dx) <= HALF * Math.cos(rad(a));
    rays.push(
      <line
        key={dx}
        className={hit ? "sun-ray" : "sun-ray missed"}
        x1={PIVOT.x + dx}
        x2={PIVOT.x + dx}
        y1={28}
        y2={hit ? PIVOT.y + dx * Math.tan(rad(a)) - 6 : 325}
      />,
    );
  }

  const arcStart = at(0, ARC);
  const arcEnd = at(80, ARC);
  const tip = at(a, ARC);
  const dir = { x: HALF * Math.cos(rad(a)), y: HALF * Math.sin(rad(a)) };

  return (
    <svg
      ref={svg}
      className="sun-svg"
      viewBox="0 0 640 335"
      role="img"
      aria-label={`Side view: the tablet's face is ${a.toFixed(0)} degrees off the sun. Sun ${reading.solarW.toFixed(1)} watts, processor ${reading.cpuW.toFixed(1)} watts, screen ${reading.backlightW.toFixed(1)} watts.`}
      onPointerDown={(e) => {
        dragging.current = true;
        e.currentTarget.setPointerCapture(e.pointerId);
        drag(e);
      }}
      onPointerMove={(e) => dragging.current && drag(e)}
      onPointerUp={() => (dragging.current = false)}
      onPointerCancel={() => (dragging.current = false)}
    >
      <text x={PIVOT.x} y={18} textAnchor="middle">
        sunlight
      </text>
      {rays}
      <path
        className="sun-guide"
        d={`M ${arcStart.x} ${arcStart.y} A ${ARC} ${ARC} 0 0 1 ${arcEnd.x} ${arcEnd.y}`}
      />
      {release !== null && release > 0 && release <= 80 && (
        <g>
          <line
            className="sun-release"
            x1={at(release, ARC - 9).x}
            y1={at(release, ARC - 9).y}
            x2={at(release, ARC + 9).x}
            y2={at(release, ARC + 9).y}
          />
          <text x={at(release, ARC + 14).x} y={at(release, ARC + 14).y}>
            releases {release.toFixed(0)}°
          </text>
        </g>
      )}
      <line className="sun-tablet" x1={PIVOT.x - dir.x} y1={PIVOT.y - dir.y} x2={PIVOT.x + dir.x} y2={PIVOT.y + dir.y} />
      <line className="sun-guide" x1={PIVOT.x} y1={PIVOT.y} x2={tip.x} y2={tip.y} />
      <circle className="sun-handle" cx={tip.x} cy={tip.y} r={9} />
      <text className="sun-muted" x={16} y={326}>
        drag to tilt
      </text>

      <text x={535} y={32} textAnchor="middle">
        Heat into the shell
      </text>
      <Flow x={458} watts={reading.solarW} name="sun" kind="sun" />
      <Flow x={540} watts={reading.cpuW} name="processor" kind="cpu" />
      <Flow x={610} watts={reading.backlightW} name="screen" kind="screen" />
      <text x={535} y={256} textAnchor="middle">
        shell {reading.shellC.toFixed(1)} °C
      </text>
      <text className="sun-muted" x={535} y={275} textAnchor="middle">
        limit {data.skinLimitC} °C
      </text>
    </svg>
  );
}

export function SunTilt({ policy }: { policy: string }) {
  const level = useLevel();
  const [direct, setDirect] = useState(1000);
  const [data, setData] = useState<SunResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  // null means "as the trace holds it".
  const [angle, setAngle] = useState<number | null>(null);

  useEffect(() => {
    let stale = false;
    fetchSun(policy, direct)
      .then((d) => !stale && (setData(d), setError(null)))
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
  }, [policy, direct, level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;

  const max = data.sweep.length - 1;
  const held = Math.round(data.asHeldAngleDeg ?? 0);
  const current = Math.min(max, Math.max(0, Math.round(angle ?? held)));
  const reading = data.sweep[current];
  const turn = (deg: number) => setAngle(Math.min(max, Math.max(0, Math.round(deg))));
  const release = data.releaseAngleDeg;
  const zone =
    reading.limit === "over-limit" ? data.zones.over : reading.limit === "none" ? data.zones.free : data.zones.skin;

  return (
    <section className="sun-tilt" aria-label="Turn it out of the sun">
      <h3>Turn it out of the sun</h3>
      <p>{data.summary}</p>
      <div className="sun-row">
        {SUNS.map((s) => (
          <button
            key={s.direct}
            aria-pressed={direct === s.direct}
            onClick={() => {
              setDirect(s.direct);
              setAngle(null);
            }}
          >
            {s.label}
          </button>
        ))}
      </div>
      <Drawing data={data} reading={reading} onAngle={turn} />
      <div className="sun-slider">
        <input
          type="range"
          min={0}
          max={max}
          step={1}
          value={current}
          aria-label="Degrees between the screen and the sun"
          aria-valuetext={`${current} degrees`}
          onChange={(e) => turn(Number(e.target.value))}
          onKeyDown={(e) => {
            const delta =
              e.key === "ArrowRight" || e.key === "ArrowUp"
                ? STEP
                : e.key === "ArrowLeft" || e.key === "ArrowDown"
                  ? -STEP
                  : 0;
            if (!delta) return;
            e.preventDefault();
            turn(current + delta);
          }}
        />
        {release !== null && release > 0 && release <= max && (
          <span className="sun-tick" style={{ left: `calc(8px + (100% - 16px) * ${release / max})` }}>
            {release.toFixed(0)}°
          </span>
        )}
      </div>
      <div className="sun-row">
        <button onClick={() => turn(current - STEP)}>Tilt 5° toward the sun</button>
        <button onClick={() => turn(current + STEP)}>Tilt 5° away</button>
        <button onClick={() => setAngle(null)}>As the trace holds it</button>
      </div>
      <p className="sun-readout" aria-live="polite">
        {current}° off the sun: {Math.round(reading.irradianceWm2)} W/m² on the face, processor{" "}
        {reading.cpuW.toFixed(1)} W, screen {Math.round(reading.nitsGiven)} nits (contrast{" "}
        {reading.acr.toFixed(2)}), shell {reading.shellC.toFixed(1)} °C.{" "}
        <span className={reading.overLimit ? "sun-over" : undefined}>{zone}</span>
      </p>
      <p className="sun-note">{data.note}</p>
    </section>
  );
}
