# 42. Open the primary documents the agents could not

- **Category:** Content and provenance
- **Effort:** medium (about a week)
- **Status:** partly built 2026-11-25 — five twins re-verified against primary documents (Kyber 800 VDC, RTX 5090, IGX, Quantum-X Photonics, NIM), each with a `VERIFICATION.md`. The other fifteen NVIDIA twins and the Dell rounds have not had a pass.

## Problem

The build agents reported the documents they failed to open, and several are the primary source for a twin's central claim: NVIDIA's 800 VDC white paper, the PCI-SIG CEM specification for the sense pins, the IGX Thor safety brief, the XDR switch manual, and current NIM profile pages.

## Proposal

Run a verification pass per twin: obtain each unopened primary source, check every claim that depended on it, and correct the twin.

## Design notes

- Collect the list from the READMEs' "not opened" sections into one tracking table.
- For each, record the outcome: confirmed, corrected, or still unavailable.
- Paywalled specifications stay "not read"; say so and keep the second-hand label.

## Acceptance checks

- Every item in the table has an outcome and a date.
- Any claim that changed updates the engine, its tests and the course pins together.

## Risks and open questions

- Some corrections will change a hero number and ripple into `Learn/`.
