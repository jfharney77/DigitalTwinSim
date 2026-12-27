import type { ServerLoss } from "../types";

// What happens to one failed server's workloads. Every name and destination
// is the engine's (PackResponse.losses).

export function LossPanel({
  loss,
  note,
}: {
  loss: ServerLoss | null;
  note: string;
}) {
  const homeless = loss?.homeless ?? [];
  return (
    <div className="pack-loss" aria-live="polite">
      <h3>{loss ? `Server ${loss.server} fails` : "Lose a server"}</h3>
      <p className="mini">{note}</p>
      {loss && homeless.length === 0 && (
        <p>
          {loss.moved.length === 0
            ? "It was running nothing, so nothing needs a new home."
            : "Every workload finds room on another server."}
        </p>
      )}
      {homeless.length > 0 && (
        <>
          <p className="pack-loss-bad">
            {homeless.length} workload{homeless.length === 1 ? "" : "s"} with nowhere to go
          </p>
          <ul className="pack-loss-bad">
            {homeless.map((w) => (
              <li key={w.name}>
                {w.name}: {w.vcpus} vCPU, {w.memoryGb} GB
              </li>
            ))}
          </ul>
        </>
      )}
      {loss && loss.moved.length > 0 && (
        <p>
          Restarted elsewhere:{" "}
          {loss.moved.map((m) => `${m.name} on server ${m.toServer}`).join(", ")}.
        </p>
      )}
    </div>
  );
}
