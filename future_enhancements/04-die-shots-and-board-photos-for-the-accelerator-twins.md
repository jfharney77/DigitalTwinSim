# 04. Die shots and board photos for the accelerator twins

- **Category:** Real images
- **Effort:** medium (about a week)
- **Status:** proposed

## Problem

The GPU anatomy page hotlinks die photographs from Wikimedia Commons, which works on a developer machine and breaks on the hosted site or when a file is renamed. The twenty NVIDIA twins and the Dell GPU servers have no real imagery at all.

## Proposal

Bring the existing die photos under the fetch pipeline as local, locked files, and extend the set: openly licensed die shots and board photographs for the parts the accelerator twins draw (H100, GB202, Grace, BlueField-3, ConnectX, Jetson modules).

## Design notes

- Search Commons categories for each part and record what was and was not found in each twin's README, in the same opened / second-hand / not found style the READMEs already use.
- Replace `anatomy.py`'s hotlinked URLs in `GPU/` with local paths; keep the credit lines byte-identical.
- Where no open image exists, link out to the vendor's page as a labelled external reference and ship no image.

## Acceptance checks

- `GPU/backend/tests/test_anatomy.py` forbids external photo URLs, as PowerStore's tests already do.
- The hosted build makes zero image requests to a third-party host (checked in `e2e/static_engine.check.mjs` by recording request URLs).

## Risks and open questions

- Many die shots online are a photographer's copyrighted work under a non-commercial licence; the allow-list will exclude them.
