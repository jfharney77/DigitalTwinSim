# 04. Die shots and board photos for the accelerator twins

- **Category:** Real images
- **Effort:** medium (about a week)
- **Status:** built 2026-12-03 — GPU's photos are local and locked and its test forbids hotlinks; fifteen NVIDIA twins and the XE9680, XE9685L and XE9712 carry locked images, and every accelerator README records what was found. `e2e/smoke.spec.ts` fails any route, hosted or not, that asks another host for an image, and `e2e/static_pages.check.mjs` does the same for the index, the course and every customer-setup page. Both pass on a hosted build of four twins (GPU, PowerStore, PERC 13, Grace CPU) and all ten customer-setup pages; the full 109-twin hosted build has not been swept.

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
