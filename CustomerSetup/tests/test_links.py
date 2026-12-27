"""Integrity tests for the CustomerSetup pages.

Static documents drift: twins get renamed, ports get reassigned, spec files
move. These tests pin every cross-reference a setup page makes to something
that actually exists in the repo, so the drift surfaces here instead of as a
dead link in a browser.

Run with either:
    python3 CustomerSetup/tests/test_links.py
    pytest -q CustomerSetup/tests/test_links.py
"""

import html as html_lib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SETUP_DIR = ROOT / "CustomerSetup"

SETUP_PAGES = sorted(SETUP_DIR.glob("*/setup.html"))
READMES = sorted(SETUP_DIR.glob("*/README.md"))
INDEX = SETUP_DIR / "index.html"


# `port: 5207`, and also `port: Number(process.env.PORT ?? 5207)` — the env
# override is a runtime escape hatch; the literal is still the twin's own port.
PORT_RE = r"port:\s*(?:[^,\n]*?\?\?\s*)?(\d+)"


def _fail(msgs):
    raise AssertionError("\n".join(msgs))


def test_layout():
    """Every customer folder has both files; shared assets and index exist."""
    problems = []
    if not SETUP_PAGES:
        problems.append("no setup.html pages found")
    if not INDEX.exists():
        problems.append("CustomerSetup/index.html missing")
    for asset in ("shared/setup.css", "shared/setup.js"):
        if not (SETUP_DIR / asset).exists():
            problems.append(f"CustomerSetup/{asset} missing")
    for page in SETUP_PAGES:
        if not (page.parent / "README.md").exists():
            problems.append(f"{page.parent.name}/README.md missing")
    for readme in READMES:
        if not (readme.parent / "setup.html").exists():
            problems.append(f"{readme.parent.name}/setup.html missing")
    if problems:
        _fail(problems)


def test_twin_dirs_and_ports():
    """Every data-twin-start dir exists, and its data-twin-port matches the
    port in that twin's vite.config.ts."""
    problems = []
    for page in SETUP_PAGES:
        html = page.read_text()
        for port, start in re.findall(
            r'data-twin-port="(\d+)"\s+data-twin-start="([^"]+)"', html
        ):
            twin = ROOT / start
            if not twin.is_dir():
                problems.append(f"{page.parent.name}: twin dir {start} does not exist")
                continue
            vite = twin / "frontend" / "vite.config.ts"
            if not vite.exists():
                problems.append(f"{page.parent.name}: {start} has no vite.config.ts")
                continue
            m = re.search(PORT_RE, vite.read_text())
            if not m:
                problems.append(f"{page.parent.name}: no port in {start}'s vite.config.ts")
            elif m.group(1) != port:
                problems.append(
                    f"{page.parent.name}: links {start} at :{port} "
                    f"but vite.config.ts says :{m.group(1)}"
                )
    if problems:
        _fail(problems)


def _scan_twin_ports():
    """Read every twin's actual ports from disk (vite config + backend script)."""
    twins = {}
    for d in sorted(ROOT.iterdir()):
        if not d.is_dir() or d.name.startswith(".") or d.name == "CustomerSetup":
            continue
        entry = {}
        vite = d / "frontend" / "vite.config.ts"
        back = d / "scripts" / "start_backend.sh"
        if vite.exists():
            t = vite.read_text()
            m = re.search(PORT_RE, t)
            if m:
                entry["frontend"] = int(m.group(1))
            m = re.search(r"target:[^,]*?localhost:(\d+)", t)
            if m:
                entry["proxyDefault"] = int(m.group(1))
        if back.exists():
            m = re.search(r"--port\s+(\d+)", back.read_text())
            if m:
                entry["backend"] = int(m.group(1))
        if entry:
            twins[d.name] = entry
    return twins


