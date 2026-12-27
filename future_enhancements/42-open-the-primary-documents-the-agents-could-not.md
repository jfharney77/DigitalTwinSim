# 42. Open the primary documents the agents could not

- **Category:** Content and provenance
- **Effort:** medium (about a week)
- **Status:** built for the NVIDIA twins 2026-11-27 — all twenty re-verified against primary documents, each with a `VERIFICATION.md`. Every pass found misattributed or unsupported sentences; three changed trace numbers (RTX 5090, DLSS, Jetson AGX Thor). The sixty Dell twins from the November rounds have not had a pass.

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
