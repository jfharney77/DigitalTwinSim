import type { Durability, Explain, SimState } from "../types";

// The instruments column: live readouts with the capacity bar, rebuild
// progress, and the risk gauge, plus explain-mode cards that show the
// governing equation with live values substituted.

function fmtK(k: number): string {
  return k >= 100 ? k.toFixed(0) : k >= 10 ? k.toFixed(1) : k.toFixed(2);
}

// The durability figures are orders of magnitude, and are shown that way:
// one significant figure, in words once the number is large.
function oneSig(x: number): number {
  if (!(x > 0) || !isFinite(x)) return x;
  const mag = Math.pow(10, Math.floor(Math.log10(x)));
  return Math.round(x / mag) * mag;
}

export function fmtYears(y: number): string {
  if (!isFinite(y)) return "never";
  if (y < 1) return "under a year";
  const r = oneSig(y);
  if (r >= 1e9) return "over a billion years";
  if (r >= 1e6) return `about ${(r / 1e6).toLocaleString("en-US")} million years`;
  if (r >= 1e3) return `about ${(r / 1e3).toLocaleString("en-US")} thousand years`;
  return `about ${Number(r.toPrecision(1)).toLocaleString("en-US")} year${r === 1 ? "" : "s"}`;
}

export function fmtChance(p: number): string {
  if (p >= 0.995) return "almost certain";
  if (p >= 0.01) return `about ${Math.round(p * 100)}%`;
  if (p <= 0) return "none";
  const n = oneSig(1 / p);
  if (n >= 1e9) return "under 1 in a billion";
  return `1 in ${Number(n.toPrecision(1)).toLocaleString("en-US")}`;
}

function DurabilityRows({ d, info }: { d: Durability; info: React.ReactNode }) {
  const span = (lo: string, hi: string) => (lo === hi ? lo : `${lo} to ${hi}`);
  return (
    <div className="durability">
      <div className="stat">
        <span>time to data loss (model)</span>
        <span>{span(fmtYears(d.mttdlYears), fmtYears(d.mttdlYearsNoUre))}</span>
      </div>
      <div className="stat">
        <span>chance of loss in 1 year</span>
        <span>{span(fmtChance(d.pLoss1y), fmtChance(d.pLoss1yNoUre))}</span>
      </div>
      <div className="stat">
        <span>chance of loss in 5 years</span>
        <span>{span(fmtChance(d.pLoss5y), fmtChance(d.pLoss5yNoUre))}</span>
      </div>
      {info}
      <div className="mini">
        Most likely way to lose data: {d.dominantText}. The first figure in
        each row takes the drive datasheet's unreadable-sector ceiling (1
        sector per {d.bitsPerError.toExponential(0).replace("e+", " × 10^").replace(/^1 × /, "")} bits)
        as the real rate, which is pessimistic. The second ignores
        unreadable sectors, which is optimistic. If drives are{" "}
        {d.correlatedFactor}× likelier to fail while the group rebuilds, the
        first figure becomes {fmtYears(d.mttdlYearsCorrelated)}. Inputs:{" "}
        {d.afrPct}% of drives fail a year, and redundancy is back{" "}
        {d.repairHours.toFixed(0)} h after a failure
        {d.waitsForDrive ? ", which includes the wait for a replacement because this build has no hot spare" : ""}.
        This is the model's illustration, not a Dell durability figure.
      </div>
      {d.alternatives.length > 1 && (
        <>
          <div className="mini durability-alt-head">
            The same {d.members} drives at each RAID level:
          </div>
          {d.alternatives.map((o) => (
            <div className="stat" key={o.raidLevel}>
              <span>
                RAID {o.raidLevel} · {o.usableTb} TB usable
                {o.raidLevel === d.raidLevel ? " (this build)" : ""}
              </span>
              <span>{span(fmtYears(o.mttdlYears), fmtYears(o.mttdlYearsNoUre))}</span>
            </div>
          ))}
        </>
      )}
    </div>
  );
}