def test_ports_registry():
    """ports.json at the repo root is the port registry: it must match what is
    actually on disk, every vite proxy default must point at its own backend,
    and no port may be shared. knownCollisions was the list of historical
    exceptions; the last one (PowerMax / E3200 on 8005/5178) was retired on
    2026-12-19 (DCI-310), so the key must now be absent or empty."""
    problems = []
    reg_path = ROOT / "ports.json"
    if not reg_path.exists():
        _fail(["ports.json missing at repo root"])
    reg = json.loads(reg_path.read_text())
    actual = _scan_twin_ports()

    for name, ports in actual.items():
        if name not in reg["twins"]:
            problems.append(f"ports.json: missing twin {name}")
        elif reg["twins"][name] != ports:
            problems.append(
                f"ports.json: {name} says {reg['twins'][name]}, disk says {ports}"
            )
    for name in reg["twins"]:
        if name not in actual:
            problems.append(f"ports.json: lists {name}, which has no ports on disk")

    for name, ports in actual.items():
        if "proxyDefault" in ports and ports.get("proxyDefault") != ports.get("backend"):
            problems.append(
                f"{name}: vite proxies /api to :{ports['proxyDefault']} "
                f"but its backend runs on :{ports.get('backend')}"
            )

    if reg.get("knownCollisions"):
        problems.append(
            "ports.json: knownCollisions must stay empty, found "
            f"{sorted(reg['knownCollisions'])}; give the twin its own pair "
            "(scripts/new_twin.py's allocate_ports) instead of listing it"
        )
    coll = defaultdict(list)
    for name, ports in actual.items():
        for kind in ("frontend", "backend"):
            if kind in ports:
                coll[f"{kind}:{ports[kind]}"].append(name)
    for key, names in sorted(coll.items()):
        if len(names) > 1:
            problems.append(f"port collision {key}: {sorted(names)}")
    if problems:
        _fail(problems)


def test_localhost_links_have_metadata():
    """Every distinct localhost port a page links carries chip metadata
    somewhere on that page (so the liveness chip and start-hint can render)."""
    problems = []
    for page in SETUP_PAGES:
        html = page.read_text()
        linked = set(re.findall(r'href="http://localhost:(\d+)/', html))
        tagged = set(re.findall(r'data-twin-port="(\d+)"', html))
        for port in sorted(linked - tagged):
            problems.append(
                f"{page.parent.name}: links localhost:{port} but no link to that "
                f"port carries data-twin-port/data-twin-start"
            )
    if problems:
        _fail(problems)


def test_relative_links_resolve():
    """Relative hrefs (spec files, index, shared assets) must resolve."""
    problems = []
    for page in list(SETUP_PAGES) + [INDEX]:
        html = page.read_text()
        refs = re.findall(r'(?:href|src)="([^"#]+)(?:#[^"]*)?"', html)
        for ref in refs:
            if ref.startswith(("http://", "https://", "mailto:")):
                continue
            target = (page.parent / ref).resolve()
            if not target.exists():
                problems.append(f"{page.parent.name}/{page.name}: broken relative link {ref}")
    if problems:
        _fail(problems)


def test_phase_links_name_real_phases():
    """Every #phase=<name> link names a phase that appears in that twin's
    backend engine.py — the deep link would otherwise silently no-op."""
    problems = []
    port_to_twin = {}
    for page in SETUP_PAGES:
        html = page.read_text()
        for port, start in re.findall(
            r'data-twin-port="(\d+)"\s+data-twin-start="([^"]+)"', html
        ):
            port_to_twin[port] = start
        for port, phase in re.findall(
            r'href="http://localhost:(\d+)/#phase=([a-z0-9_-]+)"', html
        ):
            twin = port_to_twin.get(port)
            if twin is None:
                problems.append(
                    f"{page.parent.name}: #phase link on :{port} but no twin metadata for that port"
                )
                continue
            engine = ROOT / twin / "backend" / "app" / "engine.py"
            if not engine.exists():
                problems.append(f"{page.parent.name}: {twin} has no backend/app/engine.py")
                continue
            if f'"{phase}"' not in engine.read_text():
                problems.append(
                    f"{page.parent.name}: links {twin} #phase={phase}, "
                    f"not found in its engine.py"
                )
    if problems:
        _fail(problems)


def test_pages_carry_the_contract():
    """Each setup page keeps the honesty features: sources, a note box,
    basis tags, a walkthrough, and both reading registers."""
    problems = []
    for page in SETUP_PAGES:
        html = page.read_text()
        name = page.parent.name
        if "https://" not in html:
            problems.append(f"{name}: no source URLs")
        if 'class="note"' not in html:
            problems.append(f"{name}: no note box separating fact from illustration")
        if 'class="basis' not in html:
            problems.append(f"{name}: no basis (sourced/inferred/representative) tags")
        if "window.WALKTHROUGH" not in html or 'id="walkthrough"' not in html:
            problems.append(f"{name}: no walkthrough")
        if "lvl-novice" not in html or "lvl-standard" not in html:
            problems.append(f"{name}: missing a reading register")
    if problems:
        _fail(problems)


