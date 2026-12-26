#!/usr/bin/env python3
"""Find a photo of each hardware twin's product and compare the twin's map with it.

The engine behind ``tools/photo_compare/photo_compare.py`` (the command line)
and ``twinkit.photo_compare.routes`` (the same thing inside every twin's web
app). Data lives in ``tools/photo_compare/``.

    python3 tools/photo_compare/photo_compare.py init            # (re)write targets.json, keeping hand edits
    python3 tools/photo_compare/photo_compare.py find  [Twin ...] # gather candidates, download, pick one
    python3 tools/photo_compare/photo_compare.py compare [Twin ...]  # model compares map and photo
    python3 tools/photo_compare/photo_compare.py run   [Twin ...] # find, then compare
    python3 tools/photo_compare/photo_compare.py report          # rewrite REPORT.md from reports/
    python3 tools/photo_compare/photo_compare.py promote Twin    # an openly licensed pick -> <Twin>/images.json
    python3 tools/photo_compare/photo_compare.py status          # what has a photo, what has a report
    python3 tools/photo_compare/photo_compare.py check           # offline consistency (also run by pytest)

With no twin named, find/compare/run cover every target marked ``hardware``.

**Where photos come from.** In order: direct image URLs in the target's
``urls``; Wikimedia Commons, searched by product name; images on the web pages
the twin already cites (its ``sources.json``) plus any ``pages`` in the target;
image links listed under the twin's section of ``RESEARCH_ASSETS.md``.
Candidates are ranked by a filename and size heuristic, the best few are
downloaded, and the model is asked of each whether it shows the product and
from which side. The best answer is the pick.

**Two kinds of photo, kept apart.** A Commons file under CC0, public domain,
CC BY or CC BY-SA (``twinkit.images.classify_licence``) is marked ``open``:
``promote`` adds it to the twin's ``images.json`` so ``scripts/fetch_images.py``
can ship it with a credit line. Everything else is ``reference``: it is
downloaded into ``.cache/`` (git-ignored) for the comparison only, and the
repo records nothing about it but its URL, the page it was on and its hash.
No image is ever committed by this tool.

**The comparison.** The model sees the photo and a drawing of the twin's map
(boxes labelled with region ids) and returns, for every region, one verdict:
match, moved, wrong_size, wrong_count, not_visible, absent or not_physical;
plus what the photo shows that the map does not model. Reports are JSON under
``reports/`` and are committed; ``REPORT.md`` tables them.

**Which model.** ``llm_client.py`` (from the llm-providers skill): set
``LLM_PROVIDER`` to anthropic, openrouter, cerebras or ollama, with that
provider's key, in the environment or in ``tools/photo_compare/.env``
(git-ignored; see ``.env.example``). ``--provider`` and ``--model`` override
for one run. Every call sends at most two images, PNG or JPEG, under 10 MiB,
so Cerebras's free tier and its image rules are met.
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime
import hashlib
import html.parser
import io
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

REPO = pathlib.Path(__file__).resolve().parents[2]
#: The tool's data: targets, reports, the photo cache and the .env stay in tools/.
HERE = REPO / "tools" / "photo_compare"
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

TARGETS = HERE / "targets.json"
CACHE = HERE / ".cache"
REPORTS = HERE / "reports"
REPORT_MD = HERE / "REPORT.md"
ENV_FILE = HERE / ".env"

USER_AGENT = "DigitalTwinSim-photo-compare/1.0 (educational project)"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
MAX_SIDE = 1568            # long side sent to a model, in pixels
MIN_BYTES = 25_000         # smaller downloads are icons and thumbnails
MIN_WIDTH = 500
DOWNLOAD_LIMIT = 8         # candidates downloaded per twin
CLASSIFY_LIMIT = 5         # candidates the model is asked about per twin

VERDICTS = ["match", "moved", "wrong_size", "wrong_count", "not_visible", "absent", "not_physical"]
VIEWS = ["overhead", "front", "rear", "side", "angled", "diagram", "screenshot", "other"]

# --- which twins are hardware ---------------------------------------------------

#: Twins whose subject is software, a service, a protocol or a feature: there is
#: no object to photograph. Reasons are written into targets.json.
NOT_HARDWARE = {
    "DellCloudIQ": "AIOps software service",
    "DellOpenManageEnterprise": "management software",
    "DellSecureConnectGateway": "support gateway software",
    "DellSmartFabricManager": "fabric management software",
    "DellIDRAC": "BMC firmware bring-up; the twin draws firmware stages, not a board",
    "DellDataLakehouse": "query federation software",
    "DellDesksideAgenticAI": "agent software on a workstation",
    "DellPrivateCloud": "cloud control plane",
    "DellNativeEdge": "edge orchestration software",
    "DellCyberDetect": "detection software",
    "DellFortZero": "zero-trust architecture",
    "DellPowerProtectOne": "protection policy software",
    "DellPowerScaleCybersecurity": "an incident on a cluster; software",
    "DellSafeBIOS": "firmware verification service",
    "DellSafeID": "a sign-in flow on a security chip; drawn as a data path",
    "DellPowerFlex": "software-defined storage",
    "DellObjectScale": "object storage software",
    "DellPowerScaleAzure": "the file system on cloud virtual machines",
    "DellPowerScaleMetadataIQ": "a metadata index service",
    "DellExascale": "parallel file system software",
    "DellCircularDesign": "a material ledger over a product's life",
    "NvidiaRunAI": "scheduler software",
    "NvidiaGeForceNOW": "cloud streaming service",
    "NvidiaNIM": "inference container",
    "NvidiaOmniverse": "scene-description software",
    "NvidiaTriton": "inference server software",
    "NvidiaDLSS": "rendering technique",
    "NvidiaMIG": "a GPU partitioning feature",
    "NvidiaReflex": "a latency feature",
    "NvidiaGSync": "a display-timing feature",
    "compose": "composition of other twins",
}

#: Families that are hardware unless named above, and the view to look for.
VIEW_BY_FAMILY = {
    "accelerator": "overhead", "server": "overhead", "rack": "front", "storage": "overhead",
    "network": "front", "edge": "overhead", "facility": "front", "client": "any",
    "platform": "overhead", "resilience": "overhead",
}

#: Joins that a CamelCase split breaks apart.
_JOINS = [
    ("Power Edge", "PowerEdge"), ("Power Store", "PowerStore"), ("Power Scale", "PowerScale"),
    ("Power Switch", "PowerSwitch"), ("Power Max", "PowerMax"), ("Power Protect", "PowerProtect"),
    ("Power Rack", "PowerRack"), ("Ultra Sharp", "UltraSharp"), ("Ge Force", "GeForce"),
    ("Blue Field", "BlueField"), ("Vx Rail", "VxRail"), ("Connect X8", "ConnectX-8"),
    ("Connectrix DCX7", "Connectrix DCX7"), ("Quantum X800", "Quantum-X800"),
    ("Quantum X Photonics", "Quantum-X Photonics"), ("Pro Max", "Pro Max"),
    ("Thunderbolt Dock", "Thunderbolt Dock"), ("DRIVE Hyperion", "DRIVE Hyperion"),
    ("Jetson AGX Thor", "Jetson AGX Thor"), ("Grace CPU", "Grace CPU"),
    ("Vera Rubin NVL72", "Vera Rubin NVL72"), ("IR7000", "IR7000"), ("PERC13", "PERC 13"),
    ("Alienware OLED39", "Alienware 39 OLED"), ("Alienware27 QDOLED", "Alienware 27 QD-OLED"),
    ("Alienware25", "Alienware 25"), ("Ultra Sharp326 K", "UltraSharp 32 6K"),
    ("UltraSharp326 K", "UltraSharp 32 6K"), ("UltraSharp34", "UltraSharp 34"),
    ("UltraSharp49", "UltraSharp 49"), ("UltraSharp52", "UltraSharp 52"),
    ("Dell14 S", "Dell 14S"), ("Dell15 Laptop", "Dell 15 Laptop"), ("Dell27 Plus4 K", "Dell 27 Plus 4K"),
    ("Chromebook14", "Chromebook 14"), ("Pro14 Premium", "Pro 14 Premium"), ("Pro5 Micro", "Pro 5 Micro"),
    ("Pro5 Wireless", "Pro 5 Wireless"), ("Pro7 Webcam", "Pro 7 Webcam"), ("XPS14", "XPS 14"),
    ("Precision5", "Precision 5"), ("Precision7 R1", "Precision 7 R1"), ("Precision9 T2", "Precision 9 T2"),
    ("Rugged12 Tablet", "Rugged 12 Tablet"), ("Rugged14", "Rugged 14"), ("Tower T2", "Tower T2"),
    ("P27 Conferencing", "P27 Conferencing"), ("Area51", "Area-51"), ("ProKM555", "Pro KM555"),
    ("ProKM746", "Pro KM746"), ("GB10", "GB10"), ("GB300", "GB300"), ("Arm MDA20", "Arm MDA20"),
    ("Orin Nano Super", "Orin Nano Super"), ("Kyber800 VDC", "Kyber 800 VDC"), ("A100", "A100"),
    ("DDR5 DIMM", "DDR5 RDIMM"), ("Blue Field3", "BlueField-3"), ("RTX5090", "RTX 5090"),
    ("Pro Rugged", "Pro Rugged"), ("SN6000", "SN6000"),
]


def product_name(twin: str) -> str:
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", twin)
    s = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", s)
    for a, b in _JOINS:
        s = s.replace(a, b)
    if s.startswith("Nvidia "):
        s = "NVIDIA " + s[len("Nvidia "):]
    return re.sub(r"\s+", " ", s).strip()


def components() -> list[dict[str, Any]]:
    return json.loads((REPO / "components.json").read_text())["components"]


def default_target(c: dict[str, Any]) -> dict[str, Any]:
    name, family = c["name"], c.get("family", "")
    has_backend = (REPO / c["directory"] / "backend" / "app" / "main.py").exists()
    if not has_backend:
        hw, why = False, f"no backend ({c.get('status')})"
    elif name.startswith("Physics"):
        hw, why = False, "a physics app over several products, not one product"
    elif name in NOT_HARDWARE:
        hw, why = False, NOT_HARDWARE[name]
    elif family in ("management", "composition", "lifecycle"):
        hw, why = False, f"{family} family"
    elif family == "platform" and name != "DellVxRail":
        hw, why = False, "platform software"
    else:
        hw, why = True, ""
    t: dict[str, Any] = {"hardware": hw}
    if not hw:
        t["reason"] = why
        return t
    t.update({"product": product_name(name), "model": strong_tokens(product_name(name)),
              "view": VIEW_BY_FAMILY.get(family, "any"), "anatomy": None, "urls": [], "pages": [], "exclude": []})
    return t


def load_targets() -> dict[str, dict[str, Any]]:
    return json.loads(TARGETS.read_text())["targets"] if TARGETS.exists() else {}


def save_targets(targets: dict[str, dict[str, Any]]) -> None:
    doc = {
        "about": ("One entry per component. hardware: whether there is an object to photograph. "
                  "product: the search name. view: the side to look for (overhead, front, rear, side or any). "
                  "model: model numbers that must appear in a scraped image's URL or alt text. "
                  "anatomy: which map when /api/anatomy returns several (index or id; null is the first). "
                  "urls: direct image URLs to try first. pages: extra web pages to take images from. "
                  "exclude: image URLs never to use. Hand edits survive 'init'."),
        "targets": dict(sorted(targets.items())),
    }
    TARGETS.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")


def _map_name(twin: str) -> tuple[str, list[str]] | None:
    try:
        name = str(anatomy(twin).get("name") or "")
    except Exception:  # noqa: BLE001 - fall back to the directory name
        return None
    model = strong_tokens(name)
    name = re.split(r" · | — | - ", name)[0]
    name = re.sub(r",? schematic$|\s*\([^)]*\)$", "", name.strip())
    return (name.strip(), model) if name.strip() else None


def cmd_init(_args) -> int:
    old = load_targets()
    new: dict[str, dict[str, Any]] = {}
    fresh = [c for c in components() if c["name"] not in old and default_target(c)["hardware"]]
    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        names = dict(zip([c["name"] for c in fresh], ex.map(lambda c: _map_name(c["name"]), fresh)))
    for c in components():
        t = default_target(c)
        if names.get(c["name"]):
            t["product"], t["model"] = names[c["name"]]   # the twin's own name for its product
        if c["name"] in old:
            kept = old[c["name"]]
            if kept.get("hardware") == t["hardware"]:
                t.update(kept)
            else:
                t = kept   # a hand decision on hardware wins over the rule
        new[c["name"]] = t
    save_targets(new)
    hw = sum(1 for t in new.values() if t["hardware"])
    print(f"wrote {TARGETS.relative_to(REPO)}: {len(new)} components, {hw} hardware")
    return 0


# --- settings -----------------------------------------------------------------


def load_env() -> None:
    """Read tools/photo_compare/.env without overriding the real environment."""
    if not ENV_FILE.exists():
        return
    for line in ENV_FILE.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        v = v.split(" #", 1)[0].strip().strip('"').strip("'")
        if k.strip() and v and k.strip() not in os.environ:
            os.environ[k.strip()] = v


# --- the twin's map -----------------------------------------------------------

_ANATOMY_SNIPPET = r'''
import json, sys
sys.path.insert(0, "../..")
from fastapi.testclient import TestClient
from app.main import app
r = TestClient(app).get("/api/anatomy")
print(json.dumps(r.json() if r.status_code == 200 else None))
'''


def anatomy(twin: str, which: Any = None) -> dict[str, Any]:
    """The twin's map at reading level 3, from its own backend in a fresh interpreter."""
    backend = REPO / twin / "backend"
    p = subprocess.run([sys.executable, "-c", _ANATOMY_SNIPPET], cwd=backend,
                       capture_output=True, text=True, timeout=180)
    if p.returncode != 0:
        raise RuntimeError(f"{twin}: /api/anatomy failed: {p.stderr.strip()[-300:]}")
    data = json.loads(p.stdout.strip().splitlines()[-1])
    if isinstance(data, list):
        if not data:
            raise RuntimeError(f"{twin}: /api/anatomy is empty")
        if isinstance(which, int):
            data = data[which]
        elif isinstance(which, str):
            data = next(d for d in data if d.get("id") == which)
        else:
            data = data[0]
    if not isinstance(data, dict) or not data.get("regions"):
        raise RuntimeError(f"{twin}: /api/anatomy has no regions")
    return data


