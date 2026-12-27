# 28. A glossary and a search across every twin

- **Category:** Teaching
- **Effort:** medium (about a week)
- **Status:** built 2026-12-05 — `term()` in `twinkit/glossary.py`, `scripts/gen_glossary.py` (`--check`, `--conflicts`), `glossary.html` with in-browser search, `twinkit/tests/test_glossary.py`. 1,128 terms: 345 marked at source across the 90 narrative twins, 783 harvested from the text and labelled so. The search index covers reading level 3 only, and the harvest still admits some model names.

## Problem

Each twin spells out its vocabulary on first use, so the same term is defined ninety times in ninety places and cannot be looked up. A reader who meets "busbar" in one twin has no way to find where else it matters.

## Proposal

Build a glossary from the twins' own text and a static search index over overviews, trace steps, catalog entries and tour scripts.

## Design notes

- Mark definitions at source with a light helper (`term("busbar", "...")`) that returns the text unchanged, as `L(...)` does, and registers the term.
- Generate `glossary.json` and a prebuilt index at site-build time; search runs in the browser with no server.
- Each entry lists the twins and steps where the term appears, as deep links.

## Acceptance checks

- Two twins defining one term differently is reported by a test.
- Search returns a result for every glossary term.

## Risks and open questions

- Wrapping existing prose is a large mechanical edit; do it family by family.