def test_walkthrough_focus_names_exist():
    """Every walkthrough step's focus names must match a data-wt group in the
    page's SVG — a typo would silently dim the whole diagram."""
    problems = []
    for page in SETUP_PAGES:
        html = page.read_text()
        groups = set(re.findall(r'data-wt="([a-z-]+)"', html))
        wt = re.search(r"window\.WALKTHROUGH\s*=\s*\[(.*?)\];", html, re.S)
        if not wt:
            continue
        for focus_list in re.findall(r"focus:\s*\[(.*?)\]", wt.group(1), re.S):
            for name in re.findall(r'"([a-z-]+)"', focus_list):
                if name not in groups:
                    problems.append(
                        f"{page.parent.name}: walkthrough focuses '{name}' "
                        f"but the SVG has no data-wt=\"{name}\" group"
                    )
    if problems:
        _fail(problems)


def test_row_refs_name_real_groups():
    """Every table row's data-wt-ref must name real data-wt SVG groups, and
    every setup page must have at least one cross-linked row."""
    problems = []
    for page in SETUP_PAGES:
        html = page.read_text()
        groups = set(re.findall(r'data-wt="([a-z-]+)"', html))
        refs = re.findall(r'data-wt-ref="([a-z,-]+)"', html)
        if not refs:
            problems.append(f"{page.parent.name}: no data-wt-ref cross-linked rows")
        for ref in refs:
            for name in ref.split(","):
                if name not in groups:
                    problems.append(
                        f"{page.parent.name}: row references '{name}' "
                        f"but the SVG has no data-wt=\"{name}\" group"
                    )
    if problems:
        _fail(problems)


def test_trace_endpoints_exist():
    """Every data-twin-trace endpoint must be a route in that twin's
    backend main.py — the chip enrichment would otherwise 404 quietly."""
    problems = []
    for page in SETUP_PAGES:
        html = page.read_text()
        for start, trace in re.findall(
            r'data-twin-start="([^"]+)" data-twin-trace="([^"]+)"', html
        ):
            main = ROOT / start / "backend" / "app" / "main.py"
            if not main.exists():
                problems.append(f"{page.parent.name}: {start} has no backend/app/main.py")
                continue
            if f"/api/{trace}" not in main.read_text():
                problems.append(
                    f"{page.parent.name}: {start} tagged with trace endpoint "
                    f"/api/{trace}, not found in its main.py"
                )
    if problems:
        _fail(problems)


def test_sources_are_archived():
    """Every source URL a page or README cites has an entry in the folder's
    sources.json (title, publisher, dateAccessed, supported claims) — so the
    citation survives link rot, and so every URL earns its place by naming
    what it supports."""
    problems = []
    for page in SETUP_PAGES:
        folder = page.parent
        sj = folder / "sources.json"
        if not sj.exists():
            problems.append(f"{folder.name}: no sources.json")
            continue
        entries = json.loads(sj.read_text())
        archived = {e["url"] for e in entries}
        for e in entries:
            for field in ("url", "title", "publisher", "dateAccessed", "supports"):
                if not e.get(field):
                    problems.append(f"{folder.name}: sources.json entry missing {field}")
        cited = set()
        m = re.search(r"<h2>Sources</h2>\s*<ul>(.*?)</ul>", page.read_text(), re.S)
        if m:
            cited |= set(re.findall(r'href="(https?://[^"]+)"', m.group(1)))
        readme = folder / "README.md"
        if readme.exists():
            in_sources = False
            for line in readme.read_text().splitlines():
                if line.strip().startswith("Sources"):
                    in_sources = True
                elif in_sources and line.strip().startswith("- http"):
                    cited.add(line.strip()[2:])
        for url in sorted(cited - archived):
            problems.append(f"{folder.name}: cites {url} but sources.json has no entry")
    if problems:
        _fail(problems)


def test_readmes_cite_sources():
    problems = []
    for readme in READMES:
        if "https://" not in readme.read_text():
            problems.append(f"{readme.parent.name}/README.md: no source URLs")
    if problems:
        _fail(problems)