def map_extent(a: dict[str, Any]) -> tuple[float, float]:
    w = a.get("width") or max(r["x"] + r["w"] for r in a["regions"])
    h = a.get("height") or max(r["y"] + r["h"] for r in a["regions"])
    return float(w), float(h)


def render_map(a: dict[str, Any], width: int = 1400) -> bytes:
    """The map as a PNG: every region a box with its id, coloured by kind."""
    from PIL import Image, ImageDraw, ImageFont

    mw, mh = map_extent(a)
    scale = width / mw
    height = max(200, int(mh * scale))
    img = Image.new("RGB", (width, height), (250, 250, 250))
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 15)
    except OSError:
        font = ImageFont.load_default()
    kinds = sorted({r.get("kind", "") for r in a["regions"]})
    palette = [(31, 119, 180), (255, 127, 14), (44, 160, 44), (214, 39, 40), (148, 103, 189),
               (140, 86, 75), (227, 119, 194), (127, 127, 127), (188, 189, 34), (23, 190, 207)]
    colour = {k: palette[i % len(palette)] for i, k in enumerate(kinds)}
    # Big boxes first, so small ones sit on top and stay readable.
    for r in sorted(a["regions"], key=lambda r: -r["w"] * r["h"]):
        x0, y0 = r["x"] * scale, r["y"] * scale
        x1, y1 = (r["x"] + r["w"]) * scale, (r["y"] + r["h"]) * scale
        c = colour[r.get("kind", "")]
        d.rectangle([x0, y0, x1, y1], outline=c, width=3, fill=tuple(int(v * 0.15 + 255 * 0.85) for v in c))
        d.text((x0 + 4, y0 + 3), r["id"], fill=(20, 20, 20), font=font)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def regions_for_prompt(a: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for r in a["regions"]:
        desc = re.sub(r"\s+", " ", str(r.get("description", "")))
        out.append({"id": r["id"], "label": r.get("label", ""), "kind": r.get("kind", ""),
                    "x": r["x"], "y": r["y"], "w": r["w"], "h": r["h"],
                    "description": desc[:240] + ("…" if len(desc) > 240 else "")})
    return out


# --- the web -------------------------------------------------------------------


def http_get(url: str, *, timeout: int = 25, limit: int = 25_000_000) -> tuple[bytes, str]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(limit), r.headers.get("Content-Type", "")


class _Images(html.parser.HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.found: list[tuple[str, str]] = []   # (url, alt)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta" and (a.get("property") or a.get("name")) in ("og:image", "twitter:image"):
            if a.get("content"):
                self.found.append((a["content"], "og:image"))
        elif tag == "img":
            alt = a.get("alt") or ""
            for key in ("data-orig-file", "data-large-file", "data-src", "src"):
                if a.get(key):
                    self.found.append((a[key], alt))
                    break
            srcset = a.get("srcset") or a.get("data-srcset")
            if srcset:
                best = max((s.strip().split(" ") for s in srcset.split(",") if s.strip()),
                           key=lambda parts: int(re.sub(r"\D", "", parts[1]) or 0) if len(parts) > 1 else 0)
                self.found.append((best[0], alt))
        elif tag == "a" and re.search(r"\.(jpe?g|png|webp)(\?|$)", a.get("href") or "", re.I):
            self.found.append((a["href"], "link"))


_WP_SIZE = re.compile(r"-\d{2,4}x\d{2,4}(?=\.(jpe?g|png|webp)$)", re.I)


def images_on_page(page: str) -> list[dict[str, Any]]:
    try:
        raw, ctype = http_get(page, limit=4_000_000)
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return []
    if "html" not in ctype:
        return []
    return parse_images(raw.decode("utf-8", "replace"), page)


def parse_images(markup: str, page: str) -> list[dict[str, Any]]:
    """Every image a page shows or links, at full size where WordPress allows."""
    parser = _Images()
    try:
        parser.feed(markup)
    except Exception:  # noqa: BLE001 - a broken page gives what it gave
        pass
    out, seen = [], set()
    for src, alt in parser.found:
        url = urllib.parse.urljoin(page, src.strip())
        if not url.startswith("http"):
            continue
        url = _WP_SIZE.sub("", url).replace(" ", "%20")   # WordPress: the full-size original
        if url in seen:
            continue
        seen.add(url)
        out.append({"url": url, "page": page, "alt": alt, "source": "page"})
    return out


def commons_candidates(product: str, model: list[str] | None = None) -> list[dict[str, Any]]:
    pages: dict[str, Any] = {}
    brand = "nvidia" if "nvidia" in product.lower() else "dell"
    for query in (f'"{product}"', " ".join([brand] + model_tokens(product, model)[:1])):
        params = {"action": "query", "format": "json", "generator": "search", "gsrnamespace": "6",
                  "gsrsearch": f"{query} filetype:bitmap", "gsrlimit": "20", "prop": "imageinfo",
                  "iiprop": "url|size|extmetadata", "iiurlwidth": "1600"}
        try:
            raw, _ = http_get(f"{COMMONS_API}?{urllib.parse.urlencode(params)}")
            pages.update(json.loads(raw).get("query", {}).get("pages", {}))
        except (urllib.error.URLError, TimeoutError, OSError, ValueError):
            continue
    from twinkit.images import LicenceRefused, classify_licence

    out = []
    for p in pages.values():
        info = (p.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata", {})
        lic_name = meta.get("LicenseShortName", {}).get("value")
        lic_code = meta.get("License", {}).get("value")
        try:
            family = classify_licence(lic_name, lic_code).family
            klass = "open"
        except LicenceRefused:
            family, klass = None, "reference"
        author = re.sub(r"<[^>]+>", "", meta.get("Artist", {}).get("value", "")).strip()
        out.append({"url": (info.get("thumburl") or info.get("url") or "").split("?")[0],
                    "page": info.get("descriptionurl"),
                    "alt": p.get("title", ""), "source": "commons", "commons": p.get("title"),
                    "licence_class": klass, "licence": lic_name, "licence_family": family,
                    "author": author, "width": info.get("width")})
    return out


def research_asset_urls(twin: str) -> list[dict[str, Any]]:
    path = REPO / "RESEARCH_ASSETS.md"
    if not path.exists():
        return []
    text = path.read_text()
    m = re.search(rf"^## {re.escape(twin)}\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not m:
        return []
    urls = re.findall(r"https?://[^\s)>\]|]+\.(?:jpe?g|png|webp)", m.group(1), re.I)
    return [{"url": u, "page": u, "alt": "RESEARCH_ASSETS.md", "source": "research"} for u in dict.fromkeys(urls)]


def cited_pages(twin: str) -> list[str]:
    path = REPO / twin / "sources.json"
    if not path.exists():
        return []
    data = json.loads(path.read_text())
    entries = data if isinstance(data, list) else data.get("sources", [])
    return [e["url"] for e in entries if isinstance(e, dict) and str(e.get("url", "")).startswith("http")
            and not str(e["url"]).lower().endswith(".pdf")]


def _words(*alts: str) -> re.Pattern:
    return re.compile(r"(?<![a-z])(?:" + "|".join(alts) + r")(?![a-z])", re.I)


_GOOD = _words("top", "overhead", "inside", "internals?", "interior", "open", "cover", "teardown",
               "overview", "motherboard", "chassis", "above", "layout", "tray", "sled", "lid")
_BAD = _words("logo", "icon", "avatar", "gravatar", "sprite", "banner", "emoji", "badge", "button",
              "author", "profile", "ads?", "pixel", "spacer", "placeholder", "social", "share",
              "newsletter", "chart", "graph", "slide", "benchmark", "results?", "performance",
              "screenshot", "table", "kubernetes", "webinar", "podcast", "video", "thumbnail")
_FRONT = _words("front", "bezel", "rear", "back", "ports")
_OTHER_BRANDS = _words("supermicro", "hpe", "lenovo", "asus", "gigabyte", "asrock", "cisco", "arista",
                       "juniper", "msi", "acer", "hp", "inspur", "quanta", "wiwynn", "amd" if False else "x-none")


def strong_tokens(name: str) -> list[str]:
    """Model numbers in a name: letters and digits together, three characters or more."""
    toks = [t for t in re.split(r"[^a-z0-9]+", name.lower())
            if len(t) >= 3 and re.search(r"\d", t) and re.search(r"[a-z]", t)]
    return list(dict.fromkeys(toks))


def model_tokens(product: str, model: list[str] | None = None) -> list[str]:
    """The parts of a product name that identify it: those with a digit (r760, xe9680, a100)."""
    if model:
        return [m.lower() for m in model]
    toks = [t for t in re.split(r"[^a-z0-9]+", product.lower()) if re.search(r"\d", t) and len(t) > 1]
    return toks or [t for t in re.split(r"[^a-z0-9]+", product.lower())
                    if len(t) > 3 and t not in ("dell", "nvidia", "with", "monitor", "wireless")]


def score(c: dict[str, Any], product: str, view: str, model_list: list[str] | None = None) -> float:
    text = re.sub(r"%20|[_\-./]", " ", f"{c['url'].split('?')[0]} {c.get('alt', '')}").lower()
    flat = text.replace(" ", "")
    s = 0.0
    model = model_tokens(product, model_list)
    hits = 1 if any(re.search(rf"(?<![a-z0-9]){re.escape(t)}(?![a-z0-9])", text)
                    or ((len(t) >= 6 or c.get("source") == "commons") and t in flat) for t in model) else 0
    brand = "nvidia" if "nvidia" in product.lower() else "dell"
    if hits and (brand in flat or "poweredge" in flat or "alienware" in flat):
        s += 2.0
    if _OTHER_BRANDS.search(text):
        s -= 5.0
    s += 4.0 * hits
    if c.get("source") in ("page", "research") and model and not hits:
        s -= 6.0          # an image on the page that does not name the product is usually not it
    if view in ("overhead", "any"):
        s += 2.0 * len(_GOOD.findall(text))
    if view not in ("any", "overhead") and re.search(view, text, re.I):
        s += 3.0
    if view == "overhead" and _FRONT.search(text):
        s -= 1.0
    s -= 6.0 * len(_BAD.findall(text))
    if c.get("source") == "commons":
        s += 1.0 + (3.0 if c.get("licence_class") == "open" else 0.0)
    if c.get("source") == "manual":
        s += 100.0
    if c.get("source") == "chosen-page":
        s += 2.0
    if re.search(r"\.svg|\.gif|special:", c["url"], re.I):
        s -= 50.0
    if re.search(r"height-1\d\d|-\d{2,3}x\d{2,3}\b|150x150|thumb(?!\.wikimedia)", c["url"], re.I):
        s -= 2.0
    return s


#: Reasoning models (Cerebras qwen-3.8-27b reasons by default) spend answer
#: tokens on thinking first, so the limits below leave room for it.

#: Review sites whose WordPress search finds a product's own article, with the
#: cover-off photographs these sites are known for. Photos found this way are
#: always 'reference': copyrighted, used for the comparison only.
REVIEW_SEARCH = ("https://www.servethehome.com/?s={q}", "https://www.storagereview.com/?s={q}")


class _Links(html.parser.HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.hrefs: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.hrefs.append(href)


def review_articles(product: str, model_list: list[str] | None = None, per_site: int = 2) -> list[str]:
    model = model_tokens(product, model_list)
    if not model or not any(re.search(r"\d", t) for t in model):
        return []          # a name without a model number finds everything and nothing
    brand = "nvidia" if "nvidia" in product.lower() else ("alienware" if "alienware" in product.lower() else "dell")
    out: list[str] = []
    q = urllib.parse.quote_plus(model[0])
    for pattern in REVIEW_SEARCH:
        url = pattern.format(q=q)
        try:
            raw, ctype = http_get(url, limit=3_000_000)
        except (urllib.error.URLError, TimeoutError, OSError, ValueError):
            continue
        if "html" not in ctype:
            continue
        links = _Links()
        try:
            links.feed(raw.decode("utf-8", "replace"))
        except Exception:  # noqa: BLE001
            pass
        host = urllib.parse.urlparse(url).netloc
        found = []
        for h in links.hrefs:
            h = urllib.parse.urljoin(url, h)
            u = urllib.parse.urlparse(h)
            slug = u.path.lower().replace("-", "")
            clean = f"{u.scheme}://{u.netloc}{u.path}"
            if u.netloc == host and any(t in slug for t in model) and brand in slug \
                    and "/tag/" not in u.path and "/category/" not in u.path and "/page/" not in u.path \
                    and clean not in found and clean.rstrip("/") != f"{u.scheme}://{u.netloc}":
                found.append(clean)
        out += found[:per_site]
        time.sleep(0.5)
    return out


def to_jpeg(raw: bytes, max_side: int = MAX_SIDE) -> tuple[bytes, int, int]:
    from PIL import Image

    img = Image.open(io.BytesIO(raw))
    img = img.convert("RGB")
    w, h = img.size
    if max(w, h) > max_side:
        k = max_side / max(w, h)
        img = img.resize((int(w * k), int(h * k)))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85)
    return buf.getvalue(), w, h


# --- the model ------------------------------------------------------------------

CLASSIFY_SCHEMA = {
    "type": "object",
    "properties": {
        "is_product": {"type": "boolean"},
        "view": {"type": "string", "enum": VIEWS},
        "shows_internals": {"type": "boolean"},
        "quality": {"type": "string", "enum": ["good", "fair", "poor"]},
        "reason": {"type": "string"},
    },
    "required": ["is_product", "view", "shows_internals", "quality", "reason"],
    "additionalProperties": False,
}

COMPARE_SCHEMA = {
    "type": "object",
    "properties": {
        "photo_shows_product": {"type": "boolean"},
        "photo_view": {"type": "string", "enum": VIEWS},
        "map_relation": {"type": "string", "enum": ["same_view", "different_view", "logical_diagram"]},
        "regions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "verdict": {"type": "string", "enum": VERDICTS},
                    "photo_location": {"type": "string"},
                    "note": {"type": "string"},
                },
                "required": ["id", "verdict", "photo_location", "note"],
                "additionalProperties": False,
            },
        },
        "unmodelled": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "photo_location": {"type": "string"},
                    "note": {"type": "string"},
                },
                "required": ["name", "photo_location", "note"],
                "additionalProperties": False,
            },
        },
        "summary": {"type": "string"},
    },
    "required": ["photo_shows_product", "photo_view", "map_relation", "regions", "unmodelled", "summary"],
    "additionalProperties": False,
}

