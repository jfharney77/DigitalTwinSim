# 06. A licence, credit and link-rot auditor

- **Category:** Real images
- **Effort:** small (a day or two)
- **Status:** built 2026-11-27 — `scripts/audit_images.py` (`--check`, `--online`), root `IMAGE_CREDITS.md`, and a scheduled `image-audit` CI job. The pipeline schedule still has to be created in GitLab; the audit does not yet look for credits in built HTML.

## Problem

Once the repo ships third-party images, it owes each author a credit for as long as the image is served, and source pages disappear. Nothing currently re-checks an image after the day it was added.

## Proposal

Add `scripts/audit_images.py` and a scheduled CI job that re-validates every lock entry: the file hash, the presence of the credit in the built HTML, and that the source page still resolves and still states the recorded licence.

## Design notes

- Network checks run on a schedule, never on merge requests, so an outside site being down cannot block a commit.
- A source page that has gone or changed licence opens an issue listing the image and the twins that use it; it does not delete anything.
- Generate one `IMAGE_CREDITS.md` at the repo root generated from all lock files.

## Acceptance checks

- `IMAGE_CREDITS.md` is current (`--check` in CI).
- A deliberately corrupted lock entry in a test fixture is reported.

## Risks and open questions

- Commons pages rate-limit; cache responses and back off.
