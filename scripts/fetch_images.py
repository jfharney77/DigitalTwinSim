#!/usr/bin/env python3
"""Fetch openly licensed photos named in images.json, convert, and lock them.

    python3 scripts/fetch_images.py              # every manifest in the repo
    python3 scripts/fetch_images.py GPU          # one directory
    python3 scripts/fetch_images.py --check      # offline: manifest, lock and files agree
    python3 scripts/fetch_images.py --refresh GPU  # re-query and re-download
    python3 scripts/fetch_images.py --show GPU   # print url / caption / credit to paste into data

A directory opts in with a hand-written ``images.json`` (``<Component>/`` or
``CustomerSetup/<Folder>/``). For a Wikimedia Commons file the manifest names
the file and nothing else about its rights: licence, author and attribution are
read from the Commons API. Any other source must state licence, author, credit
and the page that states the licence.

A licence that is not CC0, public domain, CC BY or CC BY-SA is an error naming
the image; nothing is written for it. Each accepted original is downloaded once
(cached under ``tools/images/.cache/``, which is not committed), converted to
WebP at up to two widths without upscaling, and recorded in
``photos.lock.json``. A second run does nothing and changes nothing.

Format, allow-list and how data references a photo: docs/IMAGE_PIPELINE.md.
Converting needs Pillow with WebP support; ``--check`` and ``--show`` do not.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import html
import html.parser
import json
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from twinkit import images as lib  # noqa: E402  (path set up above)

#: Wikimedia requires a descriptive User-Agent. No name, address or repo URL.
USER_AGENT = "DigitalTwinSim-image-fetch/1.0 (educational project)"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
CACHE = ROOT / "tools" / "images" / ".cache"
WEBP_QUALITY = 82

COMMONS_KEYS = {"id", "commons", "source_page", "illustrates", "caption"}
OTHER_KEYS = {"id", "source_page", "file_url", "licence", "licence_url", "licence_page",
              "author", "credit", "illustrates", "caption"}
OTHER_REQUIRED = OTHER_KEYS - {"caption"}


#: Wikimedia serves thumbnails only at these widths (https://w.wiki/GHai) and
#: throttles clients that pull full originals in bulk. A 1600-pixel WebP needs
#: nothing larger than the 1920 step, so that is what is fetched.
COMMONS_THUMB_STEPS = (20, 40, 60, 120, 250, 330, 500, 960, 1280, 1920, 3840)
COMMONS_FETCH_WIDTH = 1920


class FetchError(Exception):
    pass


# --- network ------------------------------------------------------------------


def http_get(url: str, *, timeout: int = 120, tries: int = 4) -> bytes:
    """GET with the project's User-Agent, backing off on 429 and 5xx."""
    delay = 2.0
    for attempt in range(tries):
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == tries - 1:
                raise
            retry_after = exc.headers.get("Retry-After", "")
            time.sleep(min(float(retry_after), 120.0) if retry_after.isdigit() else delay)
            delay *= 2
        except urllib.error.URLError:
            if attempt == tries - 1:
                raise
            time.sleep(delay)
            delay *= 2
    raise AssertionError("unreachable")


class _Text(html.parser.HTMLParser):
    """Visible text of an HTML fragment; skips elements styled display:none."""

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.hidden = 0
        self.first_href: str | None = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if self.hidden or "display:none" in (a.get("style") or "").replace(" ", ""):
            self.hidden += 1
        if tag == "a" and a.get("href") and self.first_href is None:
            self.first_href = a["href"]

    def handle_endtag(self, tag):
        if self.hidden:
            self.hidden -= 1

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def plain(fragment: str | None) -> tuple[str, str | None]:
    """(visible text, first link) of an extmetadata HTML value."""
    p = _Text()
    p.feed(fragment or "")
    return " ".join(html.unescape("".join(p.parts)).split()), p.first_href


def commons_title(name: str) -> str:
    name = name.strip().replace("_", " ")
    return name if name.startswith("File:") else "File:" + name


def commons_page_url(title: str) -> str:
    return "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"), safe=":/()@,!*'")