function substituted(id: string, s: SimState, d?: Durability | null): string {
  switch (id) {
    case "durability":
      return d
        ? `${d.members} members, ${d.afrPct}% a year, ${d.repairHours.toFixed(0)} h to repair, ${(d.pUrePerRebuild * 100).toFixed(d.pUrePerRebuild < 0.1 ? 1 : 0)}% chance an unprotected rebuild of ${d.drivesRead} drive${d.drivesRead === 1 ? "" : "s"} meets an unreadable sector`
        : "no figure for this group";
    case "write-penalty":
      return `${fmtK(s.backendDiskKiops)}k disk = ${fmtK(s.servedReadKiops)}k × ${s.readCost} + ${fmtK(s.servedWriteKiops)}k × ${s.writePenalty}`;
    case "usable-capacity":
      return `${s.rawTb} TB raw = ${s.usableTb} usable + ${s.overheadTb} protection + ${s.spareTb} spare`;
    case "rebuild-time":
      return s.rebuilding
        ? `${s.rebuildHoursRemaining.toFixed(1)} h remaining at ${s.rebuildPct.toFixed(1)}% done`
        : "no rebuild running";
    case "risk-index":
      return s.degraded
        ? `index ${s.riskIndex.toFixed(0)} with ${s.drivesFailed} member(s) out${s.rebuilding ? `, ${s.rebuildHoursRemaining.toFixed(1)} h left on the running rebuild` : ", no rebuild running"}`
        : s.online ? "0: no member out" : "array offline";
    case "latency-knee":
      return `${s.latencyMs.toFixed(2)} ms at ${s.diskUtilPct.toFixed(0)}% busy`;
    default:
      return "";
  }
}

function Bar({
  segments,
  total,
}: {
  segments: { label: string; tb: number; color: string }[];
  total: number;
}) {
  return (
    <div>
      <div className="margin-bar" style={{ height: 12 }}>
        {segments.map((seg) => (
          <div
            key={seg.label}
            className="margin-fill"
            style={{
              display: "inline-block",
              width: `${(seg.tb / total) * 100}%`,
              height: "100%",
              background: seg.color,
            }}
            title={`${seg.label}: ${seg.tb} TB`}
          />
        ))}
      </div>
      <div className="mini">
        {segments.map((seg) => (
          <span key={seg.label} style={{ marginRight: 8 }}>
            <span style={{ color: seg.color }}>■</span> {seg.label} {seg.tb} TB
          </span>
        ))}
      </div>
    </div>
  );
}