CLASSIFY_SYSTEM = (
    "You judge product photos for an educational hardware simulator. Answer only from what is "
    "visible in the image. is_product is true only when the image shows the named product itself. "
    "It is false for a chart, a slide, a logo, a person, a facility, another vendor's or another "
    "model's hardware, or when your own reason says the image is not the named product. When the "
    "model cannot be confirmed but the hardware is consistent with it, say so in reason."
)

COMPARE_SYSTEM = (
    "You check a digital twin's component map against a real photo of the product, for an "
    "educational hardware simulator. The FIRST image is the photo. The SECOND image is the twin's "
    "map: each box is one region, labelled with its id; the JSON gives each region's label, kind, "
    "box (x, y, w, h in map units, origin top-left) and description. The map may be drawn from the "
    "same side as the photo, from a different side, or as a logical block diagram; say which in "
    "map_relation, and judge placement only when the views agree.\n\n"
    "Give exactly one entry per region id, using these verdicts:\n"
    "- match: the component is in the photo where the map puts it (relative to the other parts), "
    "at a plausible size and count.\n"
    "- moved: it is in the photo but in a clearly different place relative to its neighbours.\n"
    "- wrong_size: present and placed right, but its share of the product is clearly different.\n"
    "- wrong_count: present, but the photo shows a different number of them than the map draws.\n"
    "- not_visible: it would be hidden from this viewpoint or by covers, cables or other parts.\n"
    "- absent: the photo shows the area where it should be and it is not there.\n"
    "- not_physical: the region is not a physical part (software, a link, a logical grouping, an "
    "airflow zone) and cannot be seen.\n"
    "Be conservative: when unsure between match and another verdict, say not_visible and explain. "
    "photo_location is a short phrase like 'left third, behind the drive cage' or '' when not seen. "
    "In unmodelled, list physical components clearly visible in the photo that no region "
    "represents (at most 10, the most significant first). Do not guess part numbers."
)


