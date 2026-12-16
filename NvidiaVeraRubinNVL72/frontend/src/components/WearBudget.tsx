import { useState } from "react";
import type { AssembleState, WearBudget as Wear } from "../types";

// DCI-254: the assembly's mates as a cycle budget. Every figure is the
// backend's (app/wear.py); the picker only chooses which row to read out.
function years(n: number): string {
  return n >= 100 ? `about ${Math.round(n).toLocaleString("en-US")}` : n.toFixed(1);
}

export function WearBudget({ wear, state }: { wear: Wear; state: AssembleState | null }) {
  const [id, setId] = useState("weekly");
  const choices = [...wear.rows].sort((a, b) => a.reseatsPerYear - b.reseatsPerYear);
  const chosen = choices.find((r) => r.id === id) ?? choices[0];
  return (
    <section className="fault-compare wear-budget">
      <h3>How long the midplane's connectors last</h3>
      {state && (
        <p className="mini wear-now">
          At this step the most-used connector in the tray is at{" "}
          {state.cyclesUsedMax ?? 0} of {wear.cyclesRated} mating cycles
          (estimated rating).
        </p>
      )}
      <div className="fault-compare-scroll">
        <table>
          <thead>
            <tr>
              <th scope="col">Habit, per bay</th>
              <th scope="col">Cycles per year</th>
              <th scope="col">Years to {wear.cyclesRated} cycles (estimate)</th>
            </tr>
          </thead>
          <tbody>
            {wear.rows
              .filter((r) => r.inTable)
              .map((r) => (
                <tr key={r.id} data-habit={r.id}>
                  <th scope="row">{r.label}</th>
                  <td>{r.cyclesPerYear}</td>
                  <td>{years(r.yearsToBudget)}</td>
                </tr>
              ))}
          </tbody>
        </table>
      </div>
      <label className="field wear-pick">
        Reseats per bay per year
        <select value={chosen.id} onChange={(e) => setId(e.target.value)}>
          {choices.map((r) => (
            <option key={r.id} value={r.id}>
              {r.reseatsPerYear}
            </option>
          ))}
        </select>
      </label>
      <p className="wear-years" aria-live="polite">
        {years(chosen.yearsToBudget)} years until the rated cycles are used.
      </p>
      <p className="mini">
        Each row includes {wear.replacementsPerYear} module replacements per
        bay per year and starts with {wear.factoryCycles} cycle used when the
        tray was built.
      </p>
      <p className="mini">{wear.note}</p>
      {wear.ratings.map((r) => (
        <p className="mini" key={r.id}>
          Rating for the {r.label}: {r.cycles.toLocaleString("en-US")} cycles (
          {r.basis === "source" ? "published" : "estimate"}). {r.note}
          {r.source && (
            <>
              {" "}
              <a href={r.source.url} target="_blank" rel="noreferrer">
                {r.source.label}
              </a>
            </>
          )}
        </p>
      ))}
    </section>
  );
}