#: Maintenance categories that mean a file's licence is under challenge.
TROUBLE_WORDS = ("deletion request", "candidates for speedy deletion", "copyright violation",
                 "missing permission", "without a license", "license review needed",
                 "no permission", "no license", "no source")


def commons_query(titles: list[str]) -> dict[str, dict | None]:
    """title -> facts from the Commons API, or None when the file does not exist.

    Facts: ``file_url``, ``width``, ``height``, ``bytes``, ``mime``, ``sha1``,
    ``licence_name``, ``licence_code``, ``licence_url``, ``author``,
    ``source_credit``, ``source_link``, ``trouble`` (maintenance categories that
    question the file's licence).
    """
    out: dict[str, dict | None] = {}
    for i in range(0, len(titles), 20):
        batch = titles[i:i + 20]
        query = urllib.parse.urlencode({
            "action": "query", "format": "json", "formatversion": "2",
            "prop": "imageinfo|categories",
            "iiprop": "extmetadata|url|size|sha1|mime",
            "cllimit": "max", "titles": "|".join(batch),
        })
        data = json.loads(http_get(f"{COMMONS_API}?{query}", timeout=60))
        renamed = {n["to"]: n["from"] for n in data["query"].get("normalized", [])}
        for page in data["query"]["pages"]:
            asked = renamed.get(page["title"], page["title"])
            if page.get("missing") or not page.get("imageinfo"):
                out[asked] = None
                continue
            ii = page["imageinfo"][0]
            meta = {k: (v or {}).get("value") for k, v in ii.get("extmetadata", {}).items()}
            artist, _ = plain(meta.get("Artist"))
            attribution, _ = plain(meta.get("Attribution"))
            source_credit, source_link = plain(meta.get("Credit"))
            cats = [c["title"] for c in page.get("categories", [])]
            out[asked] = {
                "file_url": ii["url"].split("?")[0], "width": ii["width"], "height": ii["height"],
                "bytes": ii["size"], "mime": ii["mime"], "sha1": ii["sha1"],
                "licence_name": meta.get("LicenseShortName") or "",
                "licence_code": meta.get("License") or "",
                "licence_url": meta.get("LicenseUrl") or "",
                "author": attribution or artist,
                "source_credit": source_credit, "source_link": source_link,
                "trouble": [c for c in cats if any(w in c.lower() for w in TROUBLE_WORDS)],
            }
        time.sleep(0.5)
    return out


def commons_thumbnail(title: str, original_width: int) -> tuple[str, int] | None:
    """(url, width) of the standard-size thumbnail to fetch, or None for the original.

    The largest standard step that is no wider than the original and no wider
    than COMMONS_FETCH_WIDTH. An original narrower than the smallest useful
    step is fetched as it is: it is small, and there is no thumbnail of it.
    """
    steps = [w for w in COMMONS_THUMB_STEPS if w <= min(original_width, COMMONS_FETCH_WIDTH)]
    if not steps or steps[-1] < 500:
        return None
    query = urllib.parse.urlencode({
        "action": "query", "format": "json", "formatversion": "2", "prop": "imageinfo",
        "iiprop": "url", "iiurlwidth": str(steps[-1]), "titles": title,
    })
    data = json.loads(http_get(f"{COMMONS_API}?{query}", timeout=60))
    ii = data["query"]["pages"][0]["imageinfo"][0]
    if not ii.get("thumburl") or ii["thumburl"].split("?")[0] == ii["url"].split("?")[0]:
        return None
    return ii["thumburl"], int(ii["thumbwidth"])


def commons_credit(facts: dict) -> tuple[str, str]:
    """(author, credit line) for a Commons file. The line is what the UI renders."""
    author = facts["author"] or "Unknown author"
    shown = author
    if author.lower().startswith("unknown"):
        link = facts.get("source_link") or ""
        host = urllib.parse.urlparse(link if "://" in link else "https:" + link).netloc
        if host:
            shown = f"{author} (source: {host})"
    return author, f"{shown} · {facts['licence_name']} · Wikimedia Commons"