def llm_complete(prompt: str, *, system: str, images: list[bytes], schema: dict[str, Any],
                 args, max_tokens: int) -> Any:
    from .llm_client import LLMError, complete

    for attempt in range(4):
        try:
            return complete(prompt, system=system, images=images, schema=schema, max_tokens=max_tokens,
                            provider=args.provider, model=args.model)
        except LLMError as e:
            if e.kind in ("rate_limited", "unavailable") and attempt < 3:
                time.sleep(5 * (attempt + 1) ** 2)
                continue
            raise


# --- find ---------------------------------------------------------------------


def twin_cache(twin: str) -> pathlib.Path:
    d = CACHE / twin
    d.mkdir(parents=True, exist_ok=True)
    return d


def gather(twin: str, t: dict[str, Any]) -> list[dict[str, Any]]:
    product, view, model = t["product"], t.get("view", "any"), t.get("model") or None
    cands: list[dict[str, Any]] = [{"url": u, "page": u, "alt": "targets.json", "source": "manual"}
                                   for u in t.get("urls", [])]
    cands += commons_candidates(product, model)
    hand = set(t.get("pages", []))
    for page in list(dict.fromkeys(t.get("pages", []) + review_articles(product, model) + cited_pages(twin))):
        for c in images_on_page(page):
            if page in hand:
                c["source"] = "chosen-page"     # a page named in targets.json: trusted to be about it
            cands.append(c)
        time.sleep(0.5)
    cands += research_asset_urls(twin)
    excluded = set(t.get("exclude", []))
    seen: dict[str, dict[str, Any]] = {}
    for c in cands:
        if c["url"] in excluded or not c.get("url"):
            continue
        c.setdefault("licence_class", "reference")
        c["score"] = score(c, product, view, model)
        if c["url"] not in seen or c["score"] > seen[c["url"]]["score"]:
            seen[c["url"]] = c
    return sorted(seen.values(), key=lambda c: -c["score"])