export function Instruments({
  state,
  explains,
  explainOn,
  controllersConfigured,
  durability,
}: {
  state: SimState | null;
  explains: Explain[];
  explainOn: boolean;
  // The build's controller count, so a lost canister reads as degraded
  // here and in the header — losing redundancy is not a normal state.
  controllersConfigured: number;
  // The durability model's answer for the build (not per tick).
  durability?: Durability | null;
}) {
  const s = state;
  const ex = (id: string) => explains.find((e) => e.id === id);

  const Info = ({ id }: { id: string }) => {
    const e = ex(id);
    if (!explainOn || !e || !s) return null;
    return (
      <div className="mini explain-card">
        <div className="explain-eq">{e.equation}</div>
        <div className="explain-live">{substituted(id, s, durability)}</div>
        <div>{e.explanation}</div>
        <div className="explain-chain">{e.inputs.join(" → ")}</div>
      </div>
    );
  };

  const risk = s?.riskIndex ?? 0;

  return (
    <div className="an-panel">
      <h2>Instruments</h2>
      {s && !s.online && (
        <div className="mini rule-error">■ ARRAY OFFLINE — see the event log</div>
      )}
      {s && s.online && s.controllersAlive < controllersConfigured && (
        <div className="mini rule-warning">
          △ DEGRADED — one controller down; the survivor owns every volume and
          write cache is write-through
        </div>
      )}
      {s?.degraded && s.online && (
        <div className="mini rule-warning">
          △ DEGRADED — {s.drivesFailed} member(s) out
          {s.rebuilding ? `, rebuild ${s.rebuildPct.toFixed(1)}%` : ", no rebuild running"}
        </div>
      )}
      <div className="stat">
        <span>served IOPS</span>
        <span>{s ? `${fmtK(s.servedKiops)}k (${fmtK(s.offeredKiops)}k asked)` : "—"}</span>
      </div>
      <div className="stat">
        <span>read / write</span>
        <span>{s ? `${fmtK(s.servedReadKiops)}k / ${fmtK(s.servedWriteKiops)}k` : "—"}</span>
      </div>
      <div className="stat">
        <span>backend disk I/O</span>
        <span>{s ? `${fmtK(s.backendDiskKiops)}k (write ×${s.writePenalty})` : "—"}</span>
      </div>
      <Info id="write-penalty" />
      <div className="stat">
        <span>latency</span>
        <span>{s ? `${s.latencyMs.toFixed(2)} ms${s.saturated ? " · saturated" : ""}` : "—"}</span>
      </div>
      <Info id="latency-knee" />
      <div className="stat"><span>throughput</span><span>{s ? `${s.throughputMbps.toFixed(0)} MB/s` : "—"}</span></div>
      <div className="stat"><span>disk busy</span><span>{s ? `${s.diskUtilPct.toFixed(0)}%` : "—"}</span></div>
      <div className="stat">
        <span>controllers · drives · spares</span>
        <span>{s ? `${s.controllersAlive} · ${s.drivesServing} · ${s.sparesLeft}` : "—"}</span>
      </div>
      {s && (
        <>
          <div className="stat">
            <span>capacity</span>
            <span>{s.online ? `${s.usableTb} TB usable` : `offline · 0 of ${s.usableTb} TB reachable`}</span>
          </div>
          <Bar
            total={s.rawTb}
            segments={[
              { label: "usable", tb: s.usableTb, color: "#2596be" },
              { label: "protection", tb: s.overheadTb, color: "#e8c33d" },
              {
                // The ledger is the build's: a claimed spare is still the
                // spare drive's terabytes, now working as a rebuild target.
                label: s.spareTb > 0 && s.sparesLeft === 0 ? "spare (in use)" : "spare",
                tb: s.spareTb,
                color: "#3a4a5e",
              },
            ]}
          />
          <Info id="usable-capacity" />
        </>
      )}
      {s?.rebuilding && (
        <div className="stat">
          <span>rebuild</span>
          <span>
            {s.rebuildPct.toFixed(1)}% · {s.rebuildHoursRemaining.toFixed(1)} h left
          </span>
        </div>
      )}
      <Info id="rebuild-time" />
      <div className="stat">
        <span>exposure index</span>
        <span style={{ color: risk > 60 ? "var(--dell-error)" : risk > 20 ? "var(--dell-warning)" : undefined }}>
          {s ? `${risk.toFixed(0)} / 100` : "—"}
        </span>
      </div>
      <div className="margin-bar" title="exposure index — how exposed the array is to one more failure, and for how long (unitless, illustrative)">
        <div
          className="margin-fill"
          style={{
            width: `${risk}%`,
            background: risk > 60 ? "#c8281e" : risk > 20 ? "#e8c33d" : "#2596be",
          }}
        />
      </div>
      <Info id="risk-index" />
      {durability && (
        <DurabilityRows d={durability} info={<Info id="durability" />} />
      )}
      <div className="mini" style={{ marginTop: 6 }}>
        The exposure figure is a unitless index, not a probability, and it prices the next failure — whichever number that is. Values wear the ~ of a simplified model: drive constants are
        estimates (see the footnote), and the point is the relationships —
        watch one host write become {s?.writePenalty ?? "N"} disk writes.
      </div>
    </div>
  );
}
