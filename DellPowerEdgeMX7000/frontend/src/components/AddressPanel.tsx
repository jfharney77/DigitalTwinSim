import { ROLE_WORDS } from "../addressCard";
import type { SlotCard } from "../addressCard";

// DCI-306: the map's address cards in full. The map has room for a
// shortened form only; this is every string, per slot, with the same looks.
export function AddressPanel({ cards }: { cards: SlotCard[] }) {
  return (
    <section className="an-panel address-panel">
      <h2>Addresses each slot keeps</h2>
      {cards.map((card) => (
        <div key={card.slot} className="address-slot" data-look={card.held ? "held" : "presented"}>
          <div className="stat">
            <span>slot {card.slot}</span>
            <span>{card.held ? "held by the slot" : "seen by the fabrics"}</span>
          </div>
          <ul>
            {card.lines.map((l) => (
              <li key={l.text} title={`${ROLE_WORDS[l.role]} port ${l.port}`}>
                {l.text}
              </li>
            ))}
          </ul>
          {card.ghost.length > 0 && (
            <>
              <p className="mini">
                Sled {card.ghostTag}&apos;s own addresses, which the fabrics
                would have seen without the slot&apos;s profile:
              </p>
              <ul className="address-ghost-list">
                {card.ghost.map((l) => (
                  <li key={l.text}>
                    <s>{l.text}</s>
                  </li>
                ))}
              </ul>
            </>
          )}
        </div>
      ))}
      <p className="mini">
        The four strings in a slot never change from the first step to the
        last. Illustrative addresses from the twin&apos;s pool, not Dell
        values.
      </p>
    </section>
  );
}
