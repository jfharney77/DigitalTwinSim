import { Gauge } from "./Gauge";
import type { BufferReport, Explain, SimState } from "../types";

function fmtG(g: number): string {
  return g >= 1000 ? `${(g / 1000).toFixed(1)} Tb/s` : `${g.toFixed(0)} Gb/s`;
}

function substituted(id: string, s: SimState): string {
  switch (id) {
    case "placement":
      return s.job
        ? `busiest leaf: ${Math.max(...s.job.leafEndpoints)} of ${s.job.endpoints} endpoints, remote share ${s.job.remoteSharePct.toFixed(0)}% → ${Math.max(...s.job.leafUplinkGbps).toFixed(0)} Gb/s up, ${s.job.busiestUplinkPct.toFixed(0)}% of its uplinks`
        : "";
    case "oversub":
      return `${s.oversubRatio.toFixed(2)} : 1`;
    case "queue-delay":
      return `${s.latencyUs.toFixed(1)} µs at worst link ${s.worstLinkPct.toFixed(0)}%`;
    case "ecmp":
      return s.ecmp
        ? `F = ${s.ecmp.flowsPerGroup}, S = ${s.ecmp.linksPerGroup}, ${s.ecmp.groups} groups: E[max] ${s.ecmp.worstLinkFlows.toFixed(2)} ÷ ${s.ecmp.fairFlows.toFixed(2)} → worst ${s.worstLinkPct.toFixed(0)}% vs mean ${s.meanLinkPct.toFixed(0)}%`
        : `worst ${s.worstLinkPct.toFixed(0)}% vs mean ${s.meanLinkPct.toFixed(0)}%`;
    case "polarization": {
      const e = s.ecmp;
      if (!e || !e.lagMembers) return "no LAG on this build";
      const spines = e.linksPerGroup / e.lagMembers;
      return `S = ${spines}, m = ${e.lagMembers}: gcd ${e.polarizationGcd} up, ${e.downlinkPolarizationGcd} down → ${e.effectiveLinksPerGroup} and ${e.downlinkEffectiveLinksPerGroup} of ${e.linksPerGroup} wires reached; E[max] ${e.worstLinkFlows.toFixed(2)} vs fair ${e.fairFlows.toFixed(2)}`;
    }
    case "lossless":
      return `drops ${s.droppedPps.toFixed(0)} pps · pauses ${s.pauseEventsS.toFixed(0)}/s · stalls ${s.stallUsPerS.toFixed(0)} µs/s`;
    case "gray-failure":
      return s.linkHealth
        ? `margin ${s.linkHealth.marginDb.toFixed(2)} dB · affected flows −${s.affectedFlowPenaltyPct.toFixed(1)}% · fabric −${s.goodputPenaltyPct.toFixed(1)}%`
        : "no gray link in this run";
    case "dcqcn":
      return s.pfc
        ? `PFC after ${s.pfc.sendersUntilPause ?? "more than " + s.pfc.maxSenders} senders · XOFF ${(s.pfc.xoffKb / 1000).toFixed(2)} MB`
        : "";
    case "optics-power":
      return `${s.opticsPowerW.toFixed(0)} W optics vs ${s.asicPowerW.toFixed(0)} W ASIC`;
    default:
      return "";
  }
}

