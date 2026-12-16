import type { Carried, StaysWith } from "../types";

const WHERE: Record<StaysWith, string> = {
  server: "Stays with the server",
  restored: "Restored by Easy Restore",
  "old-board": "Leaves with the old card",
  unknown: "Unknown",
};

// What the repair keeps and loses. Every sourced row links the page it was
// read from; the rest say unknown.
export function CarriedTable({ carried }: { carried: Carried[] }) {
  return (
    <section className="carried">
      <h2>Where each thing is after this repair</h2>
      <table>
        <thead>
          <tr>
            <th scope="col">Item</th>
            <th scope="col">After the repair</th>
            <th scope="col">Detail</th>
          </tr>
        </thead>
        <tbody>
          {carried.map((c) => (
            <tr key={c.item}>
              <th scope="row">{c.item}</th>
              <td className={`stays-${c.staysWith}`}>{WHERE[c.staysWith]}</td>
              <td>
                {c.note}
                {c.source && (
                  <>
                    {" "}
                    <a href={c.source} target="_blank" rel="noreferrer">
                      {c.sourceLabel}
                    </a>
                  </>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
