# IMP-199 Buying scenarios: product rows with a picture and bars for price and power, so options can be compared

- **Category:** Visual
- **Visual:** yes
- **Priority:** P3
- **Effort:** M
- **Scope:** scenarios/shop.js, shop.css, scenarios/scripts/gen_catalog.py

## Problem
Choosing a product means comparing it with its neighbours, and the cards make that slow. On `scenario.html?id=ai-pod` at 1440 px each card is a name, a price, a sentence of up to five lines taken from the twin's description, a kW figure in 12 px grey text, a link and a stepper. Price and power sit at different heights in each card because the sentence between them varies.

This brief turns on power: 80 kW in the row. The XE9680 (11 kW), XE9780 (12 kW) and XE9785L (13 kW, liquid-cooled) differ on exactly that, and the reader must find three small grey numbers to see it. Nothing is pictured, although `components.json` gives every twin a thumbnail.

## Proposed change
One row per product inside each family:

- Picture, 96 x 60 px, from the twin's thumbnail.
- Name, unit, and the first clause of the description; the full text opens on request.
- Two aligned columns with the number and a short bar: price, and kW. Bars share one scale within the family, stated in the column heading ("longest bar $450,000"). Zero kW prints "none" with no bar.
- A drop mark for liquid-cooled and the existing "Announced, not shipping" tag.
- The stepper at the right end.

When the brief limits power, the kW column shows how many of this product the remaining budget would hold ("5 more fit"), computed from the basket. Column headings sort the family by price or power. A line at the top repeats that every price and kW is illustrative.

On phones the picture and bars stay and the description closes.

## Implementation steps
1. Add the thumbnail path to the catalog in `gen_catalog.py` and regenerate.
2. Replace the card template in `shop.js` with a row and compute family maxima once.
3. Put the "more fit" arithmetic in `evaluate.js` with node tests.
4. Keep the `.product` class and `data-twin` attribute, which the filter and stepper use.

## Acceptance criteria
- Within a family, bar lengths are proportional to the printed values.
- Price and kW line up in columns at 1440 px.
- `pytest scenarios` passes, including the catalog `--check`.

## Risks
Units differ inside a family (per server, per rack, per laptop), so bars can compare unlike things; show the unit beside the price and do not draw bars across families. IMP-048 changes the basket on the same page. Map thumbnails are abstract at this size.