def download(twin: str, cands: list[dict[str, Any]]) -> list[dict[str, Any]]:
    got = []
    for c in cands:
        if len(got) >= DOWNLOAD_LIMIT:
            break
        if c["score"] < -5:
            break
        try:
            raw, ctype = http_get(c["url"])
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
            c["error"] = str(e)[:120]
            continue
        if "image" not in ctype and not re.search(r"\.(jpe?g|png|webp)", c["url"], re.I):
            continue
        if len(raw) < MIN_BYTES:
            continue
        try:
            jpeg, w, h = to_jpeg(raw)
        except Exception:  # noqa: BLE001 - not an image Pillow can read
            continue
        if w < MIN_WIDTH:
            continue
        sha = hashlib.sha256(raw).hexdigest()
        path = twin_cache(twin) / f"cand-{sha[:12]}.jpg"
        path.write_bytes(jpeg)
        c.update({"file": path.name, "sha256": sha, "width": w, "height": h})
        got.append(c)
        time.sleep(0.3)
    return got


def rank_key(c: dict[str, Any], view: str) -> tuple:
    j = c.get("judgement") or {}
    if not j:
        return (0, 0, 0, 0, c["score"])
    view_ok = view == "any" or j.get("view") == view
    internals = j.get("shows_internals") if view == "overhead" else True
    return (1 if j.get("is_product") else 0, 1 if view_ok else 0, 1 if internals else 0,
            {"good": 2, "fair": 1, "poor": 0}[j.get("quality", "poor")], c["score"])


