# IMP-005 Shrink the phone header from about a third of the screen to two rows

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M
- **Scope:** packages/twin-ui/src/shell.css, TwinLayout, every frontend's header

## Problem
In `e2e/artifacts/*/mobile/*.png` the header runs about 290 CSS px of a 390 px-wide phone before any content: title, two rows of tabs, a row of five reading-level buttons, the word "Standard" alone on a row, a theme row, and on trace pages a status line such as "AC connected - t+0s" or "t+32.0 h - DEGRADED". `shell.css` deliberately gives `.levelctl` and `.themectl` `flex-basis: 100%` each. On the tour this pushes Play below the fold on every screenshot I checked (DellDataLakehouse, DellIR7000, DellObjectScale).

## Proposed change
Two rows under 600 px. Row one: the twin's name, and at the right one "Display" button. Row two: the tabs in a single horizontally scrolling line, the active tab scrolled into view, with the last visible tab cut off so the reader sees there is more. "Display" opens a small panel under the header holding the reading level (1 to 5 with its name) and Light / Dark / Auto; it closes on outside tap or Escape. The status line moves below the header, beside the content it describes. No divider rules; the panel is lifted by a shadow. Desktop is unchanged.

## Implementation steps
1. Add the Display button and panel as a small component in twin-ui, rendering nothing above 600 px.
2. Most frontends hand-write their header (only 3 use `TwinLayout`), so do the layout in `shell.css` against `.app.dell header`, `.nav`, `.levelctl`, `.themectl`, and inject the button from `ThemeToggle`, which all of them render (confirm this first).
3. Make `.nav` `overflow-x: auto; flex-wrap: nowrap` under 600 px.
4. Extend the mobile smoke block: header height at most 120 px.

## Acceptance criteria
- At 390 px the header is at most 120 px tall on every component.
- Level and theme remain reachable by touch and keyboard, and persist as before.
- No route scrolls sideways.

## Risks
Twins with their own header CSS may resist the shared rules. Hiding the reading level behind a button makes it less discoverable for the newcomers it serves; keep the button's label showing the current level.
