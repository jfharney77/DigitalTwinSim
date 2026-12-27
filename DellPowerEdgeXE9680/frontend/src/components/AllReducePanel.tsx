import { useEffect, useState } from "react";
import { apiFetch } from "@twinsim/twin-ui";

// What the chassis wall costs an all-reduce (backend/app/collective.py). The
// arithmetic is the backend's; this draws it.

const SERVERS = [2, 4, 8, 16, 32, 64, 128];
const NICS = [1, 2, 4, 8];

interface Layout {
  id: string;
  label: string;
  reduceScatterMs: number | null;
  crossWallMs: number | null;
  allGatherMs: number | null;
  totalMs: number;
  timesInside: number;
}

interface AllReduce {
  bytes: number;
  estimate: string;
  nvlinkGBpsEachWay: number;
  nicGBpsEachWay: number;
  layouts: Layout[];
}

async function fetchAllReduce(servers: number, nics: number, board: string): Promise<AllReduce> {
  const r = await apiFetch(
    `/api/allreduce?servers=${servers}&nicsPerServer=${nics}&board=${board}`,
  );
  if (!r.ok) throw new Error(`allreduce ${r.status}`);
  return r.json();
}

const PHASES = [
  { key: "reduceScatterMs", label: "Reduce-scatter inside" },
  { key: "crossWallMs", label: "Across the wall" },
  { key: "allGatherMs", label: "All-gather inside" },
] as const;

export function AllReducePanel() {
  const [servers, setServers] = useState(16);
  const [nics, setNics] = useState(8);
  const [board, setBoard] = useState("h100");
  const [data, setData] = useState<AllReduce | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let stale = false;
    fetchAllReduce(servers, nics, board)
      .then((d) => {
        if (stale) return;
        setData(d);
        setError(null);
      })
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
  }, [servers, nics, board]);

  const chosen = data?.layouts.find((l) => l.id === "hierarchical");
  const longest = Math.max(1, ...PHASES.map((p) => chosen?.[p.key] ?? 0));

  return (
    <div className="an-card allreduce">
      <h3>What the wall costs an all-reduce</h3>
      <p className="mini">
        Every training step ends by summing the gradients across all GPUs. Here
        is that sum for 1 GB, on one textbook schedule. A collective library
        may choose another.{" "}
        {data && (
          <>
            This is a {data.estimate}: NVLink at {data.nvlinkGBpsEachWay} GB/s
            each way, each NIC at {data.nicGBpsEachWay} GB/s each way.
          </>
        )}
      </p>
      {error && <div className="mini an-error">{error}</div>}
      <div className="allreduce-controls">
        <label>
          <span>
            Servers: <strong>{servers}</strong>
          </span>
          <input
            type="range"
            min={0}
            max={SERVERS.length - 1}
            value={SERVERS.indexOf(servers)}
            aria-valuetext={`${servers} servers`}
            onChange={(e) => setServers(SERVERS[Number(e.target.value)])}
          />
        </label>
        <label>
          <span>
            NICs per server: <strong>{nics}</strong>
          </span>
          <input
            type="range"
            min={0}
            max={NICS.length - 1}
            value={NICS.indexOf(nics)}
            aria-valuetext={`${nics} NICs per server`}
            onChange={(e) => setNics(NICS[Number(e.target.value)])}
          />
        </label>
        <label>
          <span>GPU board</span>
          <select value={board} onChange={(e) => setBoard(e.target.value)}>
            <option value="h100">HGX H100 or H200</option>
            <option value="b200">HGX B200</option>
          </select>
        </label>
      </div>
      {chosen && (
        <div className="allreduce-bars">
          {PHASES.map((p) => (
            <div className="allreduce-bar" key={p.key}>
              <span>{p.label}</span>
              <span className="allreduce-track">
                <span
                  className="allreduce-fill"
                  style={{ width: `${((chosen[p.key] ?? 0) / longest) * 100}%` }}
                />
              </span>
              <span>{(chosen[p.key] ?? 0).toFixed(2)} ms</span>
            </div>
          ))}
        </div>
      )}
      {data && (
        <table>
          <thead>
            <tr>
              <th>Layout</th>
              <th>Total</th>
              <th>Times the inside cost</th>
            </tr>
          </thead>
          <tbody>
            {data.layouts.map((l) => (
              <tr key={l.id}>
                <td>{l.label}</td>
                <td>{l.totalMs.toFixed(2)} ms</td>
                <td>{l.timesInside.toFixed(1)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {nics < 8 && (
        <p className="mini">
          With fewer NICs than GPUs, the extra NVLink hop to the GPUs that own a
          NIC is not counted, so the real cost is higher still.
        </p>
      )}
    </div>
  );
}
