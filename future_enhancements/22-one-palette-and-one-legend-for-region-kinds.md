# 22. One palette and one legend for region kinds

- **Category:** Visual
- **Effort:** small (a day or two)
- **Status:** proposed

## Problem

Each twin chose its own colours for region kinds. Power is amber in one and red in another, and a failed region's dashed error colour is the only convention that holds across them. Several palettes are not safe for colour-blind readers.

## Proposal

Publish one palette keyed by kind family (compute, memory, storage, network, power, cooling, management, security, ghost) in `packages/twin-ui`, checked for colour-vision deficiency, and one `Legend` component.

## Design notes

- Map each twin's `RegionKind` values onto a family in data; unknown kinds fall back to neutral and are reported.
- Encode state by more than hue: active is brighter and outlined, failed is dashed, ghost is dotted.
- Validate the palette with a script that simulates deuteranopia and protanopia and checks pairwise distance.

## Acceptance checks

- The validator passes for every adjacent pair of families.
- Every twin's legend lists only kinds its anatomy uses.

## Risks and open questions

- Repainting ninety twins changes every screenshot; do it family by family.
