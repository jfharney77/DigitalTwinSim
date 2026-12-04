#!/usr/bin/env python3
"""Render every built component's anatomy map to a small static SVG.

There was no small picture of any twin: the landing page, the course and the
buying scenarios all referred to a twin by name only. This draws one, from the
same data the twin's own diagram is drawn from, with no browser.

    python3 scripts/gen_thumbnails.py            # write <Component>/frontend/public/thumb.svg
    python3 scripts/gen_thumbnails.py --check    # fail if any is stale or missing
    python3 scripts/gen_thumbnails.py GPU DellIR7000   # just these

It is an icon of the map, not a screenshot. Each backend's ``app.anatomy`` is
imported in-process — every backend's package is called ``app``, so they take
turns holding the name, as ``twinkit.testing.claim_backend`` arranges for the
root test suite — and its regions are drawn as rectangles coloured by kind
family in one shared dark-diagram palette. No labels, no links, none of a
twin's bespoke view.

A component whose map cannot be found or drawn gets a neutral placeholder and
is LISTED in the output with the reason. It is never skipped silently.

``scripts/gen_components.py`` reads the files this writes: run this first.
"""

from __future__ import annotations

import contextlib
import importlib
import io
import json
import pathlib
import sys
import warnings
from typing import Any
from xml.sax.saxutils import escape

ROOT = pathlib.Path(__file__).resolve().parent.parent

THUMB_NAME = "thumb.svg"
#: Where a component's thumbnail lives, relative to the component directory.
THUMB_REL = pathlib.PurePosixPath("frontend/public") / THUMB_NAME
MAX_BYTES = 20_000

#: Every thumbnail has the same canvas, so a grid of them reserves one aspect
#: ratio (16:10) whatever shape the twin's own map is. The map is fitted inside,
#: with a taller margin above and below so a corner badge laid over the picture
#: (the landing page's "Map") does not sit on a region.
CANVAS_W, CANVAS_H, PAD_X, PAD_Y = 320, 200, 14, 26

BACKGROUND = "#0f1722"
FRAME = "#243244"

#: One palette for every twin. The families are deliberately few: an icon this
#: small can carry "this is mostly storage with a network band", not 300 kinds.
#: The same colours paint the twins' own maps (scripts/gen_palette.py publishes
#: them to packages/twin-ui), and that script's --check proves every pair stays
#: apart under deuteranopia and protanopia: change a colour here, run it.
PALETTE: dict[str, str] = {
    "compute": "#70bbfb",
    "memory": "#a76ff6",
    "storage": "#e3c24c",
    "network": "#87e8a2",
    "power": "#f25751",
    "cooling": "#a0e2fc",
    "management": "#a9b1b6",
    "security": "#d95cbd",
    "other": "#59626e",
}

#: Kinds a twin draws as absent, hypothetical or somebody else's: outlined and
#: dashed here too, in the colour of the family they would otherwise have had.
DASHED_KINDS = frozenset({"ghost", "legacy", "external", "thirdparty", "farend", "offboard", "remote"})

