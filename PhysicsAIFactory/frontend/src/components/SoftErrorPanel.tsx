import type { SoftErrorReport } from "../types";

// DCI-073: what a site's altitude does to crashes and to silent corruption,
// and the verification cadence that bounds the second. The per-structure
// rates behind it are illustrative, and the panel says so.

function fmtH(h: number | null): string {
  if (h === null) return "—";
  if (h >= 1000) return `${Math.round(h).toLocaleString("en-US")} h`;
  return `${h.toFixed(h >= 10 ? 1 : 2)} h`;
}

export function SoftErrorPanel({ report }: { report: SoftErrorReport }) {
  return (
    <div className="an-panel soft-error-panel">
      <h2>Site and soft errors</h2>
      <table className="mini">
        <tbody>
          <tr><td>Altitude</td><td>{report.altitudeM.toLocaleString("en-US")} m · neutron flux ×{report.fAlt.toFixed(2)} ({report.fluxNCm2H.toFixed(1)} n/cm²/h)</td></tr>
          <tr><td>Per GPU, FIT</td><td>{Math.round(report.rawFitGpu).toLocaleString("en-US")} raw · {report.dueFitGpu.toFixed(1)} crash (DUE) · {report.sdcFitGpu.toFixed(1)} silent (SDC)</td></tr>
          <tr><td>Cluster</td><td>a DUE crash every {fmtH(report.clusterDueEveryH)} · a harmful SDC every {fmtH(report.clusterSdcEveryH)}</td></tr>
          <tr><td>Checkpoint interval</td><td>{report.intervalMin.toFixed(2)} min from hardware alone, {report.intervalWithDueMin.toFixed(2)} min with DUE (MTBF {report.mHwH.toFixed(1)} → {report.mTotalH.toFixed(1)} h)</td></tr>
          <tr><td>Check finds a corruption</td><td>{(report.q * 100).toFixed(0)}% per check</td></tr>
          <tr><td>Verify window</td><td>yours {fmtH(report.windowH)} · best {fmtH(report.vStarH)}{report.kStar !== null ? ` (every ${report.kStar} checkpoints)` : ""}</td></tr>
          <tr><td>Time lost to SDC</td><td>{report.sdcWastePct === null ? "unbounded" : `${report.sdcWastePct.toFixed(3)}%`}{report.sdcWasteBestPct !== null ? ` · best ${report.sdcWasteBestPct.toFixed(3)}%` : ""}</td></tr>
          <tr><td>Verified checkpoints to keep</td><td>{report.keepNeeded ?? "—"}{report.keepNeeded !== null ? (report.keepOk ? " · kept" : " · too few kept") : ""}</td></tr>
          <tr><td>Escapes the job</td><td>{(report.escapeProb * 100).toFixed(2)}% of corruptions</td></tr>
        </tbody>
      </table>
      <div className="mini">{report.note}</div>
      <div className="mini">
        Illustrative: bit counts, failure rates, ECC coverage and vulnerability
        factors are not published for current GPUs. The altitude scaling uses an
        attenuation length of 131.3 g/cm², an estimate. Silent corruption from
        marginal silicon, which does not scale with altitude, is left out.
      </div>
    </div>
  );
}
