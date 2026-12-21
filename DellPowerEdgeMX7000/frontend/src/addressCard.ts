// DCI-306: the arithmetic behind ChassisView's address cards. Pure: no React,
// no DOM, so `npm test` (node --test) runs it against the engine's own traces
// (test/fixtures/addresses.json, kept current by backend/tests/test_addresses.py).
//
// A slot's card is the four addresses its profile reserved. They never change;
// only their look does: presented while the fabrics see them, held while the
// links are down or the bay is empty. A sled seated without the profile shows
// its own factory addresses as a ghost: what the fabrics would have seen.

export type Role = "vmac" | "vwwpn";
export type Look = "presented" | "held" | "factory-ghost";

export interface CardLine {
  text: string; // the full address
  short: string; // what fits on the map
  role: Role;
  port: number; // 1-based, within its role
  look: Look;
}

// The slice of GET /api/addresses the cards read.
export interface AddressBook {
  reserved: string[][];
  roles: string[];
  factory: Record<string, string[]>;
  profileOnSled: Record<string, boolean[][]>;
}

// The slice of a trace step the cards read.
export interface SlotsState {
  sledTags: (string | null)[];
  slotIdentities: string[][];
}

/** First three octets, an ellipsis, last two: enough to tell a pool address
 *  from a factory one and one slot's port from another's. */
export function shortAddress(a: string): string {
  const parts = a.split(":");
  if (parts.length <= 5) return a;
  return `${parts.slice(0, 3).join(":")}…${parts.slice(-2).join(":")}`;
}

function lines(addresses: string[], roles: string[], look: (a: string) => Look): CardLine[] {
  const seen: Record<string, number> = {};
  return addresses.map((text, i) => {
    const role = (roles[i] ?? "vmac") as Role;
    seen[role] = (seen[role] ?? 0) + 1;
    return { text, short: shortAddress(text), role, port: seen[role], look: look(text) };
  });
}

/** The slot's own four lines (slot is 1-based). */
export function cardFor(slot: number, state: SlotsState, book: AddressBook): CardLine[] {
  const onWire = new Set(state.slotIdentities[slot - 1] ?? []);
  return lines(book.reserved[slot - 1] ?? [], book.roles, (a) =>
    onWire.has(a) ? "presented" : "held",
  );
}

/** The seated sled's own addresses while the slot's profile is not on it;
 *  empty otherwise. `onSled` is this step's row of `profileOnSled`. */
export function ghostFor(
  slot: number,
  state: SlotsState,
  book: AddressBook,
  onSled: boolean[],
): CardLine[] {
  const tag = state.sledTags[slot - 1];
  if (!tag || onSled[slot - 1]) return [];
  return lines(book.factory[tag] ?? [], book.roles, () => "factory-ghost");
}

export interface SlotCard {
  slot: number;
  lines: CardLine[];
  ghost: CardLine[];
  ghostTag: string | null;
  held: boolean; // every line held
}

export function cardsFor(state: SlotsState, book: AddressBook, onSled: boolean[]): SlotCard[] {
  return book.reserved.map((_, i) => {
    const slot = i + 1;
    const own = cardFor(slot, state, book);
    const ghost = ghostFor(slot, state, book, onSled);
    return {
      slot,
      lines: own,
      ghost,
      ghostTag: ghost.length ? state.sledTags[i] : null,
      held: own.every((l) => l.look === "held"),
    };
  });
}

/** What a screen reader hears for one card. */
export function cardWords(card: SlotCard): string {
  const own = `slot ${card.slot} addresses, ${
    card.held ? "held by the slot" : "presented to the fabrics"
  }: ${card.lines.map((l) => l.text).join(", ")}`;
  return card.ghost.length
    ? `${own}; sled ${card.ghostTag}'s own addresses, not used: ${card.ghost
        .map((l) => l.text)
        .join(", ")}`
    : own;
}

export const ROLE_WORDS: Record<Role, string> = {
  vmac: "virtual MAC, Fabric A",
  vwwpn: "virtual WWPN, Fabric C",
};

interface Box {
  id: string;
  kind: string;
  x: number;
  y: number;
  w: number;
  h: number;
}

/** Where a presented line's tie ends: MAC port n on the nth Fabric A module,
 *  WWPN port n on the nth storage-fabric module, left to right. */
export function tieTargets(regions: Box[]): Record<Role, Box[]> {
  const byX = (a: Box, b: Box) => a.x - b.x;
  return {
    vmac: regions.filter((r) => r.kind === "fabric" && r.id.startsWith("iom-a")).sort(byX),
    vwwpn: regions.filter((r) => r.kind === "storagefabric").sort(byX),
  };
}

/** The height of each port's tie inside a lane. Lanes above the modules'
 *  middle run their ties near the top and lanes below it near the bottom, so
 *  no tie crosses a module's label, which sits at the middle. */
export function tieRows(lane: { y: number; h: number }, modules: Box[]): number[] {
  if (modules.length === 0) return [];
  const mid = modules[0].y + modules[0].h / 2;
  const above = lane.y + lane.h / 2 < mid;
  return above ? [lane.y + 1.2, lane.y + 2.4] : [lane.y + lane.h - 2.4, lane.y + lane.h - 1.2];
}
