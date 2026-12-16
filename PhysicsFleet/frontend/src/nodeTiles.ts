// DCI-066: the Nodes band as one tile per node. Everything FleetView draws in
// that band comes from here, from fields the trace already carries, so it can
// be tested without the DOM (frontend/test/nodeTiles.test.ts, `npm test`).
//
// The engine counts nodes; it does not track each one. Version currency is a
// fraction of the fleet and drift is a count, so nothing says WHICH node is
// behind. The tiles are therefore ordered by convention, for reading: failed
// tiles first from the left, then the tiles the release wave has reached,
// then the rest. Drift dots fill from the right. A tile's position carries
// no identity from one tick to the next, and the caption under the band says so.

/** The fields of a SimState the band reads. */
export interface TileInput {
  nodesTotal: number;
  nodesHealthy: number;
  versionCurrentPct: number;
  driftCount: number;
  updating: boolean;
  exposure: boolean;
  /** Average per site when the fleet has more than one. */
  exposureDaysCum: number;
  sitesDeployed?: number;
  /** Sites exposed today; present only for more than one site. */
  exposedSites?: number | null;
}

export interface Tile {
  /** False when the tile holds at least one failed node. */
  healthy: boolean;
  /** The release wave has reached this tile: it carries the top stripe. */
  onNewRelease: boolean;
  /** The next tile the wave will reach, while an update is in progress. */
  updating: boolean;
  /** Carries a drift dot. */
  drifted: boolean;
  /** On the last dotted tile only: drift items beyond one per tile ("+k"). */
  driftOverflow: number;
}

export interface NodeTiles {
  tiles: Tile[];
  /** Nodes one tile stands for: 1 up to maxTiles nodes, more above. */
  perTile: number;
  failed: number;
  striped: number;
  dotted: number;
  driftOverflow: number;
  /** Present exactly when the state's `exposure` flag is true. */
  exposure: { days: number; exposedSites?: number; sites?: number } | null;
}

export const MAX_TILES = 48;
/** Tiles per row: one row up to this many, two rows above. */
export const ROW_TILES = 24;

export function nodeTiles(state: TileInput, maxTiles: number = MAX_TILES): NodeTiles {
  const total = Math.max(0, Math.floor(state.nodesTotal));
  const perTile = Math.max(1, Math.ceil(total / maxTiles));
  // Above maxTiles the last tile may stand for fewer nodes than the others;
  // the count is ceil(total / perTile), which never exceeds maxTiles.
  const n = Math.ceil(total / perTile);
  const down = Math.max(0, Math.min(total, total - state.nodesHealthy));
  // A tile is failed when it holds a failed node.
  const failed = Math.min(n, Math.ceil(down / perTile));
  const pct = Math.max(0, Math.min(100, state.versionCurrentPct));
  const striped = Math.round((pct / 100) * n);
  const drift = Math.max(0, Math.floor(state.driftCount));
  const dotted = Math.min(drift, n);
  const driftOverflow = drift - dotted;

  // Stripes follow the failed tiles; when the two together do not fit, the
  // striped run slides left over the failed tiles so its count stays exact.
  const stripeFrom = Math.min(failed, n - striped);
  const stripeTo = stripeFrom + striped; // exclusive
  // The tile being updated: the first one past the striped run, else the
  // first unstriped tile before it. None when every tile is striped.
  let updatingAt = -1;
  if (state.updating && striped < n) updatingAt = stripeTo < n ? stripeTo : 0;

  const tiles: Tile[] = [];
  for (let i = 0; i < n; i++) {
    const drifted = i >= n - dotted;
    tiles.push({
      healthy: i >= failed,
      onNewRelease: i >= stripeFrom && i < stripeTo,
      updating: i === updatingAt,
      drifted,
      driftOverflow: drifted && i === n - 1 ? driftOverflow : 0,
    });
  }
  return {
    tiles,
    perTile,
    failed,
    striped,
    dotted,
    driftOverflow,
    exposure: !state.exposure ? null
      : state.exposedSites != null
        ? { days: state.exposureDaysCum, exposedSites: state.exposedSites, sites: state.sitesDeployed }
        : { days: state.exposureDaysCum },
  };
}

export interface TileRect {
  x: number;
  y: number;
  w: number;
  h: number;
}

/** Row-major rectangles for n tiles inside a box: one row up to ROW_TILES,
 * two rows above. */
export function tileGrid(
  n: number,
  box: TileRect,
  gap: number = 0.4,
): TileRect[] {
  if (n <= 0) return [];
  const rows = n > ROW_TILES ? 2 : 1;
  const cols = Math.ceil(n / rows);
  const w = (box.w - gap * (cols - 1)) / cols;
  const h = (box.h - gap * (rows - 1)) / rows;
  const out: TileRect[] = [];
  for (let i = 0; i < n; i++) {
    const row = Math.floor(i / cols);
    const col = i % cols;
    out.push({ x: box.x + col * (w + gap), y: box.y + row * (h + gap), w, h });
  }
  return out;
}

/** The legend's bucket note, empty when one tile is one node. */
export function perTileLabel(perTile: number): string {
  return perTile > 1 ? `1 tile = ${perTile} nodes` : "1 tile = 1 node";
}

export const EXPOSURE_LABEL = "one more failure loses service";
export const ORDER_CAPTION =
  "tiles ordered for reading; the twin counts nodes, it does not track each one";

/** At one site the count is whole days. Across sites it is the average
 * site's, and the label says how many sites are exposed now. */
export function exposureText(days: number, exposedSites?: number, sites?: number): string {
  if (exposedSites == null || sites == null) {
    return `${EXPOSURE_LABEL} · ${days} exposure day${days === 1 ? "" : "s"} so far`;
  }
  return `${EXPOSURE_LABEL} at ${exposedSites} of ${sites} sites · ${days.toFixed(2)} exposure days per site so far`;
}
