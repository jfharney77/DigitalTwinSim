# Vetted NVIDIA twin photos that could not be downloaded

On 2026-11-30 an agent selected and read the Wikimedia Commons pages for twenty
openly licensed images across fifteen NVIDIA twins. Wikimedia then refused every
download of an original file (HTTP 429, with a message telling clients to use
thumbnails at its standard sizes), so none of these is in the repo. The
selections are kept here so the vetting is not redone.

- `manifests/<Twin>.images.json` — the manifest to copy to `<Twin>/images.json`.
- `prelock/` — credits and URLs computed with the pipeline's own functions, for
  reference only. A real lock comes from `scripts/fetch_images.py`.
- `wiring/` — the agent's one-off scripts that add the `TourPhoto`, the step's
  `photo_id`, the README section and the smoke route. They were written for a
  single use: read them before running, and note `readme.py` executes on import.

To apply one twin once downloads work: copy its manifest, run
`python3 scripts/fetch_images.py <Twin>`, wire the photo into `tour.py` (and the
anatomy region where the model has a `photo` field), relax that twin's
"no photos ship" assertions in `test_anatomy.py` and its README line, add a
`tour-photo` smoke route, then run `python3 scripts/audit_images.py`.

Every candidate is a predecessor, a sibling part or generic hardware unless its
caption says otherwise; the captions in the manifests state exactly what each
shows. Fetch one image at a time and do not retry in a loop.