def https(url: str) -> str:
    return "https://" + url[len("http://"):] if url.startswith("http://") else url


# --- manifest -----------------------------------------------------------------


def read_manifest(lay: lib.Layout) -> tuple[list[dict], list[dict], list[str]]:
    """(images, declined, problems) from one images.json."""
    problems: list[str] = []
    try:
        data = lib.load_json(lay.manifest)
    except ValueError as exc:
        return [], [], [f"{lay.name}: {lib.MANIFEST_NAME} is not valid JSON: {exc}"]
    images = data.get("images", [])
    declined = data.get("declined", [])
    seen: set[str] = set()
    declined_sources = {commons_title(d["commons"]) if "commons" in d else d.get("file_url") for d in declined}
    for d in declined:
        if not d.get("reason") or not (d.get("commons") or d.get("file_url")):
            problems.append(f"{lay.name}: a declined entry needs a source (commons or file_url) and a reason")
    for img in images:
        iid = img.get("id", "<no id>")
        where = f"{lay.name}: {iid}"
        if not lib.ID_RE.match(str(iid)):
            problems.append(f"{where}: id must match {lib.ID_RE.pattern}")
        if iid in seen:
            problems.append(f"{where}: duplicate id")
        seen.add(iid)
        if not (img.get("illustrates") or "").strip():
            problems.append(f"{where}: say what the image illustrates (a region id or a use)")
        if "commons" in img:
            extra = set(img) - COMMONS_KEYS
            if extra:
                problems.append(
                    f"{where}: a Commons image takes its rights from the API; remove {sorted(extra)}")
            source = commons_title(img["commons"])
        else:
            missing = sorted(k for k in OTHER_REQUIRED if not str(img.get(k) or "").strip())
            if missing:
                problems.append(f"{where}: a non-Commons image must state {missing}")
            extra = set(img) - OTHER_KEYS
            if extra:
                problems.append(f"{where}: unknown keys {sorted(extra)}")
            for key in ("source_page", "file_url", "licence_url", "licence_page"):
                if img.get(key) and not str(img[key]).startswith("https://"):
                    problems.append(f"{where}: {key} must be an https URL")
            source = img.get("file_url")
        if source in declined_sources:
            problems.append(f"{where}: this source is listed under 'declined' in the same manifest")
    return images, declined, problems


def source_key(img: dict) -> dict:
    """The manifest fields that, when changed, mean the image must be fetched again."""
    if "commons" in img:
        return {"kind": "commons", "commons_title": commons_title(img["commons"])}
    return {"kind": "other", "page": img["source_page"], "file_url": img["file_url"],
            "licence": img["licence"], "licence_url": img["licence_url"],
            "licence_page": img["licence_page"], "author": img["author"], "credit": img["credit"]}


def entry_matches(img: dict, entry: dict) -> bool:
    src, lic = entry.get("source", {}), entry.get("licence", {})
    key = source_key(img)
    if key["kind"] != src.get("kind"):
        return False
    if key["kind"] == "commons":
        return src.get("commons_title") == key["commons_title"]
    return (src.get("page"), src.get("file_url"), lic.get("name"), lic.get("url"),
            lic.get("stated_at"), entry.get("author"), entry.get("credit")) == (
        key["page"], key["file_url"], key["licence"], key["licence_url"],
        key["licence_page"], key["author"], key["credit"])


def files_intact(lay: lib.Layout, entry: dict) -> bool:
    return bool(entry.get("files")) and all(
        (lay.directory / f["path"]).is_file()
        and lib.sha256_file(lay.directory / f["path"]) == f["sha256"]
        for f in entry["files"])


# --- download and convert -----------------------------------------------------


