// The processor's first minutes under the session trace (DCI-173): a second
// view with its own request. The trace above does not depend on it.
import { useEffect, useState } from "react";
import { TurboPanel } from "@twinsim/twin-ui";
import type { TurboData } from "@twinsim/twin-ui";
import { fetchTurbo } from "../api";

export function TurboSection({ level }: { level: number }) {
  const [inlet, setInlet] = useState("35");
  const [data, setData] = useState<TurboData | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    fetchTurbo(inlet)
      .then((d) => {
        setData(d);
        setError(null);
      })
      .catch((e) => setError(String(e)));
  }, [inlet, level]);
  return (
    <div className="turbo-section">
      {error && <div className="mini an-error">{error}</div>}
      <label>
        Rack inlet air{" "}
        <select value={inlet} onChange={(e) => setInlet(e.target.value)}>
          {["22", "27", "35"].map((t) => (
            <option key={t} value={t}>
              {t} °C
            </option>
          ))}
        </select>
      </label>
      {data && <TurboPanel data={data} />}
    </div>
  );
}
