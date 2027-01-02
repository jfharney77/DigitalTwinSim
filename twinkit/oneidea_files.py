"""The files beside a one-idea twin that only repeat its data.

A twin's README, its ``sources.json``, its browser smoke manifest and its page
title say again what its backend already says. They are written from the
backend by ``scripts/idea_twins.py`` and held to it by each twin's
``test_files.py``, so a changed number cannot leave an old one behind.

Edit ``backend/app/`` and run the script; never edit these files by hand.
"""

from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
KNOWN = [("dell", "Read on Dell's pages"), ("other", "Read elsewhere"), ("arithmetic", "Worked out from those"),
         ("memory", "From memory, not checked"), ("illustrative", "Chosen for this example")]


def _number(v: float) -> str:
    return f"{v:,.4f}".rstrip("0").rstrip(".")


def _cell(text: str) -> str:
    return text.replace("|", "\\|")


def source_checks(twin: str) -> dict[str, dict]:
    """What came of asking for a twin's cited pages again, by address (``source_checks.json``)."""
    path = REPO / "source_checks.json"
    return json.loads(path.read_text()).get(twin, {}) if path.exists() else {}


class Twin:
    """One twin's served content, read from its imported ``app`` package."""

    def __init__(self, directory: Path) -> None:
        from app import anatomy, catalog, engine, facts, main, tour  # the twin on sys.path

        self.dir = directory
        self.name = directory.name
        self.anatomy = anatomy.ANATOMY
        self.pictures_seen: str = getattr(anatomy, "PICTURES_SEEN", "")
        self.catalog = catalog.CATALOG
        self.response = engine.respond()
        self.trace = self.response.trace
        self.changes: list[str] = list(getattr(facts, "CHANGES", []))
        self.tour = tour.TOUR_RESPONSE.tour
        self.signature = tour.SIGNATURE_STEP_ID
        self.route = next(r.path for r in main.app.routes if getattr(getattr(r, "response_model", None), "__name__", "") == "IdeaResponse")
        self.title = re.search(r'TITLE = "([^"]+)"', (directory / "frontend/src/product.ts").read_text()).group(1)
        row = json.loads((REPO / "components.json").read_text())["components"]
        self.row = next(c for c in row if c["name"] == self.name)

    # ---- frontend/smoke.json ----------------------------------------------------

    def smoke(self) -> str:
        act = [s for s in self.trace if s.phase != "setup"]
        first, middle = self.trace[0], act[len(act) // 2]
        part = self.anatomy.regions[0]
        sig = next(s for s in self.tour.steps if s.id == self.signature)

        def play(click: str, watch: str, times: int = 1) -> dict:
            return {"click": click, "watch": watch, "times": times}

        routes = [
            dict(hash="", name="trace", svg=True, visible=[".phase", ".poweron-desc", ".legend, .tw-legend", ".tw-traceviz"],
                 text=[self.title, first.label, f"1 / {len(self.trace)}"], play=play("button:text-is('Step')", ".phase", 3)),
            dict(hash=f"#step={middle.step}", name="the-act", svg=True, visible=[".phase", ".ledger .ledger-total"],
                 text=[middle.label, middle.ledger.total_label], play=play("button:text-is('Reset')", ".phase")),
        ]
        if self.response.what_if:
            routes[1]["visible"].append(".idea-whatif select")
            routes[1]["text"].append(self.response.what_if.title)
        routes.append(dict(hash="#anatomy", name="anatomy", svg=True, visible=[".an-panel .stat", ".an-sources a", ".idea-facts li"],
                           text=["Overview", "Where the numbers come from", self.anatomy.name]))
        if self.anatomy.live_pictures:
            routes.append(dict(hash="#anatomy", name="live-compare", svg=True,
                               visible=[".pk-photo img", ".pk-credit", ".pk-hotspot >> nth=0", ".lc-source a", ".lc-part .lc-drawn >> nth=0"],
                               text=["Part by part", self.anatomy.live_pictures[0].credit]))
        routes += [
            dict(hash=f"#anatomy/{part.id}", name="anatomy-part", svg=True, visible=[".an-kind"], text=[part.label]),
            dict(hash="#components", name="components", svg=True, visible=[".cat-section .cat-card", ".cat-index button"],
                 text=[self.catalog[0].name, self.catalog[1].name], play=play(".cat-index button >> nth=2", ".cat-map .mini")),
            dict(hash="#usecases", name="usecases", svg=True, visible=[".uc-build table tbody tr", ".uc-tabs button"], text=["Build sheet"],
                 play=play(".uc-tabs button:not(.active) >> nth=0", ".an-hero h2")),
            dict(hash="#tour", name="tour", svg=True, visible=[".tour-caption"], text=[self.tour.steps[0].title],
                 play=play("button:text-is('Next')", ".tour-caption", 2)),
            dict(hash=f"#tour/{self.signature}", name="tour-signature", svg=True, visible=[".tour-caption", ".tour-step-current"], text=[sig.title],
                 play=play("button:text-is('Previous')", ".tour-caption")),
        ]
        head = {"livePictureHosts": ["dl.dell.com"]} if self.anatomy.live_pictures else {}
        return json.dumps({**head, "routes": routes}, indent=2, ensure_ascii=False) + "\n"

    # ---- sources.json --------------------------------------------------------------

    def sources(self) -> str:
        """Every page the facts and pictures cite: read through a summary, or a picture looked at.

        ``source_checks.json`` at the repo root says which of them were later opened and compared
        with the facts word for word, and why the others could not be.
        """
        pages: dict[str, dict] = {}

        def add(url: str, label: str, how: str, date: str, supports: str, where: str) -> None:
            e = pages.setdefault(url, dict(url=url, label=None, publisher=publisher(url, label), howRead=how, dateAccessed=date, supports=[], citedIn=[]))
            e["dateAccessed"] = max(e["dateAccessed"], date)
            if supports not in e["supports"]:
                e["supports"].append(supports)
            e["citedIn"] = sorted({*e["citedIn"], where, "README.md"})

        for f in self.anatomy.facts:
            if f.source:
                add(f.source.url, f.source.label, "summarised", f.read_on, f.text, "backend/app/facts.py")
        for p in self.anatomy.live_pictures:
            read = self.pictures_seen
            add(p.page_url, p.page_label, "summarised", read, "Dell's names for the parts in its picture", "backend/app/anatomy.py")
            add(p.image_url, p.page_label, "opened", read, "Where the outlined parts are in the machine", "backend/app/anatomy.py")
        app = {p.relative_to(self.dir).as_posix(): p.read_text() for p in sorted((self.dir / "backend/app").glob("*.py"))}
        for url, e in pages.items():
            # A URL built from pieces is not one literal; citedIn names files where the whole address stands.
            e["citedIn"] = sorted({w for w, text in app.items() if url in text} | {"README.md"})
            check = source_checks(self.dir.name).get(url)
            if check:  # the page itself was asked for again and compared with the facts
                if check["opened"]:
                    e["howRead"], e["dateAccessed"] = "opened", check["checked"]
                if "note" in check:
                    e["note"] = f"{check['checked']}: {check['note']}"
        return json.dumps([pages[u] for u in sorted(pages)], indent=1, ensure_ascii=False) + "\n"

    # ---- README.md --------------------------------------------------------------------

    def readme(self) -> str:
        r, a = self.row, self.anatomy
        act = [s for s in self.trace if s.phase == self.response.act_phase]
        ledger = act[0].ledger
        at = [s.id for s in self.tour.steps].index(self.signature)
        heads = [row.label for row in ledger.rows]
        out = [
            f"# {self.name}", "",
            f"A twin of {a.name}. Its one idea: **{r['description']}**", "",
            "<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->", "",
            f"Spec: [`product_specs/{self.name}.md`](../product_specs/{self.name}.md). Shared parts: `twinkit/oneidea.py` for the data, "
            "`IdeaTwin` in `packages/twin-ui` for the page.", "",
            "## Start it", "", "```bash", f"scripts/dev.sh {self.name}        # backend :{r['backendPort']}, frontend :{r['frontendPort']}", "```", "",
            f"Trace endpoint: `GET {self.route}` ({len(self.trace)} steps, the last {len(act)} of them the act, `{self.response.act_phase}`). Also "
            "`/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. "
            f"The tour's signature step is `{self.signature}` (`#tour/{self.signature}`); the beat before it, `{self.tour.steps[at - 1].id}`, carries the question.", "",
            "## The act", "",
            f"{ledger.title}, in {ledger.unit}. The rows add to the last column on every step.", "",
            "| Step | Label | " + " | ".join(_cell(h) for h in heads) + f" | {_cell(ledger.total_label)} |",
            "|---|---|" + "---|" * (len(heads) + 1),
            *[f"| {s.step} | {_cell(s.label)} | " + " | ".join(_number(x.value) for x in s.ledger.rows) + f" | {_number(s.ledger.total)} |" for s in act], "",
        ]
        if self.response.what_if:
            w = self.response.what_if
            out += ["Under the map the reader sets " + " and ".join(f"\"{k.label}\" ({len(k.options)} choices)" for k in w.knobs)
                    + f". The page looks up one of {len(w.cells)} answers the engine worked out beforehand.", ""]
        if a.live_pictures:
            out += ["## Dell's pictures beside the drawing", ""]
            out += [f"- **{p.label}:** {len(p.hotspots)} outlined parts. [Dell's page]({p.page_url}), [the picture]({p.image_url})." for p in a.live_pictures]
            out += ["", "The pictures are Dell's. They are loaded from `dl.dell.com` each time the page opens and are not in this repo. Outlines were traced "
                    "by eye, so an edge can be a few pixels out.", ""]
        out += ["## Where the numbers come from", ""]
        for known, title in KNOWN:
            rows = [f for f in a.facts if f.known == known]
            if rows:
                out += [f"**{title}**", ""]
                out += [f"- {f.text}" + (f" [{f.source.label}]({f.source.url}), read {f.read_on}." if f.source else "") for f in rows]
                out += [""]
        out += ["Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.", ""]
        if self.changes:
            out += ["## What differs from the spec", "", *[f"- {c}" for c in self.changes], ""]
        out += ["## Invariants (pytest)", "", f"`backend/tests/test_idea.py`, this twin's own:", "",
                *[f"- {name}" for name in self.invariants()], "",
                "The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, "
                "every line has room, the what-if answers differ, and the tour asks before it shows.", ""]
        return "\n".join(out)

    def invariants(self) -> list[str]:
        tree = ast.parse((self.dir / "backend/tests/test_idea.py").read_text())
        return [n.name.removeprefix("test_").replace("_", " ") for n in tree.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]

    # ---- frontend/index.html -------------------------------------------------------------

    def index_html(self) -> str:
        text = (self.dir / "frontend/index.html").read_text()
        return re.sub(r"<title>[^<]*</title>", f"<title>{self.title}: a digital twin</title>", text)

    def files(self) -> dict[str, str]:
        return {"README.md": self.readme(), "sources.json": self.sources(), "frontend/smoke.json": self.smoke(), "frontend/index.html": self.index_html()}


def publisher(url: str, label: str) -> str:
    host = re.sub(r"^https?://(www\.)?", "", url).split("/")[0]
    if host.endswith(("dell.com", "delltechnologies.com")):
        return "Dell Technologies"
    return label.split(",")[0] if "," in label else host


def stale(directory: Path) -> list[str]:
    twin = Twin(directory)
    return [name for name, text in twin.files().items() if not (directory / name).exists() or (directory / name).read_text() != text]


def write(directory: Path) -> list[str]:
    twin = Twin(directory)
    changed = []
    for name, text in twin.files().items():
        path = directory / name
        if not path.exists() or path.read_text() != text:
            path.write_text(text)
            changed.append(name)
    return changed


def assert_files_current(directory: Path) -> None:
    """The README, sources, smoke manifest and title still say what the backend says."""
    twin = Twin(directory)
    assert twin.row["traceEndpoint"] == twin.route, f"components.json has {twin.row['traceEndpoint']}, the twin serves {twin.route}"
    old = stale(directory)
    assert not old, f"{directory.name}: {', '.join(old)} out of date; run: python3 scripts/idea_twins.py {directory.name}"


if __name__ == "__main__":  # called by scripts/idea_twins.py, one process per twin
    where = Path(sys.argv[2])
    found = stale(where) if sys.argv[1] == "check" else write(where)
    print(json.dumps(found))