def download(url: str, expect_sha1: str | None = None) -> pathlib.Path:
    """The original, fetched once into the cache. Verified against Commons' SHA-1."""
    CACHE.mkdir(parents=True, exist_ok=True)
    suffix = pathlib.PurePosixPath(urllib.parse.urlparse(url).path).suffix.lower() or ".bin"
    path = CACHE / (hashlib.sha256(url.encode()).hexdigest()[:32] + suffix)
    if not path.exists():
        print(f"  downloading {url}")
        try:
            data = http_get(url, timeout=120, tries=2)
        except urllib.error.HTTPError as exc:
            if exc.code == 429:
                raise FetchError(
                    f"{url}: the host is throttling this client (HTTP 429). Stop, wait, and "
                    "fetch one directory at a time; do not retry in a loop") from exc
            raise
        tmp = path.with_suffix(path.suffix + ".part")
        tmp.write_bytes(data)
        tmp.replace(path)
        time.sleep(3.0)  # one file at a time, with a pause: the hosts are shared
    if expect_sha1:
        h = hashlib.sha1()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        if h.hexdigest() != expect_sha1:
            path.unlink()
            raise FetchError(f"{url}: downloaded bytes do not match the SHA-1 Commons reports")
    return path


def convert(original: pathlib.Path, lay: lib.Layout, image_id: str) -> tuple[list[dict], str]:
    """Write the WebP files; return their lock records and the converter's name."""
    try:
        import PIL
        from PIL import Image, ImageOps, features
    except ImportError as exc:
        raise FetchError(
            "Pillow is needed to convert images. Use a Python that has it, or: "
            "python3 -m venv tools/images/.venv && tools/images/.venv/bin/pip install "
            "-r tools/images/requirements.txt && tools/images/.venv/bin/python "
            "scripts/fetch_images.py") from exc
    if not features.check("webp"):
        raise FetchError("this Pillow was built without WebP support")
    Image.MAX_IMAGE_PIXELS = 250_000_000
    lay.photos_dir.mkdir(parents=True, exist_ok=True)
    records = []
    with Image.open(original) as im:
        im = ImageOps.exif_transpose(im)
        icc = im.info.get("icc_profile")
        if icc and im.mode in ("RGB", "RGBA"):
            try:                # wide-gamut originals: convert, since the WebP carries no profile
                import io
                from PIL import ImageCms
                im = ImageCms.profileToProfile(
                    im, ImageCms.ImageCmsProfile(io.BytesIO(icc)), ImageCms.createProfile("sRGB"),
                    outputMode=im.mode)
            except Exception:   # an unreadable profile is not a reason to refuse the image
                pass
        has_alpha = im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info)
        im = im.convert("RGBA" if has_alpha else "RGB")
        widths = sorted({min(w, im.width) for w in lib.WIDTHS})
        for w in widths:
            h = max(1, round(im.height * w / im.width))
            out = im if w == im.width else im.resize((w, h), Image.LANCZOS)
            path = lay.photos_dir / f"{image_id}-{w}.webp"
            out.save(path, "WEBP", quality=WEBP_QUALITY, method=6)
            records.append({
                "path": path.relative_to(lay.directory).as_posix(),
                "url": lay.url_for(path.name),
                "width": w, "height": h,
                "bytes": path.stat().st_size,
                "sha256": lib.sha256_file(path),
            })
    return records, f"Pillow {PIL.__version__}, WebP quality {WEBP_QUALITY}"


