# 18. A map of how the twins refer to each other

- **Category:** Visual
- **Effort:** medium (about a week)
- **Status:** built 2026-12-03 — `scripts/gen_crossrefs.py` writes `crossrefs.json` (115 components, 510 references, 4 isolated; `--check`, `--report`) and `crossrefs.html` draws it with family and relation filters. Differences from the proposal: it is its own generator, not part of `gen_components.py`; the layout is computed at build time but drawn by the page's script, not shipped as static SVG; choosing a component lists its references and offers a link to open the twin, where the spec had a click open it. Only directory names are matched, so a reference written as a product name is missed, and all relations except compose's asserted couplings are keyword readings of one sentence.

## Problem

Every README names the twins it argues with or completes, and `CLAUDE.md` repeats those links in prose. There is no picture of the collection, so the AI Factory quartet and the three-way storage argument are discoverable only by reading.

## Proposal

Generate a graph page: one node per component grouped by family, an edge for each cross-reference, with filters for family and for relation (argues with, completes, feeds).

## Design notes

- Extract edges by scanning each backend's prose and README for other component directory names; write `crossrefs.json` with `gen_components.py`.
- Lay out with a deterministic layered algorithm computed at build time, so the page is static SVG and stable between builds.
- Clicking a node opens the twin; clicking an edge shows the sentence that makes the reference.

## Acceptance checks

- Every edge points at an existing component (a test).
- A component with no edges is listed as isolated, which is itself useful to know.

## Risks and open questions

- Text scanning will catch incidental mentions; require the name to appear in a cross-reference sentence or a README section.
