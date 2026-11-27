# 49. Slim CLAUDE.md into per-directory guidance

- **Category:** Content and provenance
- **Effort:** medium (about a week)
- **Status:** built 2026-11-25 — root `CLAUDE.md` is under 300 lines (budget tested); 39 per-directory files and `docs/CLAUDE_REFERENCE.md` hold the rest, with no line dropped.

## Problem

`CLAUDE.md` is loaded into every session and has grown past a thousand lines, most of it per-twin detail that matters only when that twin is being edited. It costs context on every task and is hard to keep true.

## Proposal

Keep the root file to what applies everywhere, and move each twin's section into a `CLAUDE.md` in its own directory.

## Design notes

- Root keeps: the generated table, the shared mechanisms (leveling, tours, labs, static hosting, compose), invariants, and the list of things known to be broken.
- Per-directory files are loaded only when work happens there.
- A check keeps the root file under a stated line budget.

## Acceptance checks

- The root file is under 300 lines.
- Every twin's moved section is present in its directory and no content is dropped (a diff of concatenated text).

## Risks and open questions

- Cross-twin notes (the quartet, the name changes) belong to neither; keep a short root section for them.
