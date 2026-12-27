# TI-100 DellPowerEdgeR670: a second network card stops bytes crossing the processors only if each card serves its own socket's drives

- **Category:** Correctness
- **Priority:** P1
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The trace says a card on each processor takes cross-socket traffic to zero. That holds only when requests arrive on the card local to
the data. With data striped over all drives and clients on either port, two cards still send half the bytes across. With one card and
data kept on its own socket, nothing crosses at all. Placement is the variable the twin does not show.

## Current state
`DellPowerEdgeR670/backend/app/engine.py`, `flow()`: the docstring says a card "serves the drives on its own processor first", but
`crossing_share` is the share of drives on sockets with no card. So one card gives 50 % although the local 11 drives (173 GB/s at x4)
could fill its 50 GB/s alone, and two cards give 0 although nothing states where requests arrive.
`README.md` says "spread evenly over the drives", which matches the one-card figure, not the two-card one.

## Proposed design
Engine: `placement` argument with three values:
- `striped`: every read touches all drives, cards chosen at random: crossing = 50 % with one card and 50 % with two.
- `aligned`: each card serves only its socket's drives (today's two-card figure): 0 with two cards.
- `local`: data kept on the socket of the only card: 0 with one card, while the other socket's drives idle.
`crossing = served x sum over cards (card share x share of that request's drives on the other socket)`.
The default trace keeps steps 0 to 5 (striped, one card). Step 6 is relabelled "a second card, and each serves its own drives", and a new
step shows the same hardware striped at 50 GB/s crossing out of 100.
UI: a three-way switch on the lane map; `GET /api/order?placement=`.

## Implementation steps
1. Rewrite `flow`, fix the docstring, add invariants per placement.
2. Add the step, update tour script and question for `half-the-bytes-cross`, prose at five levels.
3. Accept the digest (the default trace gains a step and its two-card claim changes).

## Acceptance criteria
- Striped: crossing percent is 50 with one card and with two.
- Aligned with two cards and local with one card: 0.
- `local` reports the other socket's drives as not contributing to the read.
- Crossing never exceeds served.
- No step or tour sentence says a second card alone stops the crossing.

## Sources to confirm
- None new from Dell. The drive-to-processor wiring stays the twin's assumption, and the card rate stays illustrative.
- UPI capacity remains unmodelled; do not call 50 GB/s a bottleneck.

## Risks
- Multipath network stacks can steer a request to the near port; say "aligned" is what that software has to achieve.
- The course may quote the crossing figures; search `Learn/course.js` for the twin.
