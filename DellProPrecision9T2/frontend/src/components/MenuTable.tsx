// Dell's graphics list, option by option, with the smallest supply whose
// rating holds each sum, and the one pair the list does not offer. Then the
// same unlisted pair beside each processor. Every number is served by the
// backend (app/budget.py).
import type { MenuRow, ProcessorRow } from "../types";

const n = (v: number) => v.toLocaleString("en-US");
const supply = (w: number | null) => (w === null ? "none" : `${n(w)} W`);

export function MenuTable({
  rows,
  secondCard,
  restWatts,
}: {
  rows: MenuRow[];
  secondCard: ProcessorRow[];
  restWatts: number;
}) {
  if (rows.length === 0) return null;
  const listed = rows.filter((r) => r.listed);
  return (
    <section className="menu-check">
      <h3>Every graphics option Dell lists, and the smallest supply that holds it</h3>
      <p className="mini">
        Sum = processor + cards + {restWatts} W for everything else (this
        twin's estimate). Processor watts and the option names are Dell's
        listing, read 2026-12-18; card watts are Dell's where it prints them
        and NVIDIA's or AMD's maximum power otherwise. Dell's page does not
        say which supply an option needs, so the last two columns are this
        twin's arithmetic.
      </p>
      <div className="menu-scroll">
        <table className="menu-table">
          <thead>
            <tr>
              <th scope="col">Graphics option</th>
              <th scope="col">Cards</th>
              <th scope="col">Sum, 250 W Xeon</th>
              <th scope="col">Smallest supply</th>
              <th scope="col">With the 150 W Xeon</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id} className={r.listed ? undefined : "menu-unlisted"} data-option={r.id}>
                <th scope="row">{r.name}</th>
                <td>{n(r.cardWatts)} W</td>
                <td>{n(r.totalWatts)} W</td>
                <td>
                  {supply(r.smallestSupplyWatts)}
                  {r.loadPercent !== null ? ` (${r.loadPercent}%)` : ""}
                </td>
                <td>
                  {n(r.totalLowWatts)} W · {supply(r.smallestSupplyLowWatts)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mini">
        All {listed.length} listed options fit the 1,500 W supply, and none
        holds more than {n(Math.max(...listed.map((r) => r.cardWatts)))} W of
        cards. The last row is the pair Dell does not list.
      </p>

      <h3>Two 600 W cards beside each processor, on the 1,500 W supply</h3>
      <div className="menu-scroll">
        <table className="menu-table second-card">
          <thead>
            <tr>
              <th scope="col">Processor</th>
              <th scope="col">Processor + cards</th>
              <th scope="col">Left for the rest</th>
              <th scope="col">With {restWatts} W for the rest</th>
              <th scope="col">Against 1,500 W</th>
            </tr>
          </thead>
          <tbody>
            {secondCard.map((r) => (
              <tr key={r.cpuId} className={r.fits ? undefined : "menu-unlisted"}>
                <th scope="row">
                  {r.cpuName} ({r.cpuWatts} W)
                </th>
                <td>{n(r.bareWatts)} W</td>
                <td>{n(r.restRoomWatts)} W</td>
                <td>{n(r.totalWatts)} W</td>
                <td>{r.fits ? `${n(r.marginWatts)} W inside` : `${n(-r.marginWatts)} W over`}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mini">
        The sum passes the rating with five of the six processors. With the
        150 W Xeon 634 it falls 10 W inside, with no margin. So the supply is
        enough to explain why the pair is missing, and it is not shown to be
        Dell's reason: the page does not state one, and slot spacing, cabling
        or airflow could rule the pair out as well.
      </p>
    </section>
  );
}