#: kind -> family, by keyword. Order is the tie-break: ``gpumemory`` is memory,
#: ``hostdrive`` is storage, ``rackpower`` is power, ``policycache`` is security.
#: Each family has whole-word kinds (short strings that would match by accident
#: inside longer ones) and substrings.
_RULES: tuple[tuple[str, frozenset[str], tuple[str, ...]], ...] = (
    ("security",
     frozenset({"gap", "lock", "seal", "nfc", "tpm", "latch", "access", "audit"}),
     ("trust", "secur", "identity", "policy", "firewall", "vault", "verif", "verdict", "fingerprint",
      "smartcard", "attest", "detector", "classifier", "inspect", "crosscheck", "selfcheck", "boundary")),
    ("cooling",
     frozenset({"air", "fan", "hx", "cdu", "vent", "pipe", "pump", "skin", "door", "filter", "liquid"}),
     ("cool", "coldplate", "airflow", "airdoor", "thermal", "radiator", "manifold", "exchanger", "heater",
      "ambient")),
    ("power",
     frozenset({"pd", "ups", "pdu", "poe", "vrm", "rail", "feed", "load", "wall", "grid", "supply", "aux",
                "loss"}),
     ("power", "psu", "battery", "busbar", "busway", "acdc", "dcdc", "dcin", "charger", "adapter", "mains",
      "outlet", "regulator", "energy")),
    ("memory",
     frozenset({"mem", "l2", "buffer"}),
     ("memory", "dimm", "cache", "hbm", "nvram", "addressspace", "numanode")),
    ("storage",
     frozenset({"data", "bay", "pool", "lake", "share", "index", "chunk", "files", "store", "array", "media",
                "raid", "boot", "drive", "hostdrive"}),
     ("storage", "objectstore", "disk", "snapshot", "backup", "namespace", "flash", "erasure", "replication",
      "datanode", "dataserver", "database", "metadata", "userdata", "appliance", "recovery")),
    ("management",
     frozenset({"ops", "api", "scm", "me", "mode", "admin", "config", "intent", "report", "sense"}),
     ("mgmt", "manage", "bmc", "idrac", "control", "orchestrat", "console", "dashboard", "telemetry",
      "observab", "monitor", "operat", "scheduler", "coordinator", "automation", "catalog", "blueprint",
      "inventory", "baseline", "sensor", "firmware", "governor", "portal", "metrics", "insight", "analytics",
      "siem", "visibility", "registry", "manifest", "lifecycle", "service", "assistant", "profile")),
    ("network",
     frozenset({"io", "bus", "wan", "hub", "nic", "dpu", "ring", "bond", "dock", "relay", "comms", "c2c",
                "pcie", "usb", "ports", "leaf", "spine", "laser", "radio", "cable"}),
     ("net", "switch", "fabric", "link", "port", "optic", "wan", "wireless", "fiber", "cabling",
      "interconnect", "usb", "thunderbolt", "gateway", "router", "proxy", "transport", "sideband",
      "supernic", "midplane", "backplane", "connector", "fieldbus", "protocol", "ingest", "transfer")),
    ("compute",
     frozenset({"vm", "soc", "os", "nos", "roc", "core", "cores", "node", "host", "tray", "tool", "tools",
                "game", "agent", "model", "models", "module", "client", "device", "engine", "server",
                "worker", "render", "warp", "jobs"}),
     ("cpu", "gpu", "npu", "core", "compute", "processor", "accel", "asic", "hypervisor", "workload",
      "instance", "runtime", "encoder", "decoder", "endpoint", "desktop", "application", "hostos",
      "kernel", "simulation", "pipeline")),
)


def family(kind: str) -> str:
    """Which of the nine palette families a twin's kind string belongs to."""
    k = kind.lower()
    for name, whole, parts in _RULES:
        if k in whole or any(p in k for p in parts):
            return name
    return "other"


# --- reading a backend's map --------------------------------------------------


class NoMap(Exception):
    """This component has nothing the generic renderer can draw."""


def _num(value: Any) -> float:
    f = float(value)
    if f != f or f in (float("inf"), float("-inf")):
        raise NoMap("a region has a non-finite coordinate")
    return f


def _container(obj: Any) -> list[Any] | None:
    """The list of drawable things inside one map object, whatever it is called."""
    for name in ("regions", "blocks", "pillars", "zones", "nodes", "items"):
        got = obj.get(name) if isinstance(obj, dict) else getattr(obj, name, None)
        if isinstance(got, (list, tuple)) and got and all(_is_region(r) for r in got):
            return list(got)
    return None


def _field(obj: Any, name: str, default: Any = None) -> Any:
    return obj.get(name, default) if isinstance(obj, dict) else getattr(obj, name, default)


def _is_region(obj: Any) -> bool:
    try:
        return all(isinstance(_num(_field(obj, a)), float) for a in ("x", "y", "w", "h"))
    except (TypeError, ValueError, NoMap):
        return False


def _maps_in(value: Any, depth: int = 0) -> list[Any]:
    """Every map object reachable from one module-level value, in definition order."""
    if depth > 2 or isinstance(value, (str, bytes, int, float, type)) or callable(value):
        return []
    if _container(value) is not None:
        return [value]
    if isinstance(value, dict):
        children = list(value.values())
    elif isinstance(value, (list, tuple)):
        children = list(value)
    else:
        return []
    out: list[Any] = []
    for child in children:
        out.extend(_maps_in(child, depth + 1))
    return out


