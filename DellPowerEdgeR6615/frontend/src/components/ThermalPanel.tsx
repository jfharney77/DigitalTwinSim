import { useEffect, useState } from "react";
import { fetchThermal, fetchThermalMatrix } from "../api";
import { useLevel } from "../level";
import type { BoardRequest, ThermalMatrix, ThermalVerdict } from "../types";

const CELL_CLASS: Record<string, string> = {
  "Require DLC": "tm-liquid",
  "Not Supported": "tm-no",
  "30 °C": "tm-30",
};

// How warm the room may be for the board's processor and modules in a drive
// cage the reader picks: Dell's thermal restriction matrix (GET and POST
// /api/thermal). The cells are Dell's; nothing here is computed.
export function ThermalPanel({ board, onBoard }: { board: BoardRequest; onBoard: (b: BoardRequest) => void }) {
  const level = useLevel();
  const [matrix, setMatrix] = useState<ThermalMatrix | null>(null);
  const [verdict, setVerdict] = useState<ThermalVerdict | null>(null);
  const [cage, setCage] = useState<string | null>(null);
  const [gpu, setGpu] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchThermalMatrix()
      .then(setMatrix)
      .catch((e) => setError(String(e)));
  }, [level]);

  const picked = cage ?? matrix?.default.cage ?? null;
  const { cpu, dimmGb } = board;
  useEffect(() => {
    if (!picked) return;
    let cancelled = false;
    fetchThermal({ cpu, cage: picked, dimmGb, gpu })
      .then((v) => {
        if (cancelled) return;
        setVerdict(v);
        setError(null);
      })
      .catch((e) => !cancelled && setError(String(e)));
    return () => {
      cancelled = true;
    };
  }, [cpu, dimmGb, picked, gpu]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!matrix) return null;
  const rows = [
    ...matrix.cpus.map((r) => ({ ...r, here: r.ids.includes(cpu) })),
    ...matrix.modules.map((r) => ({ ...r, here: r.ids.includes(String(dimmGb)) })),
  ];
  return (
    <section className="an-card thermal-panel">
      <h3 className="curve-title">How warm may the room be?</h3>
      <p className="board-line">{matrix.intro}</p>
      <div className="thermal-picks">
        <label className="field">
          Drive cage
          <select aria-label="Drive cage" value={picked ?? ""} onChange={(e) => setCage(e.target.value)}>
            {matrix.cages.map((c) => (
              <option key={c.id} value={c.id}>
                {c.label}
              </option>
            ))}
          </select>
        </label>
        <label className="thermal-gpu">
          <input type="checkbox" checked={gpu} onChange={(e) => setGpu(e.target.checked)} /> With a GPU
        </label>
      </div>
      {verdict && (
        <p className={`thermal-verdict thermal-${verdict.answer}`} role="status">
          <strong>
            EPYC {verdict.request.cpu}, {verdict.request.dimmGb} GB modules, {verdict.cageLabel}
            {verdict.request.gpu ? ", GPU" : ""}.
          </strong>{" "}
          {verdict.text}
        </p>
      )}
      <p className="mini">{matrix.warmer}</p>
      <details className="thermal-table">
        <summary>Dell&apos;s whole table</summary>
        <div className="thermal-scroll">
          <table className="curve-table">
            <caption>Highest inlet temperature with air cooling and no GPU. DLC is direct liquid cooling.</caption>
            <thead>
              <tr>
                <th scope="col">Part</th>
                {matrix.cages.map((c) => (
                  <th scope="col" key={c.id} className={c.id === picked ? "tm-here" : undefined}>
                    {c.label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.label} className={r.here ? "tm-here" : undefined}>
                  <th scope="row">
                    {r.label}
                    {r.note && <span className="mini"> {r.note}</span>}
                  </th>
                  {r.cells.map((answer, i) => (
                    <td key={matrix.cages[i].id} className={CELL_CLASS[answer]}>
                      {answer}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <button
          onClick={() => {
            // The one build that shows a drive cage deciding on its own.
            setCage("4x35");
            onBoard({ ...board, cpu: "9354" });
          }}
        >
          Try a 300 W processor in the 3.5-inch cage
        </button>
      </details>
      <p className="mini">{matrix.source}</p>
    </section>
  );
}
