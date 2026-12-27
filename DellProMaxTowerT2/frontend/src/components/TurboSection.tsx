// The processor's first two minutes under the power trace (DCI-173): a second
// view with its own request. The trace above does not depend on it.
import { useEffect, useState } from "react";
import { TurboPanel } from "@twinsim/twin-ui";
import type { TurboData } from "@twinsim/twin-ui";
import { fetchTurbo } from "../api";

const MODES: [string, string][] = [
  ["budget", "Turbo budget model"],
  ["fixed", "As the trace has it"],
];

export function TurboSection({ level }: { level: number }) {
  const [mode, setMode] = useState("budget");
  const [data, setData] = useState<TurboData | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    fetchTurbo(mode)
      .then((d) => {
        setData(d);
        setError(null);
      })
      .catch((e) => setError(String(e)));
  }, [mode, level]);
  return (
    <div className="turbo-section" style={{ marginTop: 16 }}>
      {error && <div className="mini an-error">{error}</div>}
      <div style={{ display: "flex", gap: 8, marginBottom: 8 }}>
        {MODES.map(([id, label]) => (
          <button
            key={id}
            type="button"
            className={mode === id ? "primary" : ""}
            aria-pressed={mode === id}
            onClick={() => setMode(id)}
          >
            {label}
          </button>
        ))}
      </div>
      {data && <TurboPanel data={data} />}
    </div>
  );
}
