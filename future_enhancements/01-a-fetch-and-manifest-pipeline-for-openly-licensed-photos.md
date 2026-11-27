# 01. A fetch-and-manifest pipeline for openly licensed photos

- **Category:** Real images
- **Effort:** medium (about a week)
- **Status:** built 2026-11-27 — `scripts/fetch_images.py`, `twinkit/images.py`, `docs/IMAGE_PIPELINE.md`; piloted on GPU (8 photos locked, 2 declined on provenance). Nine Dell-credited photos already in the repo have no recorded source or licence and sit on a named exemption list.

## Problem

Only PowerStore, Alienware and the GPU anatomy show a real photograph. Every other twin teaches from a schematic alone, and `RESEARCH_ASSETS.md` already lists candidate images per product that nobody has acted on. Adding photos by hand invites the two failures the repo has tests against elsewhere: an uncredited image and a hotlink that rots.

## Proposal

Add `scripts/fetch_images.py`, which reads a hand-written `images.json` per twin (source page URL, direct file URL, licence, author, required credit line, the anatomy region it illustrates), downloads each file once into `<Twin>/frontend/public/photos/`, converts it to WebP at two widths, and writes a `photos.lock.json` with the SHA-256, the fetch date and the licence text URL.

## Design notes

- Accept only licences on an allow-list: CC0, CC BY, CC BY-SA, public domain, and US-government work. Anything else is refused by the script, not by review.
- Wikimedia Commons is the first source: its API (`action=query&prop=imageinfo&iiprop=extmetadata`) returns licence, author and attribution as structured fields, so the manifest can be checked against the source instead of typed from memory.
- Images are stored locally and committed; nothing is hotlinked at runtime, which keeps the static `site/` build self-contained.
- The anatomy `Photo` model and `twinkit.tour.TourPhoto` already require a `credit`; the pipeline fills it from the manifest.

## Acceptance checks

- `python3 scripts/fetch_images.py --check` fails if a file on disk has no lock entry, a lock entry has no file, or a hash differs.
- A test asserts every photo's licence is on the allow-list and its credit string is non-empty and rendered in the built page.
- Running the script twice produces no diff.

## Risks and open questions

- Vendor product photos are rarely openly licensed; expect coverage to be uneven, and say so per twin instead of substituting a look-alike.
- CC BY-SA images oblige the derived WebP to carry the same licence; record that in the lock file.
