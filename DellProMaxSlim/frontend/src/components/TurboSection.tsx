// The processor's first five minutes under the power trace (DCI-173): a second
// view with its own request. The trace above does not depend on it.
import { useEffect, useState } from "react";
import { TurboPanel } from "@twinsim/twin-ui";
import type { TurboData } from "@twinsim/twin-ui";
import type { SupplySetting } from "../types";
import { fetchTurbo } from "../api";

export function TurboSection({ level, supply }: { level: number; supply: SupplySetting }) {
  const [data, setData] = useState<TurboData | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    fetchTurbo(supply)
      .then((d) => {
        setData(d);
        setError(null);
      })
      .catch((e) => setError(String(e)));
  }, [level, supply]);
  return (
    <div className="turbo-section" style={{ marginTop: 16 }}>
      {error && <div className="mini an-error">{error}</div>}
      {data && <TurboPanel data={data} />}
    </div>
  );
}