def build_entry(lay: lib.Layout, img: dict, facts: dict | None, today: str) -> dict:
    """Fetch, check the licence, convert, and return the lock entry. Raises on refusal."""
    where = f"{lay.name}: {img['id']}"
    if "commons" in img:
        title = commons_title(img["commons"])
        if facts is None:
            raise FetchError(f"{where}: Wikimedia Commons has no file {title!r}")
        try:
            licence = lib.classify_licence(facts["licence_name"], facts["licence_code"])
        except lib.LicenceRefused as exc:
            raise FetchError(f"{where}: refused — {exc}") from exc
        if facts["trouble"]:
            raise FetchError(f"{where}: refused — Commons lists the file under {facts['trouble']}")
        page = img.get("source_page") or commons_page_url(title)
        author, credit = commons_credit(facts)
        lic_name = facts["licence_name"]
        lic = {"family": licence.family, "name": lic_name, "code": facts["licence_code"],
               "url": https(facts["licence_url"]) or page,
               "share_alike": licence.share_alike,
               "attribution_required": licence.attribution_required, "stated_at": page}
        source = {"kind": "commons", "page": page, "commons_title": title,
                  "file_url": facts["file_url"], "original_author_source": facts["source_credit"],
                  "width": facts["width"], "height": facts["height"], "bytes": facts["bytes"],
                  "mime": facts["mime"], "sha1": facts["sha1"]}
        thumb = commons_thumbnail(title, facts["width"])
        if thumb is None:
            original = download(facts["file_url"], facts["sha1"])
            source["fetched"] = {"kind": "original", "url": facts["file_url"], "width": facts["width"]}
        else:
            # Commons' SHA-1 is of the original, so a thumbnail cannot be checked
            # against it. The lock says so, and records what was fetched.
            original = download(thumb[0])
            source["fetched"] = {"kind": "thumbnail", "url": thumb[0], "width": thumb[1],
                                 "note": "Wikimedia's standard-size thumbnail of the file; "
                                         "sha1 above is the original's and was not checked "
                                         "against these bytes, sha256 below is of them"}
    else:
        try:
            licence = lib.classify_licence(img["licence"])
        except lib.LicenceRefused as exc:
            raise FetchError(f"{where}: refused — {exc}") from exc
        author, credit, lic_name = img["author"], img["credit"], img["licence"]
        lic = {"family": licence.family, "name": lic_name, "code": "",
               "url": img["licence_url"], "share_alike": licence.share_alike,
               "attribution_required": licence.attribution_required,
               "stated_at": img["licence_page"]}
        source = {"kind": "other", "page": img["source_page"], "file_url": img["file_url"]}
        original = download(img["file_url"])
        source["bytes"] = original.stat().st_size
    source["sha256"] = lib.sha256_file(original)
    files, converter = convert(original, lay, img["id"])
    return {
        "id": img["id"],
        "illustrates": img["illustrates"],
        "caption": img.get("caption") or "",
        "source": source,
        "licence": lic,
        "author": author,
        "credit": credit,
        "modifications": lib.MODIFICATIONS,
        "derived_licence_note": lib.share_alike_note(lic_name) if licence.share_alike else None,
        "fetched": today,
        "converted_with": converter,
        "files": files,
    }


# --- one directory ------------------------------------------------------------


def process(lay: lib.Layout, *, refresh: bool) -> list[str]:
    """Bring one directory's lock and files in line with its manifest."""
    images, _declined, errors = read_manifest(lay)
    if errors:
        return errors
    old = {e["id"]: e for e in lib.load_lock(lay).get("images", [])}
    todo = [img for img in images
            if refresh or img["id"] not in old
            or not entry_matches(img, old[img["id"]]) or not files_intact(lay, old[img["id"]])]
    facts: dict[str, dict | None] = {}
    titles = [commons_title(i["commons"]) for i in todo if "commons" in i]
    if titles:
        facts = commons_query(titles)
    today = datetime.date.today().isoformat()
    new_entries = []
    for img in images:
        if img not in todo:
            entry = dict(old[img["id"]])
            entry["illustrates"] = img["illustrates"]
            entry["caption"] = img.get("caption") or ""
            new_entries.append(entry)
            continue
        print(f"{lay.name}: fetching {img['id']}")
        try:
            entry = build_entry(lay, img, facts.get(commons_title(img["commons"])) if "commons" in img else None, today)
        except FetchError as exc:
            errors.append(str(exc))
            if img["id"] in old:        # keep what was locked; the error is the report
                new_entries.append(old[img["id"]])
            continue
        except (urllib.error.URLError, OSError) as exc:
            errors.append(f"{lay.name}: {img['id']}: {exc}")
            if img["id"] in old:
                new_entries.append(old[img["id"]])
            continue
        prev = old.get(img["id"])
        if prev and prev.get("source", {}).get("sha256") == entry["source"]["sha256"] \
                and [f["sha256"] for f in prev["files"]] == [f["sha256"] for f in entry["files"]]:
            entry["fetched"] = prev["fetched"]      # same bytes: the first fetch date stands
        new_entries.append(entry)

    keep = {lay.directory / f["path"] for e in new_entries for f in e["files"]}
    if lay.photos_dir.is_dir():
        for p in sorted(lay.photos_dir.iterdir()):
            if p not in keep:
                print(f"{lay.name}: removing {p.relative_to(lay.directory)} (not in the manifest)")
                p.unlink()
    lock = {"version": lib.LOCK_VERSION, "directory": lay.name,
            "generated_by": "scripts/fetch_images.py", "images": new_entries}
    text = lib.dump_json(lock)
    if not lay.lock.exists() or lay.lock.read_text(encoding="utf-8") != text:
        lay.lock.write_text(text, encoding="utf-8")
        print(f"{lay.name}: wrote {lib.LOCK_NAME} ({len(new_entries)} image(s))")
    return errors