def find_one(twin: str, t: dict[str, Any], args) -> dict[str, Any]:
    prev = CACHE / twin / "selection.json"
    old = json.loads(prev.read_text()) if prev.exists() else {}
    reuse = (not getattr(args, "refresh", False) and old.get("candidates")
             and all((CACHE / twin / c["file"]).exists() for c in old["candidates"]))
    if reuse:
        # Judge what an earlier run downloaded; the web is not searched again.
        got = [{k: v for k, v in c.items() if k not in ("judgement", "judged_by")} for c in old["candidates"]]
        found = old.get("candidates_found", len(got))
    else:
        cands = gather(twin, t)
        got = download(twin, cands)
        found = len(cands)
    view = t.get("view", "any")
    asked = 0
    for c in got:
        if asked >= args.classify:
            break
        prompt = (f"Is this a photo of the {t['product']}? From which side is it taken? "
                  f"Does it show the internal components (cover off, or the inside of an open product)?")
        r = llm_complete(prompt, system=CLASSIFY_SYSTEM, images=[(twin_cache(twin) / c["file"]).read_bytes()],
                         schema=CLASSIFY_SCHEMA, args=args, max_tokens=8000)
        c["judgement"] = r.data
        c["judged_by"] = f"{r.provider}/{r.model}"
        asked += 1
        if rank_key(c, view)[:4] == (1, 1, 1, 2):
            break
    judged = [c for c in got if c.get("judgement")]
    if args.classify == 0:
        best = got[0] if got else None       # the heuristic's first choice, unjudged
    else:
        best = max(judged, key=lambda c: rank_key(c, view)) if judged else None
        if best and not best["judgement"].get("is_product"):
            best = None
    sel = {"twin": twin, "product": t["product"], "view_wanted": view,
           "date": datetime.date.today().isoformat(), "candidates_found": found,
           "downloaded": len(got), "judged": len(judged), "pick": best, "candidates": got}
    (twin_cache(twin) / "selection.json").write_text(json.dumps(sel, indent=1, ensure_ascii=False))
    return sel


