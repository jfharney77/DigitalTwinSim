"""The licensed-image pipeline's offline half: allow-list, lock files, credits.

Third-party photographs ship as local files with a lock entry that records
where each came from, under what licence, and the exact credit line to render.
This module is the part of that pipeline that needs no network and nothing
outside the standard library, so the root test suite, ``scripts/fetch_images.py``
and ``scripts/audit_images.py`` all share one definition of:

* which licences may ship (:func:`classify_licence`, :class:`LicenceRefused`);
* where a directory's manifest, lock and image files live (:func:`layout`);
* what a valid lock entry is (:func:`validate_lock`);
* how ``IMAGE_CREDITS.md`` is rendered (:func:`render_credits`).

The whole story, with a worked example, is ``docs/IMAGE_PIPELINE.md``.
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import re
from dataclasses import dataclass
from typing import Any, Iterator

MANIFEST_NAME = "images.json"
LOCK_NAME = "photos.lock.json"
LOCK_VERSION = 1
CREDITS_NAME = "IMAGE_CREDITS.md"

#: File types the pipeline treats as photographs. An ``.svg`` is a drawing made
#: for this repo and is credited in the data that shows it, with no lock entry.
RASTER_SUFFIXES = frozenset({".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif"})

#: Widths (CSS pixels) each photo is converted to. Never upscaled: an original
#: narrower than a target is emitted once at its own width.
WIDTHS = (640, 1600)

ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")

#: Directories that hold manifests one level below themselves
#: (``CustomerSetup/<Folder>/images.json``) besides ``<Component>/images.json``.
NESTED_HOSTS = ("CustomerSetup",)

_SKIP_DIRS = frozenset({"node_modules", "site", "dist", "dist-static", ".venv", ".git"})


# --- the allow-list -----------------------------------------------------------


class LicenceRefused(ValueError):
    """The licence is not one this repo may ship a converted copy under."""


@dataclass(frozen=True)
class Licence:
    family: str                 # "cc0" | "pd" | "cc-by" | "cc-by-sa"
    share_alike: bool
    attribution_required: bool


_FAMILIES = {
    "cc0": Licence("cc0", share_alike=False, attribution_required=False),
    "pd": Licence("pd", share_alike=False, attribution_required=False),
    "cc-by": Licence("cc-by", share_alike=False, attribution_required=True),
    "cc-by-sa": Licence("cc-by-sa", share_alike=True, attribution_required=True),
}

ALLOWED_FAMILIES = tuple(_FAMILIES)

_CC_BY_SA = re.compile(r"^cc-by-sa(-\d+(\.\d+)?)?(-[a-z-]+)?$")
_CC_BY = re.compile(r"^cc-by(-\d+(\.\d+)?)?(-[a-z-]+)?$")


def _normalise(name: str) -> str:
    s = name.strip().lower()
    s = s.replace("creative commons", "cc")
    s = s.replace("attribution", "by").replace("sharealike", "sa").replace("share alike", "sa")
    s = s.replace("share-alike", "sa")
    s = re.sub(r"[\s_/]+", "-", s)
    return re.sub(r"-+", "-", s).strip("-")


def _classify_one(name: str) -> Licence:
    s = _normalise(name)
    if not s:
        raise LicenceRefused("no licence stated")
    tokens = set(re.split(r"[^a-z0-9]+", s))
    if "nc" in tokens or "noncommercial" in s or "non-commercial" in s:
        raise LicenceRefused(
            f"{name!r} is a non-commercial (NC) licence; only CC0, public domain, "
            "CC BY and CC BY-SA may ship"
        )
    if "nd" in tokens or "noderiv" in s or "no-deriv" in s:
        raise LicenceRefused(
            f"{name!r} is a no-derivatives (ND) licence, and the WebP conversion "
            "is a derivative"
        )
    if "cc0" in tokens or s in ("cc-zero", "cc-0"):
        return _FAMILIES["cc0"]
    if s.startswith("public-domain") or s == "pd" or s.startswith("pd-") or s.startswith("cc-pd"):
        return _FAMILIES["pd"]
    if _CC_BY_SA.match(s):
        return _FAMILIES["cc-by-sa"]
    if _CC_BY.match(s):
        return _FAMILIES["cc-by"]
    raise LicenceRefused(
        f"{name!r} is not on the allow-list (CC0, public domain including "
        "PD-USGov, CC BY, CC BY-SA)"
    )


def classify_licence(name: str | None, code: str | None = None) -> Licence:
    """Return the allow-listed family of a licence, or raise :class:`LicenceRefused`.

    ``name`` is the human name ("CC BY-SA 4.0", "Public domain"); ``code`` is
    the machine name when the source gives one (Commons' ``cc-by-sa-4.0``,
    ``pd``). Every name given must be allowed and they must agree, so a source
    whose two fields disagree is refused instead of read charitably.
    """
    given = [n for n in (name, code) if n and n.strip()]
    if not given:
        raise LicenceRefused("no licence stated")
    found = [_classify_one(n) for n in given]
    if len({f.family for f in found}) > 1:
        raise LicenceRefused(f"licence fields disagree: {given!r}")
    return found[0]


def share_alike_note(licence_name: str) -> str:
    return (
        f"The WebP files are resized copies of a work under {licence_name} and "
        f"are offered under the same licence, {licence_name}."
    )


MODIFICATIONS = "Resized and converted to WebP; otherwise unaltered."


# --- where things live --------------------------------------------------------


@dataclass(frozen=True)
class Layout:
    """One directory that owns a manifest, a lock and a folder of image files."""

    root: pathlib.Path          # repo root
    directory: pathlib.Path     # <Component>/ or CustomerSetup/<Folder>/

    @property
    def name(self) -> str:
        return self.directory.relative_to(self.root).as_posix()

    @property
    def manifest(self) -> pathlib.Path:
        return self.directory / MANIFEST_NAME

    @property
    def lock(self) -> pathlib.Path:
        return self.directory / LOCK_NAME

    @property
    def has_frontend(self) -> bool:
        return (self.directory / "frontend").is_dir()

    @property
    def photos_dir(self) -> pathlib.Path:
        """``frontend/public/photos/`` for a component, ``photos/`` for a page folder."""
        if self.has_frontend:
            return self.directory / "frontend" / "public" / "photos"
        return self.directory / "photos"

    def url_for(self, filename: str) -> str:
        """The URL the data (or the HTML page) uses for a file in ``photos_dir``.

        A component's frontend serves ``public/`` at its root, so the URL is
        root-absolute (``/photos/x.webp``; the static build makes it relative).
        A static page folder links its own sibling directory (``photos/x.webp``).
        """
        return f"/photos/{filename}" if self.has_frontend else f"photos/{filename}"


def layout(root: pathlib.Path, directory: pathlib.Path | str) -> Layout:
    root = pathlib.Path(root).resolve()
    d = pathlib.Path(directory)
    return Layout(root, (d if d.is_absolute() else root / d).resolve())


def _candidate_dirs(root: pathlib.Path) -> Iterator[pathlib.Path]:
    for d in sorted(root.iterdir()):
        if not d.is_dir() or d.name.startswith(".") or d.name in _SKIP_DIRS:
            continue
        yield d
        if d.name in NESTED_HOSTS:
            yield from (s for s in sorted(d.iterdir()) if s.is_dir())


def discover(root: pathlib.Path | str) -> list[Layout]:
    """Every directory with a manifest, a lock, or a pipeline-owned photos folder."""
    root = pathlib.Path(root).resolve()
    found = []
    for d in _candidate_dirs(root):
        lay = Layout(root, d)
        if lay.manifest.exists() or lay.lock.exists() or lay.photos_dir.is_dir():
            found.append(lay)
    return found


# --- lock files ---------------------------------------------------------------


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: pathlib.Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def dump_json(data: Any) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def load_lock(lay: Layout) -> dict[str, Any]:
    if not lay.lock.exists():
        return {"version": LOCK_VERSION, "directory": lay.name, "images": []}
    return load_json(lay.lock)


def lock_entries(root: pathlib.Path | str) -> list[tuple[Layout, dict[str, Any]]]:
    """Every lock entry in the repo, with the layout that owns it."""
    out = []
    for lay in discover(root):
        if lay.lock.exists():
            out.extend((lay, e) for e in load_lock(lay).get("images", []))
    return out


def photo(root: pathlib.Path | str, directory: str, image_id: str, width: str = "large") -> dict[str, str]:
    """``{"url", "caption", "credit"}`` for one locked image, for build scripts.

    ``width`` is ``"large"``, ``"small"`` or a pixel width. Component data
    (``anatomy.py``, ``tour.py``) writes these strings as literals instead of
    calling this — the backend bundle that runs in the browser carries
    ``backend/app/`` only — and ``twinkit/tests/test_images.py`` holds the
    literals equal to the lock.
    """
    lay = layout(pathlib.Path(root), directory)
    for e in load_lock(lay).get("images", []):
        if e["id"] == image_id:
            files = sorted(e["files"], key=lambda f: f["width"])
            if width == "large":
                chosen = files[-1]
            elif width == "small":
                chosen = files[0]
            else:
                chosen = next(f for f in files if f["width"] == int(width))
            return {"url": chosen["url"], "caption": e.get("caption") or "", "credit": e["credit"]}
    raise KeyError(f"{directory}: no locked image {image_id!r}")


_REQUIRED = ("id", "illustrates", "source", "licence", "author", "credit", "fetched", "files")


def validate_entry(lay: Layout, entry: dict[str, Any], *, hashes: bool = True) -> list[str]:
    """Problems with one lock entry: shape, allow-list, credit, files, hashes."""
    where = f"{lay.name}: {entry.get('id', '<no id>')}"
    problems = [f"{where}: lock entry has no {k!r}" for k in _REQUIRED if k not in entry]
    if problems:
        return problems
    if not ID_RE.match(entry["id"]):
        problems.append(f"{where}: id must match {ID_RE.pattern}")
    lic = entry["licence"]
    try:
        family = classify_licence(lic.get("name"), lic.get("code"))
    except LicenceRefused as exc:
        problems.append(f"{where}: {exc}")
        family = None
    if family is not None:
        if lic.get("family") != family.family:
            problems.append(f"{where}: recorded family {lic.get('family')!r}, licence reads as {family.family!r}")
        if family.share_alike and not (entry.get("derived_licence_note") or "").strip():
            problems.append(f"{where}: share-alike licence but no derived_licence_note")
    if not (lic.get("url") or "").startswith("https://"):
        problems.append(f"{where}: licence has no https url")
    if not (lic.get("stated_at") or "").startswith("https://"):
        problems.append(f"{where}: no record of the page that states the licence")
    if not (entry["credit"] or "").strip():
        problems.append(f"{where}: empty credit line")
    src = entry["source"]
    if not (src.get("page") or "").startswith("https://"):
        problems.append(f"{where}: no source page")
    if not re.fullmatch(r"[0-9a-f]{64}", src.get("sha256") or ""):
        problems.append(f"{where}: no SHA-256 of the original")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", entry["fetched"] or ""):
        problems.append(f"{where}: fetched must be a YYYY-MM-DD date")
    if not entry["files"]:
        problems.append(f"{where}: no files")
    for f in entry["files"]:
        path = lay.directory / f["path"]
        if path.parent != lay.photos_dir:
            problems.append(f"{where}: {f['path']} is outside {lay.photos_dir.relative_to(lay.root)}")
        if f.get("url") != lay.url_for(path.name):
            problems.append(f"{where}: {f['path']} has url {f.get('url')!r}, expected {lay.url_for(path.name)!r}")
        if not path.is_file():
            problems.append(f"{where}: lock entry has no file {f['path']}")
        elif hashes and sha256_file(path) != f.get("sha256"):
            problems.append(f"{where}: hash differs for {f['path']}")
    return problems


def validate_lock(lay: Layout, *, hashes: bool = True) -> list[str]:
    """Problems with one directory's lock and the files beside it."""
    problems: list[str] = []
    if not lay.lock.exists():
        if lay.photos_dir.is_dir():
            for p in sorted(lay.photos_dir.iterdir()):
                problems.append(f"{lay.name}: {p.relative_to(lay.directory)} on disk has no lock entry")
        return problems
    try:
        lock = load_lock(lay)
    except (ValueError, OSError) as exc:
        return [f"{lay.name}: {LOCK_NAME} is unreadable: {exc}"]
    if lock.get("version") != LOCK_VERSION:
        problems.append(f"{lay.name}: lock version {lock.get('version')!r}, expected {LOCK_VERSION}")
    seen: set[str] = set()
    listed: set[pathlib.Path] = set()
    for entry in lock.get("images", []):
        if entry.get("id") in seen:
            problems.append(f"{lay.name}: duplicate lock id {entry.get('id')!r}")
        seen.add(entry.get("id"))
        problems.extend(validate_entry(lay, entry, hashes=hashes))
        listed.update(lay.directory / f["path"] for f in entry.get("files", []) if "path" in f)
    if lay.photos_dir.is_dir():
        for p in sorted(lay.photos_dir.iterdir()):
            if p not in listed:
                problems.append(f"{lay.name}: {p.relative_to(lay.directory)} on disk has no lock entry")
    return problems