def check(lay: lib.Layout) -> list[str]:
    """Offline: manifest, lock and files on disk all agree."""
    if not lay.manifest.exists():
        problems = lib.validate_lock(lay)
        if lay.lock.exists():
            problems.append(f"{lay.name}: {lib.LOCK_NAME} has no {lib.MANIFEST_NAME} beside it")
        return problems
    images, _declined, problems = read_manifest(lay)
    problems += lib.validate_lock(lay)
    locked = {e["id"]: e for e in lib.load_lock(lay).get("images", [])}
    for img in images:
        entry = locked.pop(img.get("id"), None)
        if entry is None:
            problems.append(f"{lay.name}: {img.get('id')}: in the manifest but not fetched")
        elif not entry_matches(img, entry):
            problems.append(f"{lay.name}: {img['id']}: manifest source changed since it was fetched")
        elif (entry.get("illustrates"), entry.get("caption") or "") != (img["illustrates"], img.get("caption") or ""):
            problems.append(f"{lay.name}: {img['id']}: caption or use differs from the manifest; rerun fetch_images.py")
    for orphan in locked:
        problems.append(f"{lay.name}: {orphan}: locked but not in the manifest")
    return problems


def show(lay: lib.Layout) -> None:
    for e in lib.load_lock(lay).get("images", []):
        print(f"# {e['id']} — {e['illustrates']}")
        for f in e["files"]:
            print(f"#   {f['url']}  ({f['width']}x{f['height']})")
        large = max(e["files"], key=lambda f: f["width"])
        print(f"url={large['url']!r},")
        print(f"caption={e['caption']!r},")
        print(f"credit={e['credit']!r},\n")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("directories", nargs="*", help="e.g. GPU or CustomerSetup/TACC-Horizon (default: all)")
    ap.add_argument("--check", action="store_true", help="offline: fail if manifest, lock and files disagree")
    ap.add_argument("--refresh", action="store_true", help="re-query and re-download even if locked")
    ap.add_argument("--show", action="store_true", help="print url, caption and credit for each locked image")
    args = ap.parse_args(argv)

    if args.directories:
        layouts = [lib.layout(ROOT, d.rstrip("/")) for d in args.directories]
        for lay in layouts:
            if not (lay.manifest.exists() or lay.lock.exists()):
                print(f"{lay.name}: no {lib.MANIFEST_NAME}", file=sys.stderr)
                return 2
    else:
        layouts = lib.discover(ROOT)

    if args.show:
        for lay in layouts:
            show(lay)
        return 0

    problems: list[str] = []
    for lay in layouts:
        if args.check:
            problems += check(lay)
        elif lay.manifest.exists():
            problems += process(lay, refresh=args.refresh)
        else:
            problems += check(lay)
    for p in problems:
        print(f"ERROR {p}", file=sys.stderr)
    if problems:
        print(f"\n{len(problems)} problem(s).", file=sys.stderr)
        return 1
    n = sum(len(lib.load_lock(lay).get("images", [])) for lay in layouts)
    print(f"ok: {n} image(s) locked in {sum(1 for lay in layouts if lay.lock.exists())} director(ies).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