def find_map(module: Any) -> Any:
    """The map a component's thumbnail is drawn from.

    ``ANATOMY`` when the module has one. An app that serves several maps (the
    physics apps' personalities, GPU's dies, the twins with a failure-scenario
    map) is drawn from the first one its module defines: that is the default
    its own page opens on.
    """
    names = list(vars(module))
    for name in ["ANATOMY"] + [n for n in names if n != "ANATOMY" and not n.startswith("_")]:
        found = _maps_in(vars(module).get(name))
        if found:
            return found[0]
    raise NoMap("app.anatomy defines no object with a list of x/y/w/h regions")


@contextlib.contextmanager
def _holding_app(backend: pathlib.Path):
    """Give the name ``app`` to one backend for the length of the block."""
    stashed = {k: sys.modules.pop(k) for k in list(sys.modules) if k == "app" or k.startswith("app.")}
    sys.path.insert(0, str(backend))
    try:
        yield
    finally:
        with contextlib.suppress(ValueError):
            sys.path.remove(str(backend))
        for k in [k for k in sys.modules if k == "app" or k.startswith("app.")]:
            del sys.modules[k]
        sys.modules.update(stashed)


def load_map(directory: pathlib.Path) -> tuple[float, float, list[dict[str, Any]]]:
    """``(width, height, regions)`` for one component, or :class:`NoMap`."""
    backend = directory / "backend"
    if not (backend / "app" / "anatomy.py").exists():
        raise NoMap("no backend/app/anatomy.py")
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    with _holding_app(backend), warnings.catch_warnings(), contextlib.redirect_stdout(io.StringIO()):
        warnings.simplefilter("ignore")
        try:
            module = importlib.import_module("app.anatomy")
        except NoMap:
            raise
        except Exception as exc:  # a backend that will not import is a reason, not a crash
            raise NoMap(f"app.anatomy did not import: {type(exc).__name__}: {exc}") from exc
        amap = find_map(module)
        regions = []
        for r in _container(amap) or []:
            x, y, w, h = (_num(_field(r, a)) for a in ("x", "y", "w", "h"))
            if w <= 0 or h <= 0:
                continue
            kind = _field(r, "kind", "")
            kind = str(getattr(kind, "value", kind) or "")
            regions.append({"id": str(_field(r, "id", "")), "kind": kind, "x": x, "y": y, "w": w, "h": h})
        if not regions:
            raise NoMap("the map has no region with a positive size")
        width, height = _field(amap, "width"), _field(amap, "height")
        if not width or not height:
            vb = _field(amap, "view_box") or _field(amap, "viewBox")
            if isinstance(vb, (list, tuple)) and len(vb) == 4:
                width, height = vb[2], vb[3]
        # A map that does not state its canvas is fitted to what it draws.
        right = max(r["x"] + r["w"] for r in regions)
        bottom = max(r["y"] + r["h"] for r in regions)
        width = max(_num(width or 0), right)
        height = max(_num(height or 0), bottom)
        return width, height, regions


# --- drawing ------------------------------------------------------------------


def _n(value: float) -> str:
    """One decimal place, no trailing zero, never ``-0``: stable across runs."""
    s = f"{round(value + 0.0, 1):.1f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def _open(title: str) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {CANVAS_W} {CANVAS_H}" role="img">',
        f"<title>{escape(title)}</title>",
        f'<rect width="{CANVAS_W}" height="{CANVAS_H}" fill="{BACKGROUND}"/>',
    ]