export function Instruments({
  state,
  explains,
  explainOn,
  product,
  baselineFctMs = null,
  buffer = null,
  bufferAlpha = null,
}: {
  state: SimState | null;
  explains: Explain[];
  explainOn: boolean;
  product: string;
  /** FCT on the step before the gray failure began, if this run has one. */
  baselineFctMs?: number | null;
  /** DCI-139: both buffer policies for this build, and the alpha selected. */
  buffer?: BufferReport | null;
  bufferAlpha?: number | null;
}) {
  const s = state;
  const dynamicRow = buffer
    ? buffer.dynamic.find((r) => r.alpha === (bufferAlpha ?? buffer.defaultAlpha)) ?? null
    : null;
  const count = (n: number | null, max: number) => (n === null ? `none up to ${max}` : `${n}`);
  const ex = (id: string) => explains.find((e) => e.id === id);

  const Info = ({ id }: { id: string }) => {
    const e = ex(id);
    if (!explainOn || !e || !s) return null;
    return (
      <div className="mini explain-card">
        <div className="explain-eq">{e.equation}</div>
        <div className="explain-live">{substituted(id, s)}</div>
        <div>{e.explanation}</div>
        <div className="explain-chain">{e.inputs.join(" → ")}</div>
      </div>
    );
  };

  return (
    <div className="an-panel">
      <h2>Instruments</h2>
      {s && (
        <div className="gauge-row">
          <Gauge label="worst link" unit="%" value={s.worstLinkPct} min={0} max={150}
            bands={[{ to: 70, color: "#7fbf5a" }, { to: 90, color: "#e8c33d" }, { to: 150, color: "#c8281e" }]}
            ticks={[90, 100]} format={(v) => `${v.toFixed(0)}%`} />
          <Gauge label="delivered" unit="%" min={0} max={100}
            value={s.demandedGbps > 0 ? (100 * s.deliveredGbps) / s.demandedGbps : 100}
            bands={[{ to: 90, color: "#c8281e" }, { to: 99, color: "#e8c33d" }, { to: 100, color: "#7fbf5a" }]}
            ticks={[]} format={(v) => `${v.toFixed(0)}%`} />
        </div>
      )}
      {s && (
        <div className={`mini ${s.statusAllGreen ? "rule-ok" : "rule-error"}`}>
          {s.statusAllGreen ? "● ALL GREEN (says the fabric)" : "■ FAULT VISIBLE"}
          {s.goodputPenaltyPct > 0 && s.statusAllGreen && (
            <span> — and yet useful traffic is down {s.goodputPenaltyPct.toFixed(1)}% fabric-wide</span>
          )}
        </div>
      )}
      <div className="stat"><span>delivered / demand</span><span>{s ? `${fmtG(s.deliveredGbps)} / ${fmtG(s.demandedGbps)}` : "—"}</span></div>
      <div className="stat">
        <span>worst link</span>
        <span className={s && s.worstLinkPct > 90 ? "fan-overhead" : undefined}>
          {s ? `${s.worstLinkPct.toFixed(0)}%` : "—"}
        </span>
      </div>
      <div className="stat"><span>mean link</span><span>{s ? `${s.meanLinkPct.toFixed(0)}%` : "—"}</span></div>
      {s && s.job && (
        <div className="job-readout">
          <div className="stat">
            <span>job</span>
            <span>
              {s.job.endpoints} endpoints {s.job.placement}, on{" "}
              {s.job.leafEndpoints.filter((n) => n > 0).length} of {s.job.leafEndpoints.length} leaves
            </span>
          </div>
          <div className="stat">
            <span title="Offered by the leaf that sends the most up, before hash imbalance">busiest leaf sends up</span>
            <span>
              {Math.max(...s.job.leafUplinkGbps).toFixed(0)} Gb/s ·{" "}
              {s.job.busiestUplinkPct.toFixed(0)}% of its uplinks
            </span>
          </div>
          <div className="stat">
            <span>crossing the spine</span>
            <span>{s.job.crossingGbps.toFixed(0)} of {s.demandedGbps.toFixed(0)} Gb/s</span>
          </div>
          <Info id="placement" />
        </div>
      )}
      <Info id="ecmp" />
      <div className="stat"><span>oversubscription</span><span>{s ? `${s.oversubRatio.toFixed(2)}:1` : "—"}</span></div>
      <Info id="oversub" />
      <div className="stat"><span>latency</span><span>{s ? `${s.latencyUs.toFixed(1)} µs` : "—"}</span></div>
      <div className="stat">
        <span title="Flow completion time: how long one 64 MB transfer takes">FCT (64 MB)</span>
        <span>
          {s ? `${s.fctMs.toFixed(2)} ms` : "—"}
          {s && baselineFctMs !== null && s.goodputPenaltyPct > 0 && (
            <span className="mini"> (was {baselineFctMs.toFixed(2)} ms)</span>
          )}
        </span>
      </div>
      <Info id="queue-delay" />
      {s && s.ecmp && (
        <div className="stat ecmp-readout">
          <span title="Static ECMP: flows hashed onto equal-cost links, worst link in the fabric">hash collisions</span>
          <span>
            {s.ecmp.flowsPerGroup} flows on {s.ecmp.linksPerGroup} {s.ecmp.lagMembers ? "wires" : "links"}: worst{" "}
            {s.ecmp.worstLinkFlows.toFixed(1)} vs fair {s.ecmp.fairFlows.toFixed(1)}
            {s.ecmp.adaptive ? ` · adaptive leaves +${(100 * s.ecmp.imbalance).toFixed(1)}%` : ` · +${(100 * s.ecmp.imbalanceStatic).toFixed(0)}%`}
          </span>
        </div>
      )}
      {s && s.ecmp && s.ecmp.lagMembers != null && (
        <div className="lag-block">
          <div
            className="stat lag-readout"
            data-gcd={s.ecmp.polarizationGcd ?? 1}
            data-used={s.ecmp.wiresUsedFraction ?? 1}
          >
            <span title="Each spine link is a LAG; how many of a leaf's wires its hash can put a flow on">
              LAG wires reached
            </span>
            <span>
              {s.ecmp.adaptive
                ? `all ${s.ecmp.linksPerGroup}, placed by load`
                : `${s.ecmp.effectiveLinksPerGroup} of ${s.ecmp.linksPerGroup} up · ${s.ecmp.downlinkEffectiveLinksPerGroup} of ${s.ecmp.linksPerGroup} down`}
              {s.ecmp.approximate ? " (at most; depends on the seed)" : ""}
            </span>
          </div>
          <Info id="polarization" />
        </div>
      )}
      {s && s.affectedFlowPenaltyPct > 0 && (
        <div className="stat"><span>affected flows (useful traffic)</span><span>−{s.affectedFlowPenaltyPct.toFixed(1)}%</span></div>
      )}
      {s && s.linkHealth && <Info id="gray-failure" />}
      <div className="stat"><span>drops (switch-reported)</span><span>{s ? `${s.droppedPps.toFixed(0)} pps` : "—"}</span></div>
      <div className="stat"><span>pauses · stalls</span><span>{s ? `${s.pauseEventsS.toFixed(0)}/s · ${s.stallUsPerS.toFixed(0)} µs/s` : "—"}</span></div>
      <Info id="lossless" />
      {s && s.pfc && (
        <>
          <div className="stat">
            <span title="Synchronized senders into one receiver before PFC fires, on this build">senders until pause</span>
            <span>
              {count(s.pfc.sendersUntilPause, s.pfc.maxSenders)}
              {s.pfc.xoffMb !== undefined ? " · dynamic threshold" : " · static slices"}
            </span>
          </div>
          {buffer && dynamicRow && (
            <div className="stat senders-both-policies">
              <span title="The same build under each buffer policy, with every uplink live">static slices · dynamic α = {dynamicRow.alpha}</span>
              <span>
                {count(buffer.static.firstPause, buffer.maxSenders)} ·{" "}
                {count(dynamicRow.firstPause, buffer.maxSenders)}
              </span>
            </div>
          )}
          {s.episode && (
            <div className="mini dcqcn-episode">
              Burst of {s.episode.senders}: peak queue {(s.episode.peakQueueKb / 1000).toFixed(1)} MB
              after {s.episode.reactionCuts} rate cuts, {(s.episode.perPortKb / 1000).toFixed(2)} MB per
              ingress port against XOFF {(s.episode.xoffKb / 1000).toFixed(2)} MB.{" "}
              {s.episode.pfcFired
                ? `PFC paused ${s.episode.portsPaused} ports for ${s.episode.pauseUs.toFixed(0)} µs.`
                : "PFC did not fire; DCQCN held the excess at the senders."}
            </div>
          )}
          <div className="mini">
            Each extra sender adds about {(s.pfc.perSenderKb / 1000).toFixed(1)} MB to the peak.
            The {s.pfc.sharedBufferMb} MB shared buffer is an illustrative estimate
            {buffer ? ", and so is α" : ""}.
          </div>
          <Info id="dcqcn" />
        </>
      )}
      {product === "x800" && (
        <div className="stat"><span>all-reduce rate</span><span>{s ? fmtG(s.allreduceGbps) : "—"}</span></div>
      )}
      {product !== "e3200" && (
        <>
          <div className="stat"><span>fabric power</span><span>{s ? `${(s.fabricPowerW / 1000).toFixed(1)} kW` : "—"}</span></div>
          <div className="stat"><span>optics share</span><span>{s ? `${s.opticsPowerW.toFixed(0)} W` : "—"}</span></div>
          <Info id="optics-power" />
        </>
      )}
      {product === "e3200" && (
        <>
          <div className="stat">
            <span>PoE demand / budget</span>
            <span className={s && s.poeDemandW > s.poeBudgetW ? "fan-overhead" : undefined}>
              {s ? `${s.poeDemandW.toFixed(0)} / ${s.poeBudgetW.toFixed(0)} W` : "—"}
            </span>
          </div>
          <div className="stat"><span>devices powered</span><span>{s ? `${s.devicesPowered} / ${s.devicesTotal}` : "—"}</span></div>
        </>
      )}
      <div className="mini" style={{ marginTop: 6 }}>
        Flow-level fluid model — no packets, deliberately. Constants carry
        sources; estimates say so.
      </div>
    </div>
  );
}
