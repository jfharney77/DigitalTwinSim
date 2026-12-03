#!/usr/bin/env python3
"""Write each setup page's photo strip from its lock file.

The licensed-image pipeline (docs/IMAGE_PIPELINE.md) fetches what
``<Folder>/images.json`` names into ``<Folder>/photos/`` and records the caption
and the credit line in ``<Folder>/photos.lock.json``. This script copies those
two strings, byte for byte, into the three places a setup folder shows them:

* ``setup.html`` — the ``<section class="photos">`` strip between the lede and
  the diagram, or one line saying no openly licensed photograph was found;
* ``sources.json`` — one entry per photo (source page, licence, credit);
* ``README.md`` — the "## Photos" section, including what was declined.

Run it after ``python3 scripts/fetch_images.py CustomerSetup/<Folder>``:

    python3 CustomerSetup/scripts/photo_strip.py            # every folder
    python3 CustomerSetup/scripts/photo_strip.py --check    # fail if anything would change

It is idempotent, needs only the standard library, and never touches the
network. Alt text is hand-written: an ``alt`` already on a figure is kept, and a
new figure starts with the caption's first sentence.
"""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

SETUP_DIR = Path(__file__).resolve().parents[1]

START, END = "<!-- photos:start (CustomerSetup/scripts/photo_strip.py) -->", "<!-- photos:end -->"
README_START, README_END = "## Photos", "<!-- photos:end -->"
DIAGRAM = '  <div class="diagram">'

#: The one visible line a page with no photograph carries, per folder. A folder
#: not listed here gets the generic line. Both reading registers show it.
NO_PHOTO = {
    "generic": "No openly licensed photograph of this deployment was found, so the page shows only the drawing below.",
    "xAI-Colossus": "No openly licensed photograph of Colossus or of its Memphis site was found, so this page shows only the drawing below.",
    "TACC-Horizon": "No openly licensed photograph of Horizon or of a TACC machine room was found, so this page shows only the drawing below.",
    "RHB-Bank": "No openly licensed photograph of RHB's data centres or its recovery vault was found, so this page shows only the drawing below.",
    "Rackspace": "No openly licensed photograph of the Rackspace data centres behind this platform was found, so this page shows only the drawing below.",
    "F1Soft": "No openly licensed photograph of F1Soft's data centres was found, so this page shows only the drawing below.",
    "DoD-FortZero": "No openly licensed photograph of the assessed Fort Zero environment was found, so this page shows only the drawing below.",
    "Lambda-QuantumX-Photonics": "No openly licensed photograph of Lambda's AI factory or of the Q3450-LD switch was found, so this page shows only the drawing below.",
}


PENDING_LINE = ("An openly licensed photograph of this site has been chosen and is not fetched yet, "
                "so this page shows only the drawing below.")


def no_photo_line(folder: Path, manifest: dict) -> str:
    """The line for a page with no photo. ``pending`` in images.json holds
    entries that passed review but could not be downloaded (move them into
    ``images`` and run scripts/fetch_images.py); the line says so and does not
    claim that nothing was found."""
    if manifest.get("pending"):
        return PENDING_LINE
    return NO_PHOTO.get(folder.name, NO_PHOTO["generic"])


def _load(path: Path, default):
    return json.loads(path.read_text()) if path.exists() else default


def _files(entry: dict) -> tuple[dict, dict]:
    files = sorted(entry["files"], key=lambda f: f["width"])
    return files[0], files[-1]


def _first_sentence(text: str) -> str:
    return re.split(r"(?<=[.!?])\s", text.strip(), maxsplit=1)[0]


def strip_html(folder: Path, entries: list[dict], manifest: dict, old: str) -> str:
    if not entries:
        line = no_photo_line(folder, manifest)
        return f'{START}\n  <p class="photos-none">{html.escape(line, quote=False)}</p>\n  {END}'
    kept_alt = dict(re.findall(r'<figure class="photo">\s*<a href="photos/([a-z0-9-]+?)-\d+\.webp">\s*<img[^>]*?\balt="([^"]*)"', old))
    cls = "photos single" if len(entries) == 1 else "photos"
    out = [START, f'  <section class="{cls}" aria-label="Photographs of the site">']
    for e in entries:
        small, large = _files(e)
        alt = kept_alt.get(e["id"]) or html.escape(_first_sentence(e["caption"]), quote=True)
        srcset = ", ".join(f'{f["path"]} {f["width"]}w' for f in sorted(e["files"], key=lambda f: f["width"]))
        out += [
            '    <figure class="photo">',
            f'      <a href="{large["path"]}">',
            f'        <img src="{small["path"]}" srcset="{srcset}"',
            '             sizes="(max-width: 560px) 100vw, (max-width: 1100px) 50vw, 520px"',
            f'             width="{small["width"]}" height="{small["height"]}" loading="lazy" decoding="async"',
            f'             alt="{alt}" />',
            "      </a>",
            "      <figcaption>",
            f'        <span class="photo-caption">{html.escape(e["caption"], quote=False)}</span>',
            f'        <span class="photo-credit">Photo: <a href="{html.escape(e["source"]["page"])}">{html.escape(e["credit"], quote=False)}</a></span>',
            "      </figcaption>",
            "    </figure>",
        ]
    out += ["  </section>", f"  {END}"]
    return "\n".join(out)