def validate_all(root: pathlib.Path | str, *, hashes: bool = True) -> list[str]:
    return [p for lay in discover(root) for p in validate_lock(lay, hashes=hashes)]


# --- IMAGE_CREDITS.md ---------------------------------------------------------


def _cell(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def render_credits(root: pathlib.Path | str) -> str:
    """The text of ``IMAGE_CREDITS.md``: every locked image, grouped by directory."""
    root = pathlib.Path(root).resolve()
    lines = [
        "# Image credits",
        "",
        "Generated by `python3 scripts/audit_images.py` from every `photos.lock.json`;",
        "do not edit by hand. `--check` fails when this file is stale.",
        "",
        "Every photograph listed here is a third-party work shipped as a local file.",
        "Each was resized and converted to WebP and is otherwise unaltered. Images",
        "under a share-alike licence are offered here under that same licence. The",
        "pipeline that fetched and locked them is described in",
        "[`docs/IMAGE_PIPELINE.md`](docs/IMAGE_PIPELINE.md).",
        "",
        "Local photographs that predate the pipeline and have no recorded source or",
        "licence are not listed; they are named, with the reason, in",
        "`PROVENANCE_UNRECORDED` in `twinkit/tests/test_images.py`.",
        "",
    ]
    total = 0
    for lay in discover(root):
        if not lay.lock.exists():
            continue
        entries = load_lock(lay).get("images", [])
        if not entries:
            continue
        lines += [f"## {lay.name}", "", "| Image | Credit | Author | Licence | Source | Files | Fetched |",
                  "|---|---|---|---|---|---|---|"]
        for e in entries:
            total += 1
            lic = e["licence"]
            files = "<br>".join(f"`{f['path']}`" for f in e["files"])
            lines.append(
                f"| `{e['id']}` | {_cell(e['credit'])} | {_cell(e['author'])} "
                f"| [{_cell(lic['name'])}]({lic['url']}) | [source page]({e['source']['page']}) "
                f"| {files} | {e['fetched']} |"
            )
        lines.append("")
        for e in entries:
            if e.get("derived_licence_note"):
                lines.append(f"- `{e['id']}`: {e['derived_licence_note']}")
        if any(e.get("derived_licence_note") for e in entries):
            lines.append("")
    lines.append(f"{total} image{'s' if total != 1 else ''} locked.")
    return "\n".join(lines) + "\n"