def render(name: str, width: float, height: float, regions: list[dict[str, Any]]) -> str:
    scale = min((CANVAS_W - 2 * PAD_X) / width, (CANVAS_H - 2 * PAD_Y) / height)
    ox = (CANVAS_W - width * scale) / 2
    oy = (CANVAS_H - height * scale) / 2
    out = _open(f"{name} anatomy map")
    out.append(
        f'<rect x="{_n(ox)}" y="{_n(oy)}" width="{_n(width * scale)}" height="{_n(height * scale)}" '
        f'rx="3" fill="none" stroke="{FRAME}"/>'
    )
    # Largest first, so a band that spans the map sits under what it spans.
    ordered = sorted(regions, key=lambda r: (-(r["w"] * r["h"]), r["y"], r["x"], r["id"]))
    solid: list[str] = []
    dashed: list[str] = []
    for r in ordered:
        w, h = r["w"] * scale, r["h"] * scale
        rect = (
            f'<rect x="{_n(ox + r["x"] * scale)}" y="{_n(oy + r["y"] * scale)}" '
            f'width="{_n(w)}" height="{_n(h)}" rx="{_n(min(2.0, w / 4, h / 4))}"'
        )
        fam = family(r["kind"])
        if r["kind"].lower() in DASHED_KINDS:
            colour = PALETTE["management" if fam == "other" else fam]
            dashed.append(f'{rect} stroke="{colour}"/>')
        else:
            solid.append(f'{rect} fill="{PALETTE[fam]}"/>')
    out.append(f'<g stroke="{BACKGROUND}" stroke-width="0.8" fill-opacity="0.9">')
    out.extend(solid)
    out.append("</g>")
    if dashed:
        out.append('<g fill="none" stroke-width="1.2" stroke-dasharray="4 3">')
        out.extend(dashed)
        out.append("</g>")
    out.append("</svg>")
    return "\n".join(out) + "\n"


def render_placeholder(name: str) -> str:
    """A neutral picture for a component with no drawable map."""
    out = _open(f"{name} (no anatomy map)")
    out.append(f'<g fill="none" stroke="{PALETTE["other"]}" stroke-width="1.2" stroke-dasharray="4 3">')
    out.append('<rect x="60" y="62" width="76" height="76" rx="4"/>')
    out.append('<rect x="184" y="62" width="76" height="76" rx="4"/>')
    out.append('<path d="M136 100H184"/>')
    out.append("</g>")
    out.append("</svg>")
    return "\n".join(out) + "\n"


# --- the run ------------------------------------------------------------------


def targets(only: list[str] | None = None) -> list[dict[str, Any]]:
    """Components that get a thumbnail: everything live with a frontend."""
    comps = json.loads((ROOT / "components.json").read_text())["components"]
    out = [
        c for c in comps
        if c["status"] in ("reference", "built", "partial") and (ROOT / c["directory"] / "frontend").is_dir()
    ]
    if only:
        unknown = sorted(set(only) - {c["name"] for c in out})
        if unknown:
            raise SystemExit("no live component with a frontend called: " + ", ".join(unknown))
        out = [c for c in out if c["name"] in only]
    return sorted(out, key=lambda c: c["name"])


def thumbnail(component: dict[str, Any]) -> tuple[str, str | None]:
    """``(svg, why_placeholder)`` — ``why_placeholder`` is None for a drawn map."""
    try:
        width, height, regions = load_map(ROOT / component["directory"])
        svg = render(component["name"], width, height, regions)
        if len(svg.encode()) > MAX_BYTES:
            raise NoMap(f"the drawn map is {len(svg.encode())} bytes, over the {MAX_BYTES} limit")
        return svg, None
    except NoMap as exc:
        return render_placeholder(component["name"]), str(exc)


def main(argv: list[str]) -> int:
    check = "--check" in argv
    only = [a for a in argv if not a.startswith("--")]
    drawn, placeholders, stale = 0, [], []
    for c in targets(only or None):
        svg, why = thumbnail(c)
        path = ROOT / c["directory"] / THUMB_REL
        if why is None:
            drawn += 1
        else:
            placeholders.append((c["name"], why))
        if check:
            if not path.exists():
                stale.append(f"{c['name']}: {path.relative_to(ROOT)} is missing")
            elif path.read_text(encoding="utf-8") != svg:
                stale.append(f"{c['name']}: {path.relative_to(ROOT)} is stale")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists() or path.read_text(encoding="utf-8") != svg:
                path.write_text(svg, encoding="utf-8")
    print(f"{drawn} map thumbnail(s) drawn, {len(placeholders)} placeholder(s)")
    for name, why in placeholders:
        print(f"  placeholder: {name} — {why}")
    if check:
        if stale:
            print("thumbnails are stale — run python3 scripts/gen_thumbnails.py")
            for line in stale:
                print("  " + line)
            return 1
        print("thumbnails are current")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
