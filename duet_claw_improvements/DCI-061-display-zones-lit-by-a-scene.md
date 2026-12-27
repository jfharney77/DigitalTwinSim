# DCI-061 Light PhysicsDisplay's MonitorView zones from a picture: the reader sees which zones the content lights, the floor glow, and the halo around a bright object

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-06

## Summary

`PhysicsDisplay`'s `MonitorView` draws the mini-LED panel's 200 drawn zones
(standing in for 2,000 real ones) as a grid whose lit cells are picked by a
hash of `(row, col, content)`. The number of lit cells tracks the engine's
lit fraction, but *which* cells light up is noise, so the picture never
says why "dark" content saves power and "bright" content does not. This item
puts a small, deterministic scene behind each of the four content profiles
(a night sky with subtitles, a desktop window on a dark wallpaper, a
spreadsheet, a sunset with the sun in frame), lights the zones under the
scene's bright parts, dims the rest to the engine's floor, and draws the
halo a lit zone throws onto the dark pixels it covers. The lit-zone count
still comes from the trace, so the drawing cannot disagree with the watts.

## Motivation

- Local dimming's whole lesson is "the backlight follows the picture". A
  random speckle teaches the opposite: that zones flicker on at random.
- The engine's `zone_floor_fraction` (zones never fully off) and the HDR
  overdrive are invisible today; a scene makes both visible as the dim
  glow behind black sky and the white-hot zone under the sun.
- Halo (blooming) is the cost of local dimming that every buyer of a
  mini-LED monitor sees first. The README lists "per-zone halo/blooming
  optics" under "What we don't model". Drawing it as a labelled
  illustration, without changing the engine, shows the trade the twin
  already implies: fewer, bigger zones save power and glow around edges.

## Current state

Checked on `add-ai-factory-twins` at `dd881af`.

- `PhysicsDisplay/frontend/src/components/MonitorView.tsx` (165 lines):
  `ZONE_COLS = 20`, `ZONE_ROWS = 10`; `cellHash(r, c, salt)` is a sine hash;
  a cell is driven when `h < max(litFraction, 0.04)` with dimming on, and
  every cell is driven with dimming off. Driven cells fill at 0.85 (1.0 for
  HDR); undriven cells at 0.06. The screen field underneath is a flat
  translucent blue. The backlight band prints
  `BACKLIGHT — 2,000 ZONES (drawn 200, 10× scale) · {zonesLit} lit`.
- `PhysicsDisplay/backend/app/engine.py`: `_lit_fraction(content)` reads
  `lit_dark`, `lit_mixed`, `lit_bright`, `lit_hdr`; with mini-LED and
  dimming on, `lit = max(zone_floor_fraction, content_lit)` and
  `zones_lit = round(mini_zones * lit)`. HDR sets `drive = hdr_boost`.
- `PhysicsDisplay/README.md` says the grid uses "a deterministic hash
  pattern" and lists halo/blooming and pixel-level content as not modelled.
- No DCI item, `future_enhancements/` spec or `TWIN_IMPROVEMENTS.md` entry
  touches `MonitorView`. Spec 11 (particles along paths) and spec 22 (one
  palette) do not cover zone content.

## Proposed design

All new logic is a pure frontend module plus a change to how `MonitorView`
picks and paints cells. The engine and trace are unchanged.

### Scenes as data

`PhysicsDisplay/frontend/src/scenes.ts` exports, for each
`ContentProfile`, a scene described as a few primitives on a 0–1 unit
square, each with a relative luminance `Y` in 0–1:

```ts
type Prim =
  | { kind: "rect"; x: number; y: number; w: number; h: number; Y: number }
  | { kind: "disc"; cx: number; cy: number; r: number; Y: number }
  | { kind: "text"; x: number; y: number; w: number; h: number; Y: number }; // a bar of glyph-like strokes
interface Scene { background: number; prims: Prim[]; caption: string }
```

- `dark`: black sky (`background` 0.01), a few star discs, one subtitle bar
  near the bottom.
- `mixed`: mid-grey wallpaper (0.08) with one bright window rectangle and a
  taskbar.
