# The licensed-image pipeline

Third-party photographs reach a page by one route: a hand-written manifest
names the source, `scripts/fetch_images.py` checks the licence, downloads the
file once, converts it and writes a lock entry, and the component's data points
at the local file with the credit line the lock records. Nothing is hotlinked
at runtime, with one named exception ([Live pictures](#live-pictures)). `scripts/audit_images.py` re-validates every lock and renders
[`IMAGE_CREDITS.md`](../IMAGE_CREDITS.md).

| Piece | Path | Written by |
|---|---|---|
| Manifest | `<Component>/images.json`, `CustomerSetup/<Folder>/images.json` | a person |
| Image files | `<Component>/frontend/public/photos/<id>-<width>.webp` (`CustomerSetup/<Folder>/photos/…`) | `fetch_images.py` |
| Lock | `<Component>/photos.lock.json` | `fetch_images.py` |
| Credits | `IMAGE_CREDITS.md` | `audit_images.py` |
| Shared rules (allow-list, validation) | `twinkit/images.py` | — |
| Tests | `twinkit/tests/test_images.py` | — |

The `photos/` folder belongs to the pipeline: a file in it with no lock entry
is an error, and a fetch removes files the manifest no longer names. Commit the
manifest, the lock, the WebP files and `IMAGE_CREDITS.md` together.

## Commands

```
python3 scripts/fetch_images.py                # fetch whatever any manifest names and is not yet locked
python3 scripts/fetch_images.py GPU            # one directory
python3 scripts/fetch_images.py --check        # offline: manifest, lock and files agree
python3 scripts/fetch_images.py --refresh GPU  # ask the source again and re-download
python3 scripts/fetch_images.py --show GPU     # url, caption and credit of each locked image, ready to paste
python3 scripts/audit_images.py                # offline audit; rewrites IMAGE_CREDITS.md
python3 scripts/audit_images.py --check        # offline audit; fails if IMAGE_CREDITS.md is stale
python3 scripts/audit_images.py --online       # also re-query every source (scheduled CI job)
```

Converting needs Pillow with WebP support. The system Python on the machine
this was built on has it (Pillow 10.4.0). Where it is missing, do not install
into the system Python:

```
python3 -m venv tools/images/.venv
tools/images/.venv/bin/pip install -r tools/images/requirements.txt
tools/images/.venv/bin/python scripts/fetch_images.py
```

`--check`, `--show` and both audit modes use the standard library only.
Originals are cached in `tools/images/.cache/` (gitignored), so each is
downloaded once per machine. Requests carry the User-Agent
`DigitalTwinSim-image-fetch/1.0 (educational project)` and nothing personal.

## The allow-list, and why

`twinkit.images.classify_licence(name, code)` accepts four families and raises
`LicenceRefused` for everything else:

| Family | Examples | Attribution | Share-alike |
|---|---|---|---|
| `cc0` | CC0 | not required (still shown) | no |
| `pd` | Public domain, PD-USGov, PD-USGov-NASA | not required (still shown) | no |
| `cc-by` | CC BY, any version or port | required | no |
| `cc-by-sa` | CC BY-SA, any version or port | required | yes |

- **Non-commercial (NC) licences are refused.** The repo and its hosted site
  are not restricted to non-commercial use, and a reader may reuse them.
- **No-derivatives (ND) licences are refused.** Resizing and converting to
  WebP makes a derivative.
- **Everything else is refused**, including GFDL, "copyrighted free use",
  editorial photography and vendor copyright. The list is short on purpose:
  each family on it has terms the lock file can satisfy mechanically.
- When a source gives two licence fields (Commons' short name and its machine
  code), both must be allowed and they must agree.
- A refusal is an error from the script that names the image and the licence.
  Nothing is written for that image.

For share-alike licences the lock records `derived_licence_note`: the WebP is
offered under the same licence as the original. Every entry records
`modifications` ("Resized and converted to WebP; otherwise unaltered."), which
CC BY asks a reuser to state.

**The allow-list is necessary, not sufficient.** Commons records what an
uploader claimed. Two of the GPU twin's former hotlinks carried an allow-listed
tag that their own stated source contradicted, and were declined (see
`GPU/images.json`, `declined`). Read the Commons page before adding a file: an
author that is a company, an empty permission field, or a source page that says
"all rights reserved" means the tag is not to be trusted.

## The manifest

`images.json` holds `images` and, optionally, `declined`.

```json
{
  "images": [
    {
      "id": "gp100-package",
      "commons": "File:Nvidia@16nm@Pascal@GP100@Tesla P100@T Taiwan 1912A1 PN9G70.S6W GP100-897-A1 DSCx01@SWIR.jpg",
      "illustrates": "HBM stack regions (hbm-*) on the GH100, GA100, GB200, GB300 and MI300X floorplans",
      "caption": "HBM stacks flanking a GPU die on its silicon interposer — a Pascal GP100 package photographed in infrared."
    },
    {
      "id": "frontier-cabinets",
      "source_page": "https://example.gov/gallery/frontier",
      "file_url": "https://example.gov/gallery/frontier/cabinets.jpg",
      "licence": "PD-USGov",
      "licence_url": "https://www.usa.gov/government-works",
      "licence_page": "https://example.gov/gallery/terms",
      "author": "Example National Laboratory",
      "credit": "Example National Laboratory · public domain (US government work)",
      "illustrates": "the compute row on the setup page",
      "caption": "Cabinets on the machine-room floor."
    }
  ],
  "declined": [
    {
      "commons": "File:GA100 Die Shot.jpg",
      "reason": "Commons tags it CC BY 3.0; the source page it names says all rights reserved.",
      "checked": "2026-11-27"
    }
  ]
}
```

The second entry is an illustration of the format, not a real source.

Every image:

| Key | Meaning |
|---|---|
| `id` | lower-case letters, digits and hyphens; unique in the manifest; becomes the file name |
| `illustrates` | the anatomy region id(s) or the use the image serves; free text, required |
| `caption` | optional; copied into the lock so data and pages can take it from one place |

A **Wikimedia Commons** image adds only `commons` (the file title, with or
without `File:`) and optionally `source_page` (defaults to the file's Commons
page). Licence, author and attribution are **not typed**: the script reads them
from the Commons API (`action=query&prop=imageinfo&iiprop=extmetadata|url|size|sha1|mime`),
and a manifest that types them is rejected. The credit line is built as
`<author> · <licence short name> · Wikimedia Commons`, where the author is the
API's `Attribution` field if present and its `Artist` field otherwise.

**Any other source** must state `source_page`, `file_url`, `licence`,
`licence_url`, `licence_page` (the page that states the licence — one you have
opened and read), `author` and `credit` (the exact line to render). All URLs
are `https`.

`declined` records a source somebody looked at and decided against, with the
reason and the date. It keeps the next person from adding it again: an image
whose source is listed there is an error.

## The lock

`photos.lock.json` is written by the script and never edited by hand.

```json
{
  "version": 1,
  "directory": "GPU",
  "generated_by": "scripts/fetch_images.py",
  "images": [
    {
      "id": "rx7900xtx-card",
      "illustrates": "The Navi 31 die as a whole (the card it ships in)",
      "caption": "A Radeon RX 7900 XTX — the Navi 31 package lives under this cooler.",
      "source": {
        "kind": "commons",
        "page": "https://commons.wikimedia.org/wiki/File:Sapphire_AMD_Radeon_RX_7900_XTX.jpg",
        "commons_title": "File:Sapphire AMD Radeon RX 7900 XTX.jpg",
        "file_url": "https://upload.wikimedia.org/…/Sapphire_AMD_Radeon_RX_7900_XTX.jpg",
        "original_author_source": "Photo by User:geni",
        "width": 5956, "height": 3728, "bytes": 3475297, "mime": "image/jpeg",
        "sha1": "…", "sha256": "…"
      },
      "licence": {
        "family": "cc-by-sa", "name": "CC BY-SA 4.0", "code": "cc-by-sa-4.0",
        "url": "https://creativecommons.org/licenses/by-sa/4.0",
        "share_alike": true, "attribution_required": true,
        "stated_at": "https://commons.wikimedia.org/wiki/File:Sapphire_AMD_Radeon_RX_7900_XTX.jpg"
      },
      "author": "Geni",
      "credit": "Geni · CC BY-SA 4.0 · Wikimedia Commons",
      "modifications": "Resized and converted to WebP; otherwise unaltered.",
      "derived_licence_note": "The WebP files are resized copies of a work under CC BY-SA 4.0 and are offered under the same licence, CC BY-SA 4.0.",
      "fetched": "2026-11-27",
      "converted_with": "Pillow 10.4.0, WebP quality 82",
      "files": [
        {"path": "frontend/public/photos/rx7900xtx-card-640.webp", "url": "/photos/rx7900xtx-card-640.webp",
         "width": 640, "height": 401, "bytes": 0, "sha256": "…"},
        {"path": "frontend/public/photos/rx7900xtx-card-1600.webp", "url": "/photos/rx7900xtx-card-1600.webp",
         "width": 1600, "height": 1001, "bytes": 0, "sha256": "…"}
      ]
    }
  ]
}
```

- `source.sha256` is the hash of the original as downloaded; for Commons the
  download is also verified against the SHA-1 the API reports.
- `files` holds one WebP per target width (640 and 1600 px). Nothing is
  upscaled: an original narrower than a target is emitted once at its own
  width, and the file is named for the width it actually has.
- `files[].path` is relative to the directory that owns the lock;
  `files[].url` is the string data or a page uses.
- `credit` is the exact line to render, byte for byte.
- `fetched` is the date of the first fetch that produced these bytes. A
  `--refresh` that yields the same bytes keeps it.

**Idempotent.** An image whose manifest source is unchanged and whose files are
on disk with the recorded hashes is skipped without touching the network, so a
second run produces no diff.

## Adding an image

1. Find the file and **read its page**: who made it, what licence the page
   states, and whether the stated source agrees.
2. Add an entry to `<Component>/images.json` (create the file if it is the
   component's first).
3. `python3 scripts/fetch_images.py <Component>`. A refusal stops here.
4. `python3 scripts/fetch_images.py --show <Component>` and paste the `url`,
   `caption` and `credit` into the component's data (next section).
5. `python3 scripts/audit_images.py` to refresh `IMAGE_CREDITS.md`.
6. `python -m pytest -q twinkit/tests/test_images.py`, then the component's own
   tests and frontend build.

Where no openly licensed image exists, ship none: keep the schematic, and link
the vendor's page as a labelled source. Do not substitute a look-alike.

## How data references a photo

Two models carry photographs, and both require a credit:

- the anatomy **`Photo`** model in each component's `backend/app/` (`url`,
  `caption`, `credit`), attached to a map and to regions;
- **`twinkit.tour.TourPhoto`** (`id`, `url`, `caption`, `credit`), listed in
  `Tour.photos` and shown by a step through `photo_id`.

Both take **string literals copied from the lock**:

```python
_PHOTOS = "/photos"          # frontend/public/photos, locked in GPU/photos.lock.json

P_RX7900_CARD = Photo(
    url=f"{_PHOTOS}/rx7900xtx-card-1600.webp",
    caption="A Radeon RX 7900 XTX — the Navi 31 package lives under this cooler.",
    credit="Geni · CC BY-SA 4.0 · Wikimedia Commons",
)
```

They are literals, not a read of the lock at import, because the hosted site
runs `backend/app/` in the browser from a bundle that carries nothing outside
that folder. The copy cannot drift: `twinkit/tests/test_images.py` imports
every component's `anatomy`, `tour` and `media` modules, finds each image
reference, and fails unless it

- starts with `/` (no scheme, no host: **nothing is hotlinked at runtime**),
- names a file that exists under the component's `frontend/public/`,
- and, for a raster file, has a lock entry whose `credit` equals the credit the
  data renders.

The URL is root-absolute (`/photos/…`) because Vite serves `public/` at the
root; `scripts/build_static.py` makes it relative for the hosted site, as it
already does for every public asset. Use the 1600 px file for a figure and the
640 px file for a thumbnail or a card. The frontends already render
`photo.credit` beside every image (`AnatomyPage.tsx`'s `PhotoCard`,
`TourPlayer`'s `tour-credit`); a new surface that shows a photo must render the
credit too.

A static page folder (`CustomerSetup/<Folder>/`) has no frontend: its files land
in `CustomerSetup/<Folder>/photos/` and the page links `photos/<file>`. The
credit goes in the page's HTML beside the image. Build scripts that assemble
pages (a gallery, for instance) can read locks instead of copying strings:

```python
from twinkit import images
images.photo(ROOT, "GPU", "rx7900xtx-card")            # {"url", "caption", "credit"}, largest file
images.photo(ROOT, "GPU", "rx7900xtx-card", "small")   # the 640 px file
images.lock_entries(ROOT)                              # every (layout, entry) in the repo
```

An image shown from another directory is copied there by listing it in that
directory's own `images.json`; the cache makes the second fetch free, and each
directory's lock then covers the files it serves.

**Line drawings redrawn from a manual** (`future_enhancements/08`) are this
repo's own SVGs under `frontend/public/lineart/`, generated by the component's
pure `backend/app/line_art.py` and shown as tabs in `PhotoKey`. Each credit
starts "Redrawn for this teaching tool from Figure …", names the manual and
ends "Not a Dell drawing."; the component's `tests/test_line_art.py` requires
the file to be byte-identical to the generator's output and to embed nothing.
A vendor's own figure is never committed without a permission recorded in
`future_enhancements/assets/line_art_requests.md`. `DellPowerStore` is the
only twin with one.

**Drawings are not photographs.** An `.svg` schematic made for this repo needs
no lock entry; it is credited in the data that shows it ("Illustration for this
teaching tool; not a Dell product image."). The tests still require it to be
local and to exist.

## Live pictures

One kind of picture is remote on purpose: the vendor's own labelled figure of
the inside of a machine, shown beside the twin's drawing. It belongs to the
vendor, so it is not downloaded, converted or stored. The page asks the
vendor's server for it each time, credits it and links the page it came from.

| Piece | Where |
|---|---|
| Data | `live_pictures` on the anatomy (`twinkit.poweredge.LivePicture`, always `live: true`) |
| Component | `LiveCompare` in `packages/twin-ui/src/components/livecompare/` |
| Allowed hosts | `LIVE_PICTURE_HOSTS` in `twinkit/poweredge.py`: `dl.dell.com` and nothing else |
| Browser run | `livePictureHosts` in the twin's `smoke.json`; the host must also be in `LIVE_HOSTS` in `e2e/smoke.spec.ts` |
| Tests | `twinkit/tests/test_live_pictures.py`, `packages/twin-ui/test/dom/LiveCompare.test.tsx` |

What that means in practice:

- The rule that nothing is hotlinked still holds for every other image. The
  image scan skips an object only when its `live` field is exactly `true`.
- A copy of a live picture in the repo fails a test, by file name.
- If the picture does not load, the page says so and the drawing stands alone.
  Dell can move or withdraw a figure at any time, and then the twin loses its
  comparison until the address is updated.
- A reader's browser contacts Dell's server when the page opens. The request
  carries no referrer.
- A page served with a `Cross-Origin-Embedder-Policy` header would block the
  picture. No server in this repo sends one; do not add it.
- Checked on 2026-12-25 in a hosted browser: three of the figures loaded inside
  a page on another site, and failed on one site whose cause was not confirmed.

## The audit

Offline, on every run of the root suite and in `audit_images.py`:

- every file a lock names exists and hashes to the recorded SHA-256;
- every licence is on the allow-list and matches its recorded family;
- every credit is non-empty; every share-alike entry carries its note;
- no file sits in a `photos/` folder without a lock entry;
- every manifest entry is fetched and agrees with its lock;
- `IMAGE_CREDITS.md` is current.

Online (`audit_images.py --online`), in the scheduled `image-audit` job in
`.gitlab-ci.yml` and never on a merge request, so an outside site being down
cannot block a commit. Each Commons file is looked up again and reported if it
has vanished, changed licence or attribution, been replaced by different bytes,
or been filed under a deletion, copyright-violation or missing-permission
category. For other sources, the source page and the licence page must still
resolve and the licence page must still name the licence. The job prints what
it found and exits non-zero. **It deletes nothing**: a person decides whether
to replace the image, remove it, or record that the licence already granted is
irrevocable and keep it.

## Photos that predate the pipeline

Nine local photographs shipped before this existed, credited to Dell, with no
source page or licence on record. They are listed by path in
`PROVENANCE_UNRECORDED` in `twinkit/tests/test_images.py`. Being on that list
is not clearance. An entry leaves it by gaining a manifest entry with a real
source and an allow-listed licence, or by being removed from the twin. A new
raster file under any `frontend/public/` that is neither locked nor on the list
fails the suite, and the list is not for new images.

## What is not done

- The audit does not look for the credit in built HTML. Credits reach the page
  through the API payload; the test compares the payload's source data to the
  lock instead.
- The check for third-party image requests (`e2e/smoke.spec.ts` on every
  route, `e2e/static_pages.check.mjs` on the static pages) passes on a hosted
  build of four twins; the full hosted build has not been swept with it.
- `srcset` is not wired: both widths ship, and the data names one.