def cmd_find(args) -> int:
    targets = chosen(args)
    failures = 0
    for twin in targets:
        try:
            sel = find_one(twin, load_targets()[twin], args)
        except Exception as e:  # noqa: BLE001 - report and go on to the next twin
            print(f"{twin}: find failed: {e}")
            failures += 1
            continue
        p = sel["pick"]
        print(f"{twin}: {sel['candidates_found']} found, {sel['downloaded']} downloaded, "
              + (f"picked {(p.get('judgement') or {}).get('view', 'unjudged')} ({p['licence_class']}) {p['url']}"
                 if p else "no usable photo"))
    return 1 if failures else 0


# --- compare --------------------------------------------------------------------


def compare_one(twin: str, t: dict[str, Any], args) -> dict[str, Any]:
    sel_path = CACHE / twin / "selection.json"
    if not sel_path.exists():
        raise RuntimeError("no selection; run 'find' first")
    sel = json.loads(sel_path.read_text())
    pick = sel.get("pick")
    if not pick:
        raise RuntimeError("find picked no photo")
    photo = (CACHE / twin / pick["file"]).read_bytes()
    a = anatomy(twin, t.get("anatomy"))
    mw, mh = map_extent(a)
    regions = regions_for_prompt(a)
    prompt = (
        f"Product: {t['product']} ({a.get('name', '')}; {a.get('form_factor') or a.get('formFactor') or ''}).\n"
        f"The map is {mw:g} x {mh:g} units. Its regions:\n{json.dumps(regions, ensure_ascii=False)}\n\n"
        "Compare every region with the photo and list what the photo shows that the map does not model."
    )
    r = llm_complete(prompt, system=COMPARE_SYSTEM, images=[photo, render_map(a)], schema=COMPARE_SCHEMA,
                     args=args, max_tokens=32000)
    result = r.data
    ids = [x["id"] for x in a["regions"]]
    answered = [x["id"] for x in result.get("regions", [])]
    result["regions"] = [x for x in result.get("regions", []) if x["id"] in ids and x["verdict"] in VERDICTS]
    report = {
        "twin": twin,
        "product": t["product"],
        "anatomy": a.get("id"),
        "date": datetime.date.today().isoformat(),
        "provider": r.provider,
        "model": r.model,
        "tokens": {"input": r.input_tokens, "output": r.output_tokens},
        "cost_usd": r.cost_usd,
        "photo": {k: pick.get(k) for k in ("url", "page", "source", "licence_class", "licence", "licence_family",
                                            "author", "commons", "sha256", "width", "height", "judgement")},
        "region_ids": ids,
        "unassessed": [i for i in ids if i not in answered],
        "unknown_ids": [i for i in answered if i not in ids],
        "result": result,
    }
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / f"{twin}.json").write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n")
    return report


def tally(report: dict[str, Any]) -> dict[str, int]:
    counts = {v: 0 for v in VERDICTS}
    for x in report["result"]["regions"]:
        counts[x["verdict"]] += 1
    counts["unassessed"] = len(report["unassessed"])
    return counts


def cmd_compare(args) -> int:
    failures = 0

    def one(twin: str):
        return twin, compare_one(twin, load_targets()[twin], args)

    with cf.ThreadPoolExecutor(max_workers=args.jobs) as ex:
        futures = {ex.submit(one, twin): twin for twin in chosen(args)}
        for f in cf.as_completed(futures):
            twin = futures[f]
            try:
                _, rep = f.result()
            except Exception as e:  # noqa: BLE001
                print(f"{twin}: compare failed: {e}")
                failures += 1
                continue
            c = tally(rep)
            print(f"{twin}: " + ", ".join(f"{k} {v}" for k, v in c.items() if v)
                  + f"; {len(rep['result']['unmodelled'])} unmodelled")
    write_report()
    return 1 if failures else 0


def cmd_run(args) -> int:
    rc = cmd_find(args)
    with_pick = [t for t in chosen(args) if (CACHE / t / "selection.json").exists()
                 and json.loads((CACHE / t / "selection.json").read_text()).get("pick")]
    args.twins = with_pick
    if not with_pick:
        return rc
    return max(rc, cmd_compare(args))


# --- report, promote, status, check -----------------------------------------------


def _md(text: str) -> str:
    return re.sub(r"\s+", " ", str(text)).replace("|", "\\|").strip()