def new_page(folder: Path, entries: list[dict], manifest: dict) -> str:
    page = (folder / "setup.html").read_text()
    block = strip_html(folder, entries, manifest, page)
    if START in page:
        return re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _m: block, page, count=1, flags=re.S)
    if DIAGRAM not in page:
        raise SystemExit(f"{folder.name}: no diagram block to put the photo strip before")
    return page.replace(DIAGRAM, f"  {block}\n\n{DIAGRAM}", 1)


def new_sources(folder: Path, entries: list[dict]) -> str:
    sources = [s for s in _load(folder / "sources.json", []) if "photo" not in s]
    for e in entries:
        _small, large = _files(e)
        sources.append({
            "url": e["source"]["page"],
            "title": e["source"].get("commons_title") or _first_sentence(e["caption"]),
            "publisher": "Wikimedia Commons" if e["source"]["kind"] == "commons" else e["author"],
            "dateAccessed": e["fetched"],
            "supports": [f"Photograph on the page: {e['caption']}"],
            "photo": e["id"],
            "file": large["path"],
            "licence": e["licence"]["name"],
            "licenceUrl": e["licence"].get("url") or e["licence"]["stated_at"],
            "author": e["author"],
            "credit": e["credit"],
        })
    return json.dumps(sources, indent=2, ensure_ascii=False) + "\n"


def readme_section(folder: Path, entries: list[dict], manifest: dict) -> str:
    lines = [README_START, ""]
    if entries:
        lines += [
            "Fetched by the licensed-image pipeline (`docs/IMAGE_PIPELINE.md`) from `images.json` into",
            "`photos/`; `photos.lock.json` records each source, licence and credit. Captions say what a",
            "photo shows and when, and what it does not show.",
            "",
        ]
        for e in entries:
            _small, large = _files(e)
            lines += [
                f"- `{large['path']}`: {e['caption']}",
                f"  Credit: {e['credit']}",
                f"  Licence: {e['licence']['name']}. Source: <{e['source']['page']}>",
            ]
    else:
        line = no_photo_line(folder, manifest)
        lines += [re.sub(r", so (this|the) page shows only the drawing below", "; `setup.html` shows only the drawing", line)]
    pending = manifest.get("pending", [])
    if pending:
        lines += ["", "Chosen and waiting to be fetched (`pending` in `images.json`; move each into `images`, then run",
                  "`python3 scripts/fetch_images.py CustomerSetup/" + folder.name + "` and `python3 CustomerSetup/scripts/photo_strip.py`):", ""]
        for e in pending:
            lines.append(f"- Pending, {e.get('commons') or e.get('source_page')}: {e.get('caption', '')}")
    declined = manifest.get("declined", [])
    if declined:
        lines += ["", "Looked at and not used (recorded under `declined` in `images.json`):", ""]
        for d in declined:
            where = d.get("commons") or d.get("source_page") or d.get("file_url")
            if not d.get("commons"):
                where = f"<{where}>"
            lines.append(f"- Declined, {where} (checked {d.get('checked', 'undated')}): {d['reason']}")
    lines += ["", README_END]
    return "\n".join(lines)


def new_readme(folder: Path, entries: list[dict], manifest: dict) -> str:
    readme = (folder / "README.md").read_text()
    section = readme_section(folder, entries, manifest)
    if README_START in readme:
        return re.sub(re.escape(README_START) + r".*?" + re.escape(README_END), lambda _m: section, readme, count=1, flags=re.S)
    m = re.search(r"^Sources.*$", readme, flags=re.M)
    if not m:
        return readme.rstrip("\n") + "\n\n" + section + "\n"
    return readme[: m.start()] + section + "\n\n" + readme[m.start():]


def main(argv: list[str]) -> int:
    check = "--check" in argv
    names = [a for a in argv if not a.startswith("--")]
    folders = sorted(p.parent for p in SETUP_DIR.glob("*/setup.html") if not names or p.parent.name in names)
    stale = []
    for folder in folders:
        entries = _load(folder / "photos.lock.json", {"images": []})["images"]
        manifest = _load(folder / "images.json", {})
        wanted = {
            folder / "setup.html": new_page(folder, entries, manifest),
            folder / "sources.json": new_sources(folder, entries),
            folder / "README.md": new_readme(folder, entries, manifest),
        }
        for path, text in wanted.items():
            if path.read_text() != text:
                stale.append(str(path.relative_to(SETUP_DIR)))
                if not check:
                    path.write_text(text)
    for s in stale:
        print(("stale   " if check else "wrote   ") + s)
    if not stale:
        print("photo strips are current")
    return 1 if (check and stale) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
