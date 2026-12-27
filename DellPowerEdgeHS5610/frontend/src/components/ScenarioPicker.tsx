import { useEffect, useState } from "react";
import { fetchScenarios } from "../api";
import { useLevel } from "../level";
import type { ScenarioInfo } from "../types";

// Which repair the service page shows (GET /api/scenarios).
export function ScenarioPicker({ value, onChange }: { value: string; onChange: (id: string) => void }) {
  const [list, setList] = useState<ScenarioInfo[]>([]);
  const level = useLevel();
  useEffect(() => {
    fetchScenarios()
      .then(setList)
      .catch(() => setList([]));
  }, [level]);
  const current = list.find((s) => s.id === value);
  return (
    <div className="svc-scenario">
      <label>
        What fails{" "}
        <select value={value} onChange={(e) => onChange(e.target.value)}>
          {list.map((s) => (
            <option key={s.id} value={s.id}>
              {s.name}
            </option>
          ))}
        </select>
      </label>
      {current && <span className="mini">{current.summary}</span>}
    </div>
  );
}
