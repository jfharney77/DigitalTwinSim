import { JOB_COLOURS } from "../linkUse";
import type { TenantSplit } from "../types";

const n = (v: number) => v.toLocaleString("en-US", { maximumFractionDigits: 1 });
const percent = (v: number) => `${Math.round(v * 100)}%`;

// What each job owns when the node is shared, under the map.
export function TenantSplitPanel({
  split,
  assumption,
  switchedGbps,
}: {
  split: TenantSplit;
  assumption: string;
  switchedGbps: number;
}) {
  return (
    <div className="poweron-desc split-caption">
      <strong>{split.caption}</strong>
      <div className="split-scroll">
        <table className="split-table">
          <caption>
            {split.linksOwned} of {split.linksOwned + split.linksIdle} links carry a job,{" "}
            {split.linksIdle} idle. GB/s adds both directions.
          </caption>
          <thead>
            <tr>
              <th scope="col">Job</th>
              <th scope="col">Links per GPU</th>
              <th scope="col">Each GPU, this mesh</th>
              <th scope="col">Share of its own fabric</th>
              <th scope="col">Switched board: XE9680, NVIDIA H100/H200 (other GPU, other vendor)</th>
            </tr>
          </thead>
          <tbody>
            {split.jobs.map((job, i) => (
              <tr key={job.gpus[0]}>
                <th scope="row">
                  <span className="split-swatch" style={{ background: JOB_COLOURS[i] }} />
                  GPU {job.gpus[0].replace("gpu-g", "")} to {job.gpus[job.gpus.length - 1].replace("gpu-g", "")}
                </th>
                <td>{job.linksPerGpu} of 7</td>
                <td>{n(job.gpuGbps)} GB/s</td>
                <td>{percent(job.share)}</td>
                <td>
                  {percent(job.switchedShare)} of {n(switchedGbps)} GB/s
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="mini">
        {assumption} This is bandwidth on offer, not job speed, which may be limited by
        compute.
      </div>
    </div>
  );
}