def write_report() -> None:
    targets = load_targets()
    reps = [json.loads(p.read_text()) for p in sorted(REPORTS.glob("*.json"))] if REPORTS.exists() else []
    lines = [
        "# Twin maps against product photos",
        "",
        "Generated by `python3 tools/photo_compare/photo_compare.py report` from `reports/`; do not edit.",
        "Each twin's anatomy map was compared with one photo of the product by the model named in its",
        "report. Verdicts are a model's reading of one photo: a lead to check, not a finding.",
        "Photos marked `reference` are third-party copyrighted images used for the comparison only;",
        "they are not in the repo. `open` photos may be shipped through `scripts/fetch_images.py`.",
        "",
        "| Twin | Photo | Licence | View | Match | Moved | Size | Count | Hidden | Absent | Not physical | Unmodelled | Model |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in reps:
        c = tally(r)
        ph = r["photo"]
        lines.append(
            f"| `{r['twin']}` | [{urllib.parse.urlparse(ph['url']).netloc}]({ph['url']}) | {ph['licence_class']} | "
            f"{r['result']['photo_view']} ({r['result']['map_relation'].replace('_', ' ')}) | {c['match']} | "
            f"{c['moved']} | {c['wrong_size']} | {c['wrong_count']} | {c['not_visible']} | {c['absent']} | "
            f"{c['not_physical']} | {len(r['result']['unmodelled'])} | {r['model']} |")
    hw = [n for n, t in targets.items() if t.get("hardware")]
    missing = [n for n in hw if not (REPORTS / f"{n}.json").exists()]
    lines += ["", f"{len(reps)} of {len(hw)} hardware twins have a report."]
    if missing:
        lines += ["", "No report yet: " + ", ".join(f"`{n}`" for n in missing) + "."]
    lines += ["", "## Details", ""]
    for r in reps:
        res = r["result"]
        lines += [f"### {r['twin']}", "", _md(res["summary"]), ""]
        flagged = [x for x in res["regions"] if x["verdict"] in ("moved", "wrong_size", "wrong_count", "absent")]
        for x in flagged:
            lines.append(f"- `{x['id']}`: **{x['verdict'].replace('_', ' ')}**. {_md(x['note'])}")
        for u in res["unmodelled"]:
            lines.append(f"- Not modelled: {_md(u['name'])} ({_md(u['photo_location'])}). {_md(u['note'])}")
        lines.append("")
    REPORT_MD.write_text("\n".join(lines).rstrip() + "\n")


def cmd_report(_args) -> int:
    write_report()
    print(f"wrote {REPORT_MD.relative_to(REPO)}")
    return 0


def cmd_promote(args) -> int:
    twin = args.twins[0] if args.twins else None
    if not twin:
        print("name one twin")
        return 2
    sel = json.loads((CACHE / twin / "selection.json").read_text())
    pick = sel.get("pick") or {}
    if pick.get("licence_class") != "open" or not pick.get("commons"):
        print(f"{twin}: the pick is not an openly licensed Commons file; nothing to promote")
        return 1
    path = REPO / twin / "images.json"
    doc = json.loads(path.read_text()) if path.exists() else {"images": []}
    image_id = "product-" + re.sub(r"[^a-z0-9]+", "-", twin.lower()).strip("-")
    if any(i.get("id") == image_id for i in doc["images"]):
        print(f"{twin}: {image_id} is already in images.json")
        return 0
    doc["images"].append({"id": image_id, "commons": pick["commons"],
                          "illustrates": f"the {t_product(twin)} as a whole (photo_compare pick)"})
    path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
    print(f"{twin}: added {image_id}; now run python3 scripts/fetch_images.py {twin}")
    return 0


def t_product(twin: str) -> str:
    return load_targets()[twin].get("product", twin)


def cmd_status(_args) -> int:
    for twin, t in load_targets().items():
        if not t.get("hardware"):
            continue
        sel = CACHE / twin / "selection.json"
        pick = json.loads(sel.read_text()).get("pick") if sel.exists() else None
        rep = (REPORTS / f"{twin}.json").exists()
        print(f"{twin:32} photo={'yes (' + pick['licence_class'] + ')' if pick else ('none' if sel.exists() else '-'):18}"
              f" report={'yes' if rep else '-'}")
    return 0


def problems() -> list[str]:
    out = []
    targets = load_targets()
    names = {c["name"] for c in components()}
    if set(targets) != names:
        out.append(f"targets.json and components.json differ: {sorted(set(targets) ^ names)}")
    for n, t in targets.items():
        if t.get("hardware"):
            for k in ("product", "model", "view", "urls", "pages", "exclude"):
                if k not in t:
                    out.append(f"{n}: hardware target has no {k}")
            if t.get("view") not in ("overhead", "front", "rear", "side", "any"):
                out.append(f"{n}: view {t.get('view')!r}")
        elif not t.get("reason"):
            out.append(f"{n}: not hardware, and no reason given")
    for p in sorted(REPORTS.glob("*.json")) if REPORTS.exists() else []:
        r = json.loads(p.read_text())
        if not targets.get(r.get("twin"), {}).get("hardware"):
            out.append(f"{p.name}: not a hardware target")
            continue
        ids = set(r["region_ids"])
        for x in r["result"]["regions"]:
            if x["id"] not in ids or x["verdict"] not in VERDICTS:
                out.append(f"{p.name}: bad region entry {x['id']!r} {x['verdict']!r}")
        if r["photo"].get("licence_class") not in ("open", "reference"):
            out.append(f"{p.name}: licence_class {r['photo'].get('licence_class')!r}")
    tracked = subprocess.run(["git", "ls-files", str(CACHE.relative_to(REPO))], cwd=REPO,
                             capture_output=True, text=True).stdout.split()
    if tracked:
        out.append(f"photos are tracked by git under .cache/: {tracked[:3]}")
    return out


def cmd_check(_args) -> int:
    found = problems()
    for p in found:
        print(p)
    if not found:
        print("photo_compare: targets, reports and cache are consistent")
    return 1 if found else 0


# --- main -----------------------------------------------------------------------


def chosen(args) -> list[str]:
    targets = load_targets()
    if args.twins:
        unknown = [t for t in args.twins if t not in targets]
        if unknown:
            raise SystemExit(f"unknown twin(s): {', '.join(unknown)}")
        off = [t for t in args.twins if not targets[t].get("hardware")]
        if off:
            raise SystemExit(f"not hardware in targets.json: {', '.join(off)}")
        return list(args.twins)
    return [n for n, t in targets.items() if t.get("hardware")]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["init", "find", "compare", "run", "report", "promote", "status", "check"])
    ap.add_argument("twins", nargs="*")
    ap.add_argument("--provider", help="override LLM_PROVIDER for this run")
    ap.add_argument("--model", help="override the provider's model for this run")
    ap.add_argument("--jobs", type=int, default=3, help="twins compared at once (default 3)")
    ap.add_argument("--refresh", action="store_true",
                    help="find: search the web again instead of judging earlier downloads")
    ap.add_argument("--classify", type=int, default=CLASSIFY_LIMIT,
                    help=f"candidates the model judges per twin (default {CLASSIFY_LIMIT})")
    args = ap.parse_args(argv)
    load_env()
    needs_model = args.command in ("compare", "run") or (args.command == "find" and args.classify > 0)
    if needs_model:
        from .llm_client import LLMError, check

        try:
            if args.provider:
                os.environ["LLM_PROVIDER"] = args.provider
            if args.model:
                os.environ[f"{os.environ.get('LLM_PROVIDER', 'anthropic').upper()}_MODEL"] = args.model
            print("model:", check())
        except LLMError as e:
            print(f"cannot use the model: {e.message}. Set it in tools/photo_compare/.env (see .env.example).")
            return 2
        args.provider = args.model = None   # now carried by the environment
    return {"init": cmd_init, "find": cmd_find, "compare": cmd_compare, "run": cmd_run, "report": cmd_report,
            "promote": cmd_promote, "status": cmd_status, "check": cmd_check}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
