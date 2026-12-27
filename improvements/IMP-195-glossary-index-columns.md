# IMP-195 Glossary: a dense index in columns in place of a 92,000 px column of cards

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** glossary.html

## Problem
Opened without a search, `glossary.html` draws all 1,163 terms as separate full-width cards, around 77 px tall. Rendered over HTTP at 1440 px the page is 92,161 px tall. A term and a one-line definition take a full-width box of which most is blank.

The strip of letters at the top scrolls away with the first screen, so after jumping to "M" the only way to another letter is back to the top. There are no letter headings in the list, so a reader in the middle cannot tell where they are. Every card also carries a chip, "marked in the source" or "found in the text", in a list where the reader mostly wants the word and its meaning; the chips are the strongest shapes on the page.

## Proposed change
The unsearched page becomes an index:

- Two columns above 900 px, one below. An entry is one line for the term in bold and its definition after it, clamped to two lines, with no box. Opening an entry shows the existing details at the width of both columns.
- A heading per letter with its count, and the letter strip pinned to the top of the window with the current letter marked while scrolling. On a phone the strip is one sideways-scrolling row.
- Provenance becomes a small shape after the term: a filled dot for marked, a hollow one for found, two overlapping circles for defined differently. The filter chips above carry the same shapes and act as the key. The words remain in the accessible name and in the opened entry.
- Letters beyond the first three are rendered when they come near the window, with their height reserved.

Search results keep today's cards, where passages need the room.

## Implementation steps
1. Group `termIds` by `letterOf` in `render()` and draw a section per letter.
2. Use CSS columns or a two-column grid that keeps reading order down each column.
3. Track the current letter with an `IntersectionObserver`.
4. Keep arrow-key movement in reading order and extend the glossary browser check.

## Acceptance criteria
- Unsearched height at 1440 px is under 35,000 px.
- The letter strip is visible at any scroll position.
- Arrow keys, Enter and a `data-letter` jump work as before, and all 1,163 terms are reachable.

## Risks
Browser find only sees rendered text, so late rendering would break it; `content-visibility: auto` is safer than building on demand. Shapes without words need the key to be noticed.
