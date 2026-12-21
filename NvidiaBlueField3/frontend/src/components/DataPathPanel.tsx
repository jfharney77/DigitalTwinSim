import {
  barSegments,
  barSummary,
  coresText,
  hostCoresCell,
  keyText,
  millionsText,
  percentText,
  pick,
} from "../dataPathText";
import type { DataPathChoice, DataPathData } from "../types";

/** What the card's pipeline is worth in host cores: the three data-path tasks
 *  priced as host software. Every figure is computed by the backend
 *  (app/datapath.py); the controls only pick a position. */
export function DataPathPanel({
  data,
  choice,
  onChoice,
}: {
  data: DataPathData;
  choice: DataPathChoice;
  onChoice: (next: DataPathChoice) => void;
}) {
  const { mix, rate, points, index, point } = pick(data, choice);
  const short = point.shortfallCores > 0;
  const segments = barSegments(point, data.hostCores);
  const control = point.hostCoresNeeded - point.dataPathCores;
  const rateKind = rate.kind === "estimate" ? "the twin's estimate" : "measured";

  return (
    <section className="datapath" aria-labelledby="datapath-title">
      <h3 id="datapath-title">{data.title}</h3>
      <p>{data.explain}</p>
      <div className="datapath-inputs">
        <label className="field">
          <span>
            Load: <strong>{point.loadPct}% of line rate</strong> ({point.offeredGbps} of{" "}
            {data.lineRateGbps} Gb/s)
          </span>
          <input
            type="range"
            className="datapath-slider"
            min={0}
            max={points.length - 1}
            value={index}
            aria-valuetext={`${point.loadPct}% of line rate, ${point.offeredGbps} gigabits per second`}
            onChange={(e) =>
              onChoice({ ...choice, loadPct: points[Number(e.target.value)].loadPct })
            }
          />
        </label>
        <label className="field">
          Packet sizes
          <select
            className="datapath-mix"
            value={mix.id}
            onChange={(e) => onChoice({ ...choice, mixId: e.target.value })}
          >
            {data.mixes.map((m) => (
              <option key={m.id} value={m.id}>
                {m.label}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          One core switches
          <select
            className="datapath-rate"
            title={rate.basis}
            value={rate.id}
            onChange={(e) => onChoice({ ...choice, rateId: e.target.value })}
          >
            {data.switchRates.map((r) => (
              <option key={r.id} value={r.id}>
                {r.label}
              </option>
            ))}
          </select>
        </label>
      </div>
      <div
        className={short ? "datapath-bar short" : "datapath-bar"}
        role="img"
        aria-label={barSummary(point, data.hostCores)}
      >
        {segments.map((s) => (
          <span key={s.id} className={`seg-${s.id}`} style={{ width: `${s.share * 100}%` }} />
        ))}
      </div>
      <ul className="datapath-key">
        {segments.map((s) => (
          <li key={s.id}>
            <span className={`swatch seg-${s.id}`} aria-hidden="true" />
            {keyText(s)}
          </li>
        ))}
        {short && (
          <li className="datapath-short">
            <span className="swatch seg-short" aria-hidden="true" />
            Cores the host does not have: {coresText(point.shortfallCores)}
          </li>
        )}
      </ul>
      <p className="datapath-verdict">
        {short
          ? `The host is ${coresText(point.shortfallCores)} cores short. With every core the ` +
            `control software does not hold on the data path and none left for the tenant, it ` +
            `carries ${percentText(point.carriedShare)} of this traffic and drops ` +
            `${millionsText(point.droppedPacketsPerS)} packets a second.`
          : `${coresText(point.hostCoresNeeded)} of the host's ${data.hostCores} cores go to ` +
            `infrastructure and ${coresText(point.tenantCores)} are left for the tenant.`}
      </p>
      <table className="ledger-table datapath-table">
        <thead>
          <tr>
            <th>Where the data path runs</th>
            <th>Host cores</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>The card's pipeline, Zero Trust or DPU mode</td>
            <td>{data.dpuModeHostCores}</td>
          </tr>
          <tr>
            <td>The card's pipeline, NIC mode</td>
            <td>{data.nicModeHostCores}</td>
          </tr>
          <tr>
            <td>Host software, no offload (the twin's what-if)</td>
            <td className="datapath-needed">{hostCoresCell(point, data.hostCores)}</td>
          </tr>
        </tbody>
      </table>
      <dl className="datapath-readout">
        <dt>Packets a second</dt>
        <dd className="datapath-pps">
          {millionsText(point.packetsPerS)} ({point.offeredGbps} Gb/s, mean frame{" "}
          {mix.meanFrameBytes.toLocaleString("en-US", { maximumFractionDigits: 1 })} bytes plus{" "}
          {data.wireOverheadBytes} of preamble and gap)
        </dd>
        <dt>Switching and firewall</dt>
        <dd className="datapath-switching">
          {coresText(point.switchingCores)} cores: {millionsText(point.packetsPerS)} packets ÷{" "}
          {rate.mppsPerCore} million per core ({rateKind})
        </dd>
        <dt>Encryption</dt>
        <dd className="datapath-encryption">
          {coresText(point.encryptionCores)} cores: frame bits ÷ {mix.cryptoGbpsPerCore} Gb/s per
          core (Intel's measurement, encryption alone)
        </dd>
        <dt>Control software</dt>
        <dd>{coresText(control)} cores (the trace's NIC-mode count, illustrative)</dd>
      </dl>
      <p>{data.thirdCaseNote}</p>
      <p>{data.vendorClaim}</p>
      <p className="mini">
        {data.ratesNote} {data.limits}
      </p>
    </section>
  );
}
