# 31. Ask the twin a question

- **Category:** Teaching
- **Effort:** large (several weeks)
- **Status:** built 2026-12-05 on three pilots, live evaluation not run — `twinkit/ask.py`, `AskPanel` in `packages/twin-ui`, adopted on DellPowerStore, DellPowerEdgeR760 and DellIR7000. Off unless `ANTHROPIC_API_KEY` is set, hidden on the static site, sends only the twin's content and the question. `scripts/eval_ask.py` has never been run against the real API: no key was available.

## Problem

A reader who does not follow a step can only re-read it at another level. There is no way to ask why the counter stayed at zero or what would change with a different part.

## Proposal

Add an optional assistant panel that answers from the twin's own data: the current trace step, the anatomy, the catalog and the README's sourced and illustrative split.

## Design notes

- Call the Claude API from a small optional backend route with the twin's data as context; the feature is off unless a key is configured, and the static site hides it.
- The system prompt requires every answer to cite the trace step or source it rests on, and to say when a figure is illustrative.
- Send only the twin's content and the question; no user identifiers.

## Acceptance checks

- With no key configured the panel does not render and no request is made.
- A fixed set of questions per twin is answered with a citation to an existing step id (an evaluation script).

## Risks and open questions

- An assistant can state an illustrative number as fact; the labelling rule must be in the prompt and tested.