# --- Photographs (docs/IMAGE_PIPELINE.md) -----------------------------------
#
# A setup page may show licensed photographs of the real site. They arrive only
# through scripts/fetch_images.py: <Folder>/images.json names the source, the
# script writes <Folder>/photos/*.webp and <Folder>/photos.lock.json, and the
# page shows the lock's caption and credit beside each image. The allow-list is
# restated here on purpose (this file runs with the standard library alone);
# twinkit/tests/test_images.py audits the same locks against twinkit.images.

ALLOWED_LICENCE_FAMILIES = {"cc0", "pd", "cc-by", "cc-by-sa"}
NO_PHOTO_CLASS = "photos-none"
IMG_RE = re.compile(r"<img\b[^>]*>", re.I)
FIGURE_RE = re.compile(r'<figure class="photo">(.*?)</figure>', re.S)


def _attr(tag, name):
    m = re.search(r'\b%s="([^"]*)"' % re.escape(name), tag)
    return m.group(1) if m else None


def _lock(folder):
    path = folder / "photos.lock.json"
    return json.loads(path.read_text())["images"] if path.exists() else []


def _text(fragment):
    """Visible text of an HTML fragment, entities resolved, whitespace folded."""
    return " ".join(html_lib.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def test_no_image_is_hotlinked():
    """No <img> on any CustomerSetup page points at another host: every image
    is a local file, so a reader's browser asks no third party for anything."""
    problems = []
    for page in list(SETUP_PAGES) + [INDEX]:
        for tag in IMG_RE.findall(page.read_text()):
            refs = [_attr(tag, "src") or ""]
            refs += [part.split()[0] for part in (_attr(tag, "srcset") or "").split(",") if part.strip()]
            for ref in refs:
                if not ref:
                    problems.append(f"{page.parent.name}/{page.name}: <img> with no src")
                elif re.match(r"(?i)^(?:[a-z][a-z0-9+.-]*:|//)", ref):
                    problems.append(f"{page.parent.name}/{page.name}: <img> points off-site at {ref}")
    if problems:
        _fail(problems)


def test_photos_are_local_locked_and_credited():
    """Every photograph a page shows exists in the folder's photos/, belongs to
    a lock entry whose licence is on the allow-list and whose credit is not
    empty, and the page prints that credit and the lock's caption in the same
    figure. Every locked photo is shown, and reserves its box (width/height,
    lazy loading, alt text)."""
    problems = []
    for page in SETUP_PAGES:
        folder, name = page.parent, page.parent.name
        html = page.read_text()
        entries = _lock(folder)
        by_file = {}
        for e in entries:
            for f in e["files"]:
                by_file[f["path"]] = (e, f)
            fam = e.get("licence", {}).get("family")
            if fam not in ALLOWED_LICENCE_FAMILIES:
                problems.append(f"{name}: {e['id']} licence family {fam!r} is not on the allow-list")
            if not e.get("licence", {}).get("name") or not e.get("licence", {}).get("stated_at"):
                problems.append(f"{name}: {e['id']} lock has no licence name or stated_at page")
            if not (e.get("credit") or "").strip():
                problems.append(f"{name}: {e['id']} has an empty credit")
            if not (e.get("caption") or "").strip():
                problems.append(f"{name}: {e['id']} has no caption")
        figures = FIGURE_RE.findall(html)
        imgs_in_figures = sum(len(IMG_RE.findall(fig)) for fig in figures)
        if imgs_in_figures != len(IMG_RE.findall(html)):
            problems.append(f"{name}: an <img> sits outside a <figure class=\"photo\"> (no caption or credit)")
        shown = set()
        for fig in figures:
            tags = IMG_RE.findall(fig)
            if len(tags) != 1:
                problems.append(f"{name}: a photo figure must hold exactly one <img>")
                continue
            tag = tags[0]
            refs = [_attr(tag, "src") or ""]
            refs += [part.split()[0] for part in (_attr(tag, "srcset") or "").split(",") if part.strip()]
            href = re.search(r'<a href="([^"]+)"', fig)
            if href:
                refs.append(href.group(1))
            entry = None
            for ref in refs:
                if not (folder / ref).is_file():
                    problems.append(f"{name}: photo {ref} does not exist")
                elif ref not in by_file:
                    problems.append(f"{name}: photo {ref} has no entry in photos.lock.json")
                else:
                    e, f = by_file[ref]
                    if entry is not None and e is not entry:
                        problems.append(f"{name}: one figure mixes files of two photos ({ref})")
                    entry = e
                    if ref == _attr(tag, "src") and (
                        _attr(tag, "width") != str(f["width"]) or _attr(tag, "height") != str(f["height"])
                    ):
                        problems.append(f"{name}: {ref} width/height do not match the lock ({f['width']}x{f['height']})")
            if entry is None:
                continue
            shown.add(entry["id"])
            if _attr(tag, "loading") != "lazy":
                problems.append(f"{name}: {entry['id']} is not lazy-loaded")
            if not (_attr(tag, "alt") or "").strip():
                problems.append(f"{name}: {entry['id']} has no alt text")
            text = _text(fig)
            if entry["credit"] and " ".join(entry["credit"].split()) not in text:
                problems.append(f"{name}: {entry['id']} figure does not print its credit: {entry['credit']}")
            if entry.get("caption") and " ".join(entry["caption"].split()) not in text:
                problems.append(f"{name}: {entry['id']} figure does not print the lock's caption")
            if 'class="photo-credit"' not in fig or 'class="photo-caption"' not in fig:
                problems.append(f"{name}: {entry['id']} figure lacks the photo-caption / photo-credit spans")
        for e in entries:
            if e["id"] not in shown:
                problems.append(f"{name}: {e['id']} is locked but the page does not show it")
        photos_dir = folder / "photos"
        if photos_dir.is_dir():
            for f in sorted(photos_dir.iterdir()):
                if f"photos/{f.name}" not in by_file:
                    problems.append(f"{name}: photos/{f.name} has no lock entry")
    if problems:
        _fail(problems)


def test_every_page_has_a_photo_strip_or_says_why_not():
    """A page either shows a photo strip or says in one line, visible in both
    reading registers, that no openly licensed photograph was found. The strip
    (or the line) sits between the lede and the diagram on every page."""
    problems = []
    for page in SETUP_PAGES:
        name = page.parent.name
        html = page.read_text()
        strips = re.findall(r'<section class="photos[^"]*"', html)
        nones = re.findall(r'<p class="([^"]*\b%s\b[^"]*)"' % NO_PHOTO_CLASS, html)
        if len(strips) + len(nones) != 1:
            problems.append(f"{name}: wants exactly one photo strip or one '{NO_PHOTO_CLASS}' line, "
                            f"found {len(strips)} and {len(nones)}")
            continue
        if strips and not FIGURE_RE.search(html):
            problems.append(f"{name}: empty photo strip")
        if nones:
            if "lvl-" in nones[0]:
                problems.append(f"{name}: the no-photo line must be visible in both registers")
            if _lock(page.parent):
                problems.append(f"{name}: says there is no photo but has a photos.lock.json")
            line = re.search(r'<p class="[^"]*%s[^"]*">(.*?)</p>' % NO_PHOTO_CLASS, html, re.S)
            if not line or "photograph" not in _text(line.group(1)).lower():
                problems.append(f"{name}: the no-photo line does not say so")
        marker = html.find('class="photos')
        first_lede, diagram = html.find('class="lede'), html.find('<div class="diagram">')
        if not (first_lede < marker < diagram):
            problems.append(f"{name}: the photo strip (or its line) belongs after the lede and before the diagram")
    if problems:
        _fail(problems)


def test_photos_are_recorded_in_sources_and_readme():
    """Each photo's source page is archived in sources.json with its licence
    and credit, the manifest's declined list is well formed, and the README
    has a Photos section naming every credit."""
    problems = []
    for page in SETUP_PAGES:
        folder, name = page.parent, page.parent.name
        entries = _lock(folder)
        sources = {e["url"]: e for e in json.loads((folder / "sources.json").read_text())}
        readme = (folder / "README.md").read_text()
        if "## Photos" not in readme:
            problems.append(f"{name}/README.md: no Photos section")
        for e in entries:
            src = sources.get(e["source"]["page"])
            if src is None:
                problems.append(f"{name}: sources.json has no entry for {e['source']['page']}")
                continue
            if src.get("photo") != e["id"]:
                problems.append(f"{name}: sources.json entry for {e['id']} lacks \"photo\": \"{e['id']}\"")
            if src.get("credit") != e["credit"]:
                problems.append(f"{name}: sources.json credit for {e['id']} differs from the lock")
            if src.get("licence") != e["licence"]["name"]:
                problems.append(f"{name}: sources.json licence for {e['id']} differs from the lock")
            if e["credit"] not in readme:
                problems.append(f"{name}/README.md: Photos section does not carry the credit for {e['id']}")
        manifest = folder / "images.json"
        if manifest.exists():
            for d in json.loads(manifest.read_text()).get("declined", []):
                if not d.get("reason") or not d.get("checked") or not (
                    d.get("commons") or d.get("source_page") or d.get("file_url")
                ):
                    problems.append(f"{name}: a declined image needs a source, a reason and a checked date")
        elif entries:
            problems.append(f"{name}: photos.lock.json without images.json")
    if problems:
        _fail(problems)


def test_photo_strips_match_the_locks():
    """setup.html, sources.json and the README's Photos section are what
    CustomerSetup/scripts/photo_strip.py writes from the lock files, so a
    caption or credit cannot drift from the lock by a hand edit."""
    import contextlib
    import importlib.util
    import io

    spec = importlib.util.spec_from_file_location("photo_strip", SETUP_DIR / "scripts" / "photo_strip.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = mod.main(["--check"])
    if code:
        _fail(["run python3 CustomerSetup/scripts/photo_strip.py:"] + out.getvalue().splitlines())


def _cards():
    import importlib.util

    spec = importlib.util.spec_from_file_location("cards", SETUP_DIR / "scripts" / "cards.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_card_twins_match_pages():
    """DCI-334: a card and its README row name every twin the page links, and
    no other. Read here without cards.py's renderer, then checked with it."""
    import contextlib
    import io

    names = json.loads((SETUP_DIR / "scripts" / "twin_names.json").read_text())
    index = INDEX.read_text()
    readme = (SETUP_DIR / "README.md").read_text()
    problems = []
    for page in SETUP_PAGES:
        folder = page.parent.name
        linked = set(re.findall(r'data-twin-start="([^"]+)"', page.read_text()))
        card = re.search(rf'<a class="card" href="{re.escape(folder)}/setup.html">.*?</a>', index, re.S)
        row = re.search(rf"^\| `{re.escape(folder)}/` \|.*\| ([^|]*) \|$", readme, re.M)
        if not card or not row:
            problems.append(f"{folder}: no gallery card or no README row")
            continue
        chips = re.search(r'<div class="twins">(.*?)</div>', card[0], re.S)
        shown = {
            "card": sorted(html_lib.unescape(x) for x in re.findall(r"<span>(.*?)</span>", chips[1])),
            "README row": sorted(row[1].split(", ")),
        }
        want = {
            "card": sorted(names["cards"].get(t, t) for t in linked),
            "README row": sorted(names["readme"].get(t, names["cards"].get(t, t)) for t in linked),
        }
        for where in shown:
            if shown[where] != want[where]:
                problems.append(f"{folder} {where}: shows {shown[where]}, page links {want[where]}")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = _cards().main(["--check"])
    if code:
        problems += out.getvalue().splitlines()
    if problems:
        _fail(["run python3 CustomerSetup/scripts/cards.py:"] + problems)


def test_changed_twin_links_make_the_lists_stale():
    """Adding or dropping a page's twin link changes both rendered files."""
    cards = _cards()
    names = json.loads((SETUP_DIR / "scripts" / "twin_names.json").read_text())
    pages = {p.parent.name: cards.page_twins(p.read_text()) for p in SETUP_PAGES}
    index, readme = INDEX.read_text(), (SETUP_DIR / "README.md").read_text()
    for changed in (pages["F1Soft"][:-1], pages["F1Soft"] + ["GPU"]):
        edited = {**pages, "F1Soft": changed}
        assert cards.render_index(index, edited, names) != index
        assert cards.render_readme(readme, edited, names) != readme


# ---- DCI-331: the gallery's miniatures and basis bars ----------------------

def _thumbs():
    import importlib.util

    spec = importlib.util.spec_from_file_location("thumbs", SETUP_DIR / "scripts" / "thumbs.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _card(index, folder):
    card = re.search(rf'<a class="card" href="{re.escape(folder)}/setup.html">.*?</a>', index, re.S)
    assert card, f"{folder}: no gallery card"
    return card[0]


def _diagram(page_html):
    """A page's diagram <svg>, read here without thumbs.py's parser."""
    return re.search(r'<svg[^>]*role="img"[^>]*>.*?</svg>', page_html, re.S)[0]


def test_gallery_thumbs_are_current():
    """Every card's miniature and basis bar are what scripts/thumbs.py writes
    from the page today, so a diagram edited without regenerating fails here."""
    import contextlib
    import io

    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = _thumbs().main(["--check"])
    if code:
        _fail(["run python3 CustomerSetup/scripts/thumbs.py:"] + out.getvalue().splitlines())


def test_basis_bar_matches_pages():
    """A card's bar and its line of words carry the page's own tag counts.
    Counted here from the page's block table, not through thumbs.py."""
    index = INDEX.read_text()
    problems = []
    for page in SETUP_PAGES:
        folder = page.parent.name
        tags = re.findall(r'<span class="basis (sourced|inferred|representative)"', page.read_text())
        want = {b: tags.count(b) for b in ("sourced", "inferred", "representative")}
        card = _card(index, folder)
        bar = re.search(r'<div class="basis-bar"[^>]*>(.*?)</div>', card, re.S)
        line = re.search(r'<div class="basis-line">(.*?)</div>', card, re.S)
        if not bar or not line:
            problems.append(f"{folder}: no basis bar or no line of words")
            continue
        grown = {b: int(n) for b, n in re.findall(r'<span class="([a-z]+)" style="flex-grow: (\d+)"></span>', bar[1])}
        if grown != {b: n for b, n in want.items() if n}:
            problems.append(f"{folder}: bar segments {grown}, page tags {want}")
        said = {b: int(n) for n, b in re.findall(r"(\d+) (sourced|inferred|representative)", line[1])}
        if said != want:
            problems.append(f"{folder}: the words say {said}, page tags {want}")
        if not tags:
            problems.append(f"{folder}: no basis tags on the page")
    if problems:
        _fail(["run python3 CustomerSetup/scripts/thumbs.py:"] + problems)


def test_thumbs_are_the_pages_own_diagrams():
    """A miniature has the page's viewBox and one shape for each shape the
    page draws, keeps no words, and is hidden from assistive technology (the
    card's heading, line of words and one-idea line describe it). No colour is
    typed into index.html: every literal there is one the page itself declares."""
    index = INDEX.read_text()
    shapes = ("rect", "line", "path", "polyline", "polygon", "circle", "ellipse")
    problems = []
    for page in SETUP_PAGES:
        folder = page.parent.name
        page_html = page.read_text()
        diagram = _diagram(page_html)
        thumb = re.search(r'<div class="thumb">(<svg.*?</svg>)</div>', _card(index, folder), re.S)
        if not thumb:
            problems.append(f"{folder}: no miniature")
            continue
        mini = thumb[1]
        box = re.search(r'viewBox="([^"]+)"', diagram)[1]
        if f'viewBox="{box}"' not in mini:
            problems.append(f"{folder}: miniature viewBox is not the page's {box}")
        for tag in shapes:
            on_page, drawn = len(re.findall(rf"<{tag}[\s>/]", diagram)), len(re.findall(rf"<{tag}[\s>/]", mini))
            if on_page != drawn:
                problems.append(f"{folder}: page draws {on_page} <{tag}>, miniature {drawn}")
        if re.search(r"<(text|tspan|title)[\s>]|data-|\son[a-z]+=", mini):
            problems.append(f"{folder}: miniature kept text, data-* or an event attribute")
        if 'aria-hidden="true"' not in mini:
            problems.append(f"{folder}: miniature is not aria-hidden")
        declared = set(re.findall(r"#[0-9a-fA-F]{3,8}\b", re.search(r"<style[^>]*>(.*?)</style>", page_html, re.S)[1]))
        typed = set(re.findall(r"#[0-9a-fA-F]{3,8}\b", _card(index, folder))) - declared
        if typed:
            problems.append(f"{folder}: card carries colours the page does not declare: {sorted(typed)}")
    if "#" in re.sub(r'<a class="card".*?</a>', "", index, flags=re.S).replace("&#", ""):
        problems.append("index.html: a colour literal outside the generated cards")
    if problems:
        _fail(problems)


def test_dashed_blocks_stay_dashed_in_the_thumbnail():
    """A block the page draws dashed (how the pages mark a representative or
    notional block) is dashed in the miniature, one for one, and every stroke
    is wide enough to survive the reduction."""
    thumbs = _thumbs()
    index = INDEX.read_text()
    problems, dashed_total = [], 0
    for page in SETUP_PAGES:
        folder = page.parent.name
        on_page = re.findall(r'stroke-dasharray="([^"]+)"', _diagram(page.read_text()))
        mini = re.search(r'<div class="thumb">(<svg.*?</svg>)</div>', _card(index, folder), re.S)[1]
        drawn = re.findall(r'stroke-dasharray="([^"]+)"', mini)
        dashed_total += len(on_page)
        want = [" ".join(thumbs._num(float(n) * thumbs.DASH_SCALE) for n in d.split()) for d in on_page]
        if drawn != want:
            problems.append(f"{folder}: page dashes {on_page}, miniature {drawn}")
        widths = [float(w) for w in re.findall(r'stroke-width="([^"]+)"', mini)]
        if not widths or min(widths) < thumbs.MIN_STROKE:
            problems.append(f"{folder}: a stroke under {thumbs.MIN_STROKE} page units")
    if not dashed_total:
        problems.append("no page draws a dashed block: this test compared nothing")
    if problems:
        _fail(problems)


def test_a_changed_page_makes_its_card_stale():
    """Moving a shape, dashing a block or retagging a row changes what
    thumbs.py would write; a page with no diagram, or two, is refused."""
    thumbs = _thumbs()
    pages = thumbs.read_pages()
    index = INDEX.read_text()
    assert thumbs.render_index(index, pages) == index
    page = pages["F1Soft"]
    edits = {
        "a moved shape": page.replace('width="1060" height="520"', 'width="1060" height="519"', 1),
        "a retagged row": page.replace('class="basis sourced"', 'class="basis inferred"', 1),
        "a dashed block": re.sub(r'(<rect [^>]*stroke="var\(--pool\)")', r'\1 stroke-dasharray="6 4"', page, count=1),
    }
    for what, edited in edits.items():
        assert edited != page, f"the test's edit for {what} no longer applies to F1Soft"
        assert thumbs.render_index(index, {**pages, "F1Soft": edited}) != index, f"{what} left the card unchanged"
    for what, broken in {
        "no diagram": page.replace('role="img"', 'role="presentation"'),
        "two diagrams": page.replace("</svg>", '</svg><svg viewBox="0 0 10 10" role="img" aria-label="legend diagram"><rect/></svg>', 1),
        "an element it cannot draw": page.replace("</svg>", "<image/></svg>", 1),
    }.items():
        try:
            thumbs.render_index(index, {**pages, "F1Soft": broken})
        except thumbs.DiagramError as e:
            assert "F1Soft" in str(e), what
        else:
            raise AssertionError(f"thumbs.py accepted a page with {what}")


def _luminance(hex_colour):
    h = hex_colour.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _contrast(a, b):
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def test_basis_bar_stands_out_on_the_card():
    """WCAG 2: each bar segment is a non-text mark on the white card (1.4.11,
    3:1) and the line of words under it is small text (4.5:1). The segment
    colours are the tokens the pages' own basis tags are written in."""
    css = (SETUP_DIR / "shared" / "setup.css").read_text()
    tokens = dict(re.findall(r"(--[a-z-]+):\s*(#[0-9a-fA-F]{6});", css))

    def colour_of(selector):
        rule = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", css)
        assert rule, f"setup.css has no rule for {selector}"
        names = re.findall(r"var\((--[a-z-]+)\)", rule[1])
        assert names and names[0] in tokens, f"{selector} names no colour token"
        return tokens[names[0]]

    card = re.search(r"\.card\s*\{[^}]*background:\s*(#[0-9a-fA-F]{3,6})", css)[1]
    card = "#" + "".join(c * 2 for c in card[1:]) if len(card) == 4 else card
    problems = []
    for basis in ("sourced", "inferred", "representative"):
        ratio = _contrast(colour_of(f".card .basis-bar .{basis}"), card)
        if ratio < 3:
            problems.append(f"{basis} segment on the card: {ratio:.2f}:1, wanted 3:1")
    ratio = _contrast(colour_of(".card .basis-line"), card)
    if ratio < 4.5:
        problems.append(f"basis words on the card: {ratio:.2f}:1, wanted 4.5:1")
    if problems:
        _fail(problems)


TESTS = [v for k, v in sorted(globals().items()) if k.startswith("test_")]

if __name__ == "__main__":
    failed = 0
    for test in TESTS:
        try:
            test()
            print(f"ok   {test.__name__}")
        except AssertionError as e:
            failed += 1
            print(f"FAIL {test.__name__}\n{e}")
    sys.exit(1 if failed else 0)
