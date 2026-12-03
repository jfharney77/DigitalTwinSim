# 08. Vendor line art as service-view references

- **Category:** Real images
- **Effort:** medium (about a week)
- **Status:** built for one twin 2026-12-03 — `DellPowerStore` shows front and rear line drawings as tabs in `PhotoKey`, redrawn from Figures 1 and 5 of the PowerStore Hardware Information Guide, which was opened as a PDF. `assets/line_art_requests.md` lists the figures and holds the request text. **The request has not been sent** and no permissions contact is confirmed. No redraw ships for the R760 or the Alienware: Dell's site refused their manuals (HTTP 403), so nobody has seen the figures a redraw would follow.

## Problem

`RESEARCH_ASSETS.md` notes that Dell's owner's manuals contain clean line drawings of interiors and names them the safest image to add, but that the licence needs permission. The question has sat unanswered since July 2026.

## Proposal

Resolve it: write to the vendor's permissions contact for the specific figures, and in the meantime build the feature against the repo's own redrawn line art so it does not wait on a reply.

## Design notes

- List the exact figures wanted (manual title, figure number, page) in `future_enhancements/assets/line_art_requests.md` so the request is one email.
- Redraw in the house style as SVG, labelled "redrawn from" with the manual cited; a redraw of a functional layout is the repo's own work, but keep it visibly a schematic.
- Show the line art as a third tab beside photo and schematic in the `PhotoKey` component (spec 02).

## Acceptance checks

- No vendor-authored figure is committed without a recorded written permission.
- Each redrawn figure cites its source manual and states it is a redraw.

## Risks and open questions

- Permission may never arrive; the redraw path must stand on its own.
