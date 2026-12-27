# 23. Export a tour as a video or animated image

- **Category:** Visual
- **Effort:** medium (about a week)
- **Status:** built 2026-12-03, recorded for one twin — `scripts/record_tour.sh <Twin>` (`record_tour.mjs`) writes `media/<Twin>/tour.webm`, `signature.webp` and `tour.json`; `media/` is gitignored and `build_site.sh` publishes it when present. The page runs on Playwright's fake clock, advanced one frame at a time, with CSS transitions off; `--verify` records the signature loop twice and requires identical frames. Run in full on `DellPowerStore` only: 224.5 s of video for a 224.0 s tour, a 59 kB loop. **Not done:** no loop is embedded in any README or course module, because the media is not in the repository and an embed would be a broken image there; and PowerStore's loop has only two distinct frames, a cut between steps, not a moving camera.

## Problem

A tour can be watched only by someone who has the twin running. It cannot be embedded in a slide, a README or a message.

## Proposal

Add `scripts/record_tour.sh <Twin>`: Playwright plays the tour at a fixed viewport with captions on and records it to WebM, with a short looping version of the signature step as a GIF or animated WebP.

## Design notes

- Drive the player through a deterministic clock (advance by fixed frames) so two recordings of one tour are identical.
- Narration is off in recordings; captions carry the script.
- Embed each twin's signature loop at the top of its README and in the course module that teaches it.

## Acceptance checks

- A recording's length is within a second of the tour's stated duration.
- The signature loop is under 3 MB.

## Risks and open questions

- Recorded media is large; keep it out of git with a generated, gitignored `media/` and publish it with the site.