- `bright`: a near-white spreadsheet (0.9) with thin grid lines.
- `hdr`: a dark landscape with a bright sky band and a sun disc at `Y` 1.

### Zone luminance and selection

`zonePeaks(scene, cols, rows): number[]` samples each zone on a fixed 6×6
grid of points and returns the zone's peak `Y` (peak, not mean, because a
zone must light for its brightest pixel). Then:

```
order = zones sorted by (peak desc, then cellHash asc)   // deterministic ties
n = round(200 * litFraction)        // from the trace, never from the scene
driven = first n of order
```

With dimming off every zone is driven (unchanged). With dimming on, the
drawn count is `n`, so the band's `zonesLit / 10` and the grid agree by
construction. Each scene is authored so that the zones with peak above 0.2
number close to `200 × lit_<content>`; a unit test reports the gap, and
where a scene and the constant disagree the constant wins (the scene only
orders zones).

### Painting

Three layers inside the existing `<g>` for the panel:

1. **Backlight**: each zone a rect; driven zones at the existing fill,
   undriven zones at an opacity tied to `zone_floor_fraction` read from the
   trace's lit floor (the `0.06` literal goes).
2. **Picture**: the scene's primitives drawn on top, each pixel's shown
   brightness `= Y × backlight(zone)`, done by drawing each primitive with
   opacity scaled by its zone's drive. On edge-lit panels the backlight is
   uniform, so the picture is just the scene times the global glow.
3. **Halo**: for each driven zone whose own pixels are mostly dark (mean
   `Y` < 0.1) the zone gets a soft radial glow at 0.15 opacity, clipped to
   the zone. A legend chip reads "halo: light from a lit zone spilling onto
   black (drawn, not modelled)".

A caption under the panel names the scene ("night sky with subtitles: 3 %
of zones lit") using the trace's lit fraction.

## Implementation steps

1. Write `scenes.ts` with the four scenes and `zonePeaks()`; Vitest cases:
   the night sky's peak zones include the subtitle row; the spreadsheet
   lights at least 90 % of zones above 0.2; every scene is deterministic.
2. Write `pickDriven(peaks, n)` with the tie-break and a test that its size
   is always `n` and that it is monotone in `n` (a zone lit at `n` stays lit
   at `n + 1`), so playback never flickers a zone off as load rises.
3. Replace the hash selection in `MonitorView` with `pickDriven`, keeping
   the `MapFrame` and accessible-map props as they are.
4. Add the picture and halo layers; move the floor opacity to a value
   derived from the trace.
5. Update the README's grid sentence and its "don't model" list to say
   halo is drawn as an illustration.
6. Re-run `frontend/smoke.json` and the twin's screenshot check, if any.

## Acceptance criteria

- For every content profile and brightness, the number of driven cells
  drawn equals `round(200 × litFraction)` with dimming on, and 200 with it
  off.
- `pickDriven` is monotone in `n` (property test over `n` = 0 to 200).
- The night-sky scene with dimming on shows lit zones only under stars and
  subtitles plus their halos; the spreadsheet shows almost all zones lit.
- No engine file, constant or trace field changes; the backend tests pass
  untouched.
- Text on the panel keeps WCAG contrast (checked with the existing axe
  pass, or DCI-035's helper if that has landed).

## Effort estimate with reasoning

M, about 4 to 5 hours: the scenes and sampling are under 150 lines of
pure TypeScript with tests (2 hours); the three paint layers in one
165-line component (1.5 hours); README and visual check (1 hour). No
backend work.

## Risks

- A scene that looks right may disagree with its lit constant; the
  constant must win, and the test should print the gap so a reader can
  re-author the scene rather than the constant.
- Halo drawn by eye can look like a modelled quantity; the legend chip and
  README line must say it is illustrative.
- Two hundred zones plus primitives is still small for SVG, but the halo
  gradients should be shared `<defs>` to keep the DOM light.

## Status history

- 2026-12-06: Proposed. `MonitorView.tsx`, `engine.py`, `constants.py` and
  the README read on `add-ai-factory-twins` at `dd881af`.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing frontend/src/scenes.ts (zonePeaks, pickDriven) and its tests. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
