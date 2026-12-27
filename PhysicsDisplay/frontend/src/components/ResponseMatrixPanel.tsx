import { useState } from "react";
import type { ResponseMatrix } from "../types";

// DCI-313: the VA class's grey-to-grey matrix in Dell's three response
// settings, on the director model's estimated cell. Every string and number
// is the backend's (GET /api/response); this only lays them out.
export function ResponseMatrixPanel({ data }: { data: ResponseMatrix }) {
  const [i, setI] = useState(2);
  const mode = data.modes[i];
  return (
    <figure className="response-matrix">
      <strong>{data.title}</strong>
      <div className="btnrow">
        {data.modes.map((m, j) => (
          <button key={m.key} className={j === i ? "active" : ""} aria-pressed={j === i} onClick={() => setI(j)}>
            {m.label}
          </button>
        ))}
      </div>
      <p className="mini response-summary">{mode.summary}</p>
      <table className="response-table">
        <caption className="mini">{data.caption}</caption>
        <tbody>
          <tr>
            <th />
            {data.levels.map((g) => (
              <th key={g} scope="col">{g}</th>
            ))}
          </tr>
          {mode.rows.map((row, a) => (
            <tr key={a}>
              <th scope="row">{data.levels[a]}</th>
              {row.map(([t, left], b) => (
                <td key={b}>
                  {t}
                  <small>{left}</small>
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">
        {data.note} {data.limits} {data.dellSource}.
      </p>
    </figure>
  );
}
