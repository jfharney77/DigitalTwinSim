"""future_enhancements/assets/visual_adoption.json is the record of how far
spec 52 got: one row per runnable component, four visuals each. The record is
checked against the frontends, so "adopted" cannot be claimed without the
import and "na" cannot be claimed without a reason."""
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RECORD = REPO / "future_enhancements" / "assets" / "visual_adoption.json"

VISUALS = ("viz", "compare", "flow", "phoneBar")
STATES = {"adopted", "planned", "na"}

# What a frontend must contain for "adopted" to be true.
EVIDENCE = {
    # IdeaTwin is the whole page of a one-idea twin; it draws TraceViz and ControlPanel itself.
    "viz": re.compile(r"\b(TraceViz|TraceCharts|LedgerFlow|IdeaTwin)\b"),
    "compare": re.compile(r"\bCompareView\b"),
    "flow": re.compile(r"\bFlowLayer\b"),
    "phoneBar": re.compile(r"\b(tw-controls-bar|ControlPanel|IdeaTwin)\b"),
}


def _runnable():
    data = json.loads((REPO / "components.json").read_text())
    return {
        c["name"]: c["directory"]
        for c in data["components"]
        if c["status"] in ("reference", "built", "partial") and c["backendPort"]
    }


def _rows():
    return {r["twin"]: r for r in json.loads(RECORD.read_text())["twins"]}


def _frontend_source(directory: str) -> str:
    src = REPO / directory / "frontend" / "src"
    return "\n".join(
        p.read_text(encoding="utf-8", errors="replace")
        for p in sorted(src.rglob("*.tsx"))
    )


def problems(rows: dict, runnable: dict, source=_frontend_source) -> list[str]:
    out = []
    for name in sorted(set(runnable) - set(rows)):
        out.append(f"{name}: no row")
    for name in sorted(set(rows) - set(runnable)):
        out.append(f"{name}: row for a component that is not runnable")
    for name, row in sorted(rows.items()):
        if name not in runnable:
            continue
        text = None
        for v in VISUALS:
            state = row.get(v)
            if state not in STATES:
                out.append(f"{name}.{v}: state {state!r} is not one of {sorted(STATES)}")
                continue
            reason = (row.get(v + "Reason") or "").strip()
            if state == "na" and len(reason) < 12:
                out.append(f"{name}.{v}: 'na' needs a reason")
            if state == "adopted":
                if text is None:
                    text = source(runnable[name])
                if not EVIDENCE[v].search(text):
                    out.append(f"{name}.{v}: marked adopted, but the frontend does not use it")
    return out


def test_every_runnable_component_has_an_honest_row():
    found = problems(_rows(), _runnable())
    assert not found, "\n".join(found)


def test_the_check_catches_a_false_claim_a_missing_row_and_an_empty_reason():
    runnable = {"A": "A", "B": "B"}
    rows = {
        "A": {"twin": "A", "viz": "adopted", "compare": "na", "compareReason": "",
              "flow": "na", "flowReason": "nothing moves along a path here",
              "phoneBar": "maybe"},
    }
    found = problems(rows, runnable, source=lambda d: "export function App() {}")
    assert "B: no row" in found
    assert any(p.startswith("A.viz: marked adopted") for p in found)
    assert "A.compare: 'na' needs a reason" in found
    assert any(p.startswith("A.phoneBar: state 'maybe'") for p in found)
    assert not any(p.startswith("A.flow") for p in found)
