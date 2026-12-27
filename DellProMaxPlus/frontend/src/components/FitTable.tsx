import { useEffect, useState } from "react";
import { fetchFit } from "../api";
import { useLevel } from "../level";
import type { FitResponse } from "../types";

// TI-015: size per weight against the card's memory. Every number is read
// from GET /api/fit.

const gb = (value: number, fits: boolean) =>
  `${value} GB, ${fits ? "fits" : "does not fit"}`;

export function FitTable() {
  const [fit, setFit] = useState<FitResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    fetchFit()
      .then(setFit)
      .catch((e) => setError(String(e)));
  }, [level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!fit) return null;
  return (
    <section className="an-card fit-card">
      <h3 className="cat-name">{fit.title}</h3>
      <p className="cat-blurb">{fit.intro}</p>
      <p className="fit-verdict">{fit.verdict}</p>
      <div className="fit-scroll">
        <table className="fit-table">
          <thead>
            <tr>
              <th scope="col">Bits a weight</th>
              <th scope="col">What it is</th>
              <th scope="col">109B model</th>
              <th scope="col">120B model</th>
              <th scope="col">Largest with room to talk</th>
            </tr>
          </thead>
          <tbody>
            {fit.rows.map((r) => (
              <tr key={r.bits} className={r.used ? "fit-used" : undefined}>
                <th scope="row">{r.bits}</th>
                <td>{r.label}</td>
                <td>{gb(r.gb109, r.fits109)}</td>
                <td>{gb(r.gb120, r.fits120)}</td>
                <td>{r.largestBillion}B</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mini">
        Room to talk: {fit.reserveGb} GB kept for the runtime and {fit.cacheGb}{" "}
        GB of cache for {fit.cacheTokens.toLocaleString("en-US")} tokens, out of{" "}
        {fit.cardGb} GB.
      </p>
      <p className="mini">{fit.notes}</p>
      <ul className="mini">
        {fit.sources.map((s) => (
          <li key={s.url}>
            <a href={s.url} target="_blank" rel="noreferrer">
              {s.label}
            </a>
          </li>
        ))}
      </ul>
    </section>
  );
}
