"""Negative coverage for ``twinkit.testing`` — the helpers that guard everyone.

``assert_trace_invariants``, ``assert_deterministic``, ``assert_engine_is_pure``,
``assert_tour_invariants`` and ``assert_lab_invariants`` stand behind thousands
of component tests. If one of their checks were inverted, or skipped by a
guard, every one of those tests would stay green while checking nothing. So
each rule a helper enforces has a case here that breaks **only that rule** and
must raise with that rule's own message.

The fixtures are not toys. They are a real narrative twin's trace, map and tour
(``DellPowerStore``) and a real physics app's trace and graded labs
(``DellPowerEdgeR760Thermal``), loaded in-process under private package names
the way ``compose/loader.py`` does, and then mutated one field at a time. If
either component drifts, the unmutated cases at the bottom fail first and say
so.

The cases live in one table, ``CASES``, because two things read it: the
parametrized test at the bottom of this file, and
``test_testing_mutation.py``, which disables or inverts every check in
``twinkit/testing.py`` in turn and requires that at least one case notices.
Every case takes the module under test as ``kit`` for that reason — never
import a helper directly here.
"""

from __future__ import annotations

import importlib
import importlib.util
import pathlib
import re
import sys
import tempfile
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any, Callable

import pytest

import twinkit.testing as real_kit

REPO = pathlib.Path(__file__).resolve().parents[2]


# --- real components, loaded beside whichever backend currently owns ``app`` ---

def _component(name: str) -> Callable[[str], Any]:
    """Import ``<name>/backend/app`` as a private package; return a getter for
    its submodules. Every module involved uses relative imports, so nothing
    here reads or writes ``sys.modules['app']``."""
    package = f"_negfix_{name}"
    if package not in sys.modules:
        app_dir = REPO / name / "backend" / "app"
        spec = importlib.util.spec_from_file_location(
            package, app_dir / "__init__.py", submodule_search_locations=[str(app_dir)]
        )
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        sys.modules[package] = module
        spec.loader.exec_module(module)
    return lambda sub: importlib.import_module(f"{package}.{sub}")


_ps = _component("DellPowerStore")
_th = _component("DellPowerEdgeR760Thermal")

# A narrative twin: one fixed trace, a map, a tour.
PS_TRACE = _ps("engine").simulate()
PS_MAP = _ps("anatomy").ANATOMY
PS_PHASES = list(dict.fromkeys(s.phase for s in PS_TRACE))
PS_TOUR_MODULE = _ps("tour")
PS_RESPONSE = PS_TOUR_MODULE.TOUR_RESPONSE
PS_SIGNATURE = PS_TOUR_MODULE.SIGNATURE_STEP_ID
PS_PUBLIC = REPO / "DellPowerStore" / "frontend" / "public"
PS_STEPS = list(PS_RESPONSE.tour.steps)
PS_PHOTOS = list(PS_RESPONSE.tour.photos)
PS_PHOTO_REGIONS = dict(PS_TOUR_MODULE.PHOTO_REGIONS)
#: A step that shows a photo, the photo, and a region the map has but the step does not light.
PS_SHOWING = next(s for s in PS_STEPS if s.photo_id is not None)
PS_UNLIT = next(r.id for r in PS_MAP.regions if r.id not in PS_SHOWING.region_ids)
#: A real module that is genuinely impure: the twin's FastAPI edge.
PS_IMPURE = SimpleNamespace(
    __file__=str(REPO / "DellPowerStore" / "backend" / "app" / "main.py"),
    __name__="app.main",
)

# A physics app: a per-tick trace keyed to a map, and graded labs.
_th_models = _th("models")
_th_presets = _th("presets")
_th_labs = _th("labs")
TH_MAP = _th("anatomy").ANATOMY
TH_TRACE = _th("engine").simulate(_th_models.Scenario(
    config=_th_presets.BALANCED, workload=_th_presets.DATABASE, duration_s=30,
))[0]
LABS = list(_th_labs.LABS)
REFS = dict(_th_labs.REFERENCE_SOLUTIONS)
GAMING = {k: dict(v) for k, v in _th_labs.GAMING_ATTEMPTS.items()}
EXPLAIN_IDS = [e.id for e in _th_presets.EXPLAINS]
REGISTRY = dict(_th("leveling").registry())
PARSE_START = _th_models.Scenario.model_validate

NO_PHASES = "per-tick physics trace: one state per timestep, no narrative phases"


# --- the case table -----------------------------------------------------------

@dataclass(frozen=True)
class Case:
    helper: str                     # the function in twinkit.testing under test
    rule: str                       # the one rule this fixture breaks
    run: Callable[[Any], None]      # takes the module under test
    match: str | None               # the rule's message; None = must pass

    @property
    def id(self) -> str:
        kind = "ok" if self.match is None else "breaks"
        return f"{self.helper}:{kind}:{self.rule}".replace(" ", "-")


CASES: list[Case] = []


def breaks(helper: str, rule: str, match: str):
    def register(fn: Callable[[Any], None]) -> Callable[[Any], None]:
        CASES.append(Case(helper, rule, fn, match))
        return fn
    return register


def passes(helper: str, rule: str):
    def register(fn: Callable[[Any], None]) -> Callable[[Any], None]:
        CASES.append(Case(helper, rule, fn, None))
        return fn
    return register


def behaves(kit: Any, case: Case) -> bool:
    """Does ``case`` do what it should against ``kit``? The parametrized test
    asserts this of the real module; the mutation test asserts that for every
    mutant some case answers False."""
    try:
        case.run(kit)
    except AssertionError as exc:
        return case.match is not None and re.search(case.match, str(exc)) is not None
    except Exception:  # a mutant that crashes differently is a mutant noticed
        return False
    return case.match is None


def edit(items: list[Any], index: int, **update: Any) -> list[Any]:
    """A copy of ``items`` with one pydantic model's fields replaced."""
    out = list(items)
    out[index] = out[index].model_copy(update=update)
    return out


# --- TraceProfile: a profile has to take a position ---------------------------

@breaks("TraceProfile", "a bare profile is refused", "bare TraceProfile")
def _(kit):
    kit.TraceProfile()


@breaks("TraceProfile", "allow_bare needs a written reason, not True", "must be a written reason")
def _(kit):
    kit.TraceProfile(allow_bare=True)


@breaks("TraceProfile", "a reason too short to be one is refused", "must be a written reason")
def _(kit):
    kit.TraceProfile(phases=PS_PHASES, no_regions="n/a")


for _what, _declared in (
    ("phases", {"phases": PS_PHASES}),
    ("a map", {"anatomy": PS_MAP}),
    ("no_phases", {"no_phases": NO_PHASES}),
    ("no_regions", {"no_regions": "nothing here is keyed to the map"}),
):
    @breaks("TraceProfile", f"allow_bare cannot ride along with {_what}", "declares nothing")
    def _(kit, declared=_declared):
        kit.TraceProfile(allow_bare="because I said so, twice", **declared)


@breaks("TraceProfile", "no_phases alone is silent about regions, not bare", "anatomy=/region_ids= or no_regions")
def _(kit):
    kit.TraceProfile(no_phases=NO_PHASES, clock="t")


@breaks("TraceProfile", "no_regions alone is silent about phases, not bare", "declare phases= or no_phases")
def _(kit):
    kit.TraceProfile(no_regions="nothing here is keyed to the map")


@breaks("TraceProfile", "region_fields needs a map", "need a map to check against")
def _(kit):
    kit.TraceProfile(
        no_phases=NO_PHASES, no_regions="nothing here is keyed to the map",
        region_fields=("limiting_regions",), clock="t",
    )


@passes("TraceProfile", "no phases and no regions, both declared, is a profile")
def _(kit):
    profile = kit.TraceProfile(
        no_phases=NO_PHASES, no_regions="nothing here is keyed to the map", clock="t",
    )
    kit.assert_trace_invariants(TH_TRACE, profile)


@breaks("TraceProfile", "silence about phases is refused", "declare phases= or no_phases")
def _(kit):
    kit.TraceProfile(anatomy=PS_MAP)


@breaks("TraceProfile", "phases and no_phases together are refused", "declare phases= or no_phases")
def _(kit):
    kit.TraceProfile(phases=PS_PHASES, no_phases=NO_PHASES, anatomy=PS_MAP)


@breaks("TraceProfile", "silence about regions is refused", "anatomy=/region_ids= or no_regions")
def _(kit):
    kit.TraceProfile(phases=PS_PHASES)


@breaks("TraceProfile", "a map and no_regions together are refused", "anatomy=/region_ids= or no_regions")
def _(kit):
    kit.TraceProfile(phases=PS_PHASES, anatomy=PS_MAP, no_regions="the map is not painted here")


@breaks("TraceProfile", "painted needs a map", "need a map to check against")
def _(kit):
    kit.TraceProfile(
        no_phases=NO_PHASES, no_regions="nothing here is keyed to the map",
        painted=("region_temps",), clock="t",
    )


@breaks("TraceProfile", "no phases obliges the profile to name its clock", "name it with clock=")
def _(kit):
    kit.TraceProfile(no_phases=NO_PHASES, anatomy=TH_MAP, painted=("region_temps",))


@breaks("TraceProfile", "painted is a sequence, not a bare string", "sequence of field names")
def _(kit):
    kit.TraceProfile(no_phases=NO_PHASES, anatomy=TH_MAP, painted="region_temps", clock="t")


@breaks("TraceProfile", "an anatomy with no region list is refused", "no regions/blocks/pillars list")
def _(kit):
    profile = kit.TraceProfile(phases=PS_PHASES, anatomy=SimpleNamespace(width=100, height=70))
    kit.assert_trace_invariants(PS_TRACE, profile)


@passes("TraceProfile", "the declared opt-out is accepted")
def _(kit):
    kit.TraceProfile(allow_bare="only the ordering of this trace is under test")


# --- assert_trace_invariants: a narrative trace -------------------------------

def _ps_profile(kit, **kw):
    return kit.TraceProfile(**{"phases": PS_PHASES, "anatomy": PS_MAP, **kw})


def _mid_phase_index() -> int:
    """A step that is not the first of its phase, in a phase that is not the
    first: moving it back one phase regresses the order and still leaves every
    phase reached."""
    for i in range(1, len(PS_TRACE)):
        phase = PS_TRACE[i].phase
        if PS_TRACE[i - 1].phase == phase and PS_PHASES.index(phase) > 0:
            return i
    raise RuntimeError("DellPowerStore's trace no longer has a two-step phase")


@passes("assert_trace_invariants", "a real narrative trace")
def _(kit):
    kit.assert_trace_invariants(PS_TRACE, _ps_profile(kit))


@passes("assert_trace_invariants", "region ids given directly")
def _(kit):
    profile = kit.TraceProfile(phases=PS_PHASES, region_ids=[r.id for r in PS_MAP.regions])
    kit.assert_trace_invariants(PS_TRACE, profile)


@breaks("assert_trace_invariants", "the trace is not empty", "empty trace")
def _(kit):
    kit.assert_trace_invariants([], _ps_profile(kit))


@breaks("assert_trace_invariants", "steps are sequential from zero", "steps are not sequential from zero")
def _(kit):
    kit.assert_trace_invariants(edit(PS_TRACE, 2, step=7), _ps_profile(kit))


@breaks("assert_trace_invariants", "every phase is one that was declared", "phases not in the declared order")
def _(kit):
    kit.assert_trace_invariants(edit(PS_TRACE, 2, phase="warp"), _ps_profile(kit))


@breaks("assert_trace_invariants", "the phase order never regresses", "phase regressed from")
def _(kit):
    i = _mid_phase_index()
    earlier = PS_PHASES[PS_PHASES.index(PS_TRACE[i].phase) - 1]
    kit.assert_trace_invariants(edit(PS_TRACE, i, phase=earlier), _ps_profile(kit))


@breaks("assert_trace_invariants", "every declared phase is reached", "declared phases never reached")
def _(kit):
    profile = _ps_profile(kit, phases=[*PS_PHASES, "decommissioned"])
    kit.assert_trace_invariants(PS_TRACE, profile)


@breaks("assert_trace_invariants", "the clock strictly advances", "elapsed_seconds did not advance")
def _(kit):
    stalled = edit(PS_TRACE, 3, elapsed_seconds=PS_TRACE[2].elapsed_seconds)
    kit.assert_trace_invariants(stalled, _ps_profile(kit))


@passes("assert_trace_invariants", "strict_clock=False lets the clock hold still")
def _(kit):
    stalled = edit(PS_TRACE, 3, elapsed_seconds=PS_TRACE[2].elapsed_seconds)
    kit.assert_trace_invariants(stalled, _ps_profile(kit, strict_clock=False))


@breaks("assert_trace_invariants", "strict_clock=False still forbids running backwards", "elapsed_seconds ran backwards")
def _(kit):
    rewound = edit(PS_TRACE, 3, elapsed_seconds=PS_TRACE[2].elapsed_seconds - 1)
    kit.assert_trace_invariants(rewound, _ps_profile(kit, strict_clock=False))


@breaks("assert_trace_invariants", "a named clock must be on the state", "no clock field 't_h'")
def _(kit):
    kit.assert_trace_invariants(PS_TRACE, _ps_profile(kit, clock="t_h"))


@breaks("assert_trace_invariants", "a trace needs a step index or a clock", "neither a step index nor a clock")
def _(kit):
    unordered = [
        SimpleNamespace(phase=s.phase, active_regions=s.active_regions, cycle_cost=s.cycle_cost)
        for s in PS_TRACE
    ]
    kit.assert_trace_invariants(unordered, _ps_profile(kit))


@passes("assert_trace_invariants", "a step index alone is an ordering")
def _(kit):
    stepped = [
        SimpleNamespace(step=s.step, phase=s.phase, active_regions=s.active_regions)
        for s in PS_TRACE
    ]
    kit.assert_trace_invariants(stepped, _ps_profile(kit))


@breaks("assert_trace_invariants", "every lit region is on the map", "unknown region 'flux-capacitor'")
def _(kit):
    lit = edit(PS_TRACE, 4, active_regions=[*PS_TRACE[4].active_regions, "flux-capacitor"])
    kit.assert_trace_invariants(lit, _ps_profile(kit))


@breaks("assert_trace_invariants", "every step costs at least one cycle", "cycle_cost 0 below 1")
def _(kit):
    kit.assert_trace_invariants(edit(PS_TRACE, 1, cycle_cost=0), _ps_profile(kit))


@breaks("assert_trace_invariants", "min_cycle_cost is honoured", "below 2")
def _(kit):
    kit.assert_trace_invariants(PS_TRACE, _ps_profile(kit, min_cycle_cost=2))


@breaks("assert_trace_invariants", "declared-absent phases are absent", "declares no phases")
def _(kit):
    profile = kit.TraceProfile(no_phases=NO_PHASES, anatomy=PS_MAP, clock="elapsed_seconds")
    kit.assert_trace_invariants(PS_TRACE, profile)


# --- assert_trace_invariants: a per-tick physics trace -------------------------

def _th_profile(kit, **kw):
    base = {
        "no_phases": NO_PHASES, "anatomy": TH_MAP,
        "painted": ("region_temps",), "clock": "t",
    }
    return kit.TraceProfile(**{**base, **kw})


def _repaint(index: int, change: Callable[[dict], None]) -> list[Any]:
    temps = dict(TH_TRACE[index].region_temps)
    change(temps)
    return edit(TH_TRACE, index, region_temps=temps)


@passes("assert_trace_invariants", "a real per-tick physics trace")
def _(kit):
    kit.assert_trace_invariants(TH_TRACE, _th_profile(kit))


@breaks("assert_trace_invariants", "a painted field names only map regions", "unknown region 'warp-core' in region_temps")
def _(kit):
    kit.assert_trace_invariants(
        _repaint(5, lambda t: t.update({"warp-core": 40.0})), _th_profile(kit)
    )


@breaks("assert_trace_invariants", "a painted field paints every map region", "leaves map regions unpainted")
def _(kit):
    victim = sorted(TH_TRACE[5].region_temps)[0]
    kit.assert_trace_invariants(_repaint(5, lambda t: t.pop(victim)), _th_profile(kit))


@breaks("assert_trace_invariants", "a painted field is on every state", "no region field 'region_temps'")
def _(kit):
    states = [SimpleNamespace(t=s.t, region_temps=s.region_temps) for s in TH_TRACE]
    del states[5].region_temps
    kit.assert_trace_invariants(states, _th_profile(kit))


@breaks("assert_trace_invariants", "region_fields entries exist on the map", "unknown region 'warp-core' in region_temps")
def _(kit):
    profile = _th_profile(kit, painted=(), region_fields=("region_temps",))
    kit.assert_trace_invariants(_repaint(5, lambda t: t.update({"warp-core": 40.0})), profile)


@passes("assert_trace_invariants", "region_fields need not paint the whole map")
def _(kit):
    victim = sorted(TH_TRACE[5].region_temps)[0]
    profile = _th_profile(kit, painted=(), region_fields=("region_temps",))
    kit.assert_trace_invariants(_repaint(5, lambda t: t.pop(victim)), profile)


@breaks("assert_trace_invariants", "a declared map must have something to check", "region check would be vacuous")
def _(kit):
    kit.assert_trace_invariants(TH_TRACE, _th_profile(kit, painted=()))


@breaks("assert_trace_invariants", "the physics clock strictly advances", "t did not advance")
def _(kit):
    kit.assert_trace_invariants(edit(TH_TRACE, 6, t=TH_TRACE[5].t), _th_profile(kit))


# --- assert_deterministic -------------------------------------------------------

@passes("assert_deterministic", "a real engine run twice")
def _(kit):
    kit.assert_deterministic(_ps("engine").simulate)


@breaks("assert_deterministic", "two runs must agree", "two different traces")
def _(kit):
    runs = iter([PS_TRACE, edit(PS_TRACE, 3, power_watts=PS_TRACE[3].power_watts + 1)])
    kit.assert_deterministic(lambda: next(runs))


@breaks("assert_deterministic", "a run that produces nothing proves nothing", "produced nothing")
def _(kit):
    kit.assert_deterministic(lambda: None)


@breaks("assert_deterministic", "an empty trace proves nothing", "produced nothing")
def _(kit):
    kit.assert_deterministic(lambda: [])


@breaks("assert_deterministic", "an empty tuple proves nothing", "produced nothing")
def _(kit):
    kit.assert_deterministic(lambda: ())


# --- assert_engine_is_pure ------------------------------------------------------

@passes("assert_engine_is_pure", "a real engine")
def _(kit):
    kit.assert_engine_is_pure(_ps("engine"))


@passes("assert_engine_is_pure", "a relative import is not mistaken for a banned module")
def _(kit):
    # engine.py says ``from .leveling import L``; that is not the module ``leveling``.
    kit.assert_engine_is_pure(_ps("engine"), also_ban=("leveling", "models"))


@breaks("assert_engine_is_pure", "a module-level from-import of a banned module", r"imports \['fastapi'\]")
def _(kit):
    kit.assert_engine_is_pure(PS_IMPURE)   # main.py: ``from fastapi import ...``


@breaks("assert_engine_is_pure", "a plain import of a banned module", r"imports \['pathlib'\]")
def _(kit):
    root_conftest = SimpleNamespace(__file__=str(REPO / "conftest.py"), __name__="conftest")
    kit.assert_engine_is_pure(root_conftest, also_ban=("pathlib",))


@breaks("assert_engine_is_pure", "an import hidden inside a function", r"imports \['time'\]")
def _(kit):
    source = pathlib.Path(_ps("engine").__file__).read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as tmp:
        path = pathlib.Path(tmp) / "engine.py"
        path.write_text(
            source + "\n\ndef _stamp():\n    import time\n    return time.time()\n",
            encoding="utf-8",
        )
        kit.assert_engine_is_pure(SimpleNamespace(__file__=str(path), __name__="engine"))


# --- assert_tour_invariants -----------------------------------------------------

W, H = float(PS_MAP.width), float(PS_MAP.height)
SIG = next(i for i, s in enumerate(PS_STEPS) if s.id == PS_SIGNATURE)
#: A step that is neither the signature step nor first or last.
MID = next(i for i in range(1, len(PS_STEPS) - 1) if i != SIG)
CURSORED = [i for i, s in enumerate(PS_STEPS) if s.trace_cursor is not None]
DEEPEST = max(PS_RESPONSE.layers.values())


def tour_response(steps=None, photos=None, layers=None):
    tour = PS_RESPONSE.tour.model_copy(update={
        k: v for k, v in (("steps", steps), ("photos", photos)) if v is not None
    })
    update: dict[str, Any] = {"tour": tour}
    if layers is not None:
        update["layers"] = layers
    return PS_RESPONSE.model_copy(update=update)


def tour_call(kit, response=None, *, signature=PS_SIGNATURE, trace=PS_TRACE, **kw):
    kw.setdefault("module", PS_TOUR_MODULE)
    kw.setdefault("public_dir", PS_PUBLIC)
    kw.setdefault("photo_regions", PS_PHOTO_REGIONS)
    kit.assert_tour_invariants(
        PS_RESPONSE if response is None else response, PS_MAP, trace, signature, **kw
    )


def camera(index: int, **update: Any) -> list[Any]:
    return edit(PS_STEPS, index, camera=PS_STEPS[index].camera.model_copy(update=update))


@passes("assert_tour_invariants", "a real tour")
def _(kit):
    tour_call(kit)


@passes("assert_tour_invariants", "a bare Tour with its layer map passed beside it")
def _(kit):
    kit.assert_tour_invariants(
        PS_RESPONSE.tour, PS_MAP, PS_TRACE, PS_SIGNATURE, layers=dict(PS_RESPONSE.layers),
        photo_regions=PS_PHOTO_REGIONS,
    )


@breaks("assert_tour_invariants", "a tour has steps", "tour has no steps")
def _(kit):
    tour_call(kit, PS_RESPONSE.model_copy(update={
        "tour": PS_RESPONSE.tour.model_copy(update={"steps": []}),
    }))


@breaks("assert_tour_invariants", "step ids are unique", "duplicate step ids")
def _(kit):
    other = next(i for i in range(len(PS_STEPS)) if i not in (SIG, MID))
    tour_call(kit, tour_response(edit(PS_STEPS, MID, id=PS_STEPS[other].id)))


for _bad_id, _why in (
    ("Mixed-Case", "upper case"), ("two words", "a space"),
    ("snake_case", "an underscore"), ("", "empty"),
):
    @breaks("assert_tour_invariants", f"step ids are kebab-case ({_why})", "is not kebab-case")
    def _(kit, bad=_bad_id):
        tour_call(kit, tour_response(edit(PS_STEPS, MID, id=bad)))


@breaks("assert_tour_invariants", "the signature step exists", "signature step 'not-a-step' missing")
def _(kit):
    tour_call(kit, signature="not-a-step")


@breaks("assert_tour_invariants", "titles are not empty", "empty title")
def _(kit):
    tour_call(kit, tour_response(edit(PS_STEPS, MID, title="   ")))


@breaks("assert_tour_invariants", "scripts are not empty", "empty script")
def _(kit):
    tour_call(kit, tour_response(edit(PS_STEPS, MID, script="")))


@breaks("assert_tour_invariants", "every lit region resolves", "unknown region 'flux-capacitor'")
def _(kit):
    lit = [*PS_STEPS[MID].region_ids, "flux-capacitor"]
    tour_call(kit, tour_response(edit(PS_STEPS, MID, region_ids=lit)))


@breaks("assert_tour_invariants", "a camera has width", "camera has no area")
def _(kit):
    tour_call(kit, tour_response(camera(MID, w=0)))


@breaks("assert_tour_invariants", "a camera has height", "camera has no area")
def _(kit):
    tour_call(kit, tour_response(camera(MID, h=0)))


@breaks("assert_tour_invariants", "a camera starts on the map (x)", "camera starts off the map")
def _(kit):
    tour_call(kit, tour_response(camera(MID, x=-1.0)))


@breaks("assert_tour_invariants", "a camera starts on the map (y)", "camera starts off the map")
def _(kit):
    tour_call(kit, tour_response(camera(MID, y=-1.0)))


@breaks("assert_tour_invariants", "a camera ends on the map (x)", "runs past the map")
def _(kit):
    tour_call(kit, tour_response(camera(MID, x=W - PS_STEPS[MID].camera.w + 1.0)))


@breaks("assert_tour_invariants", "a camera ends on the map (y)", "runs past the map")
def _(kit):
    tour_call(kit, tour_response(camera(MID, y=H - PS_STEPS[MID].camera.h + 1.0)))


def _corner_to_corner() -> list[Any]:
    """Two consecutive steps framing opposite corners: no overlap, and a
    diagonal longer than the default bound of (W + H) / 2."""
    steps = camera(MID, x=0.0, y=0.0, w=4.0, h=4.0)
    nxt = MID + 1
    steps[nxt] = steps[nxt].model_copy(update={
        "camera": steps[nxt].camera.model_copy(update={"x": W - 4.0, "y": H - 4.0, "w": 4.0, "h": 4.0}),
    })
    return steps


@breaks("assert_tour_invariants", "the camera does not teleport", "camera jumps")
def _(kit):
    tour_call(kit, tour_response(_corner_to_corner()))


@passes("assert_tour_invariants", "a long move inside the stated bound is allowed")
def _(kit):
    tour_call(kit, tour_response(_corner_to_corner()), max_travel=10 * (W + H))


@breaks("assert_tour_invariants", "layers only peel inward before the last step", "layer_reveal falls at")
def _(kit):
    i = next(i for i in range(1, len(PS_STEPS) - 1) if PS_STEPS[i - 1].layer_reveal >= 1)
    lower = PS_STEPS[i - 1].layer_reveal - 1
    steps = edit(PS_STEPS, i, layer_reveal=lower)
    # Keep the rest of the tour from rising back above and falling again.
    for j in range(i + 1, len(steps) - 1):
        steps[j] = steps[j].model_copy(update={"layer_reveal": lower})
    tour_call(kit, tour_response(steps))


@breaks("assert_tour_invariants", "layer_reveal is never negative", "negative layer_reveal")
def _(kit):
    tour_call(kit, tour_response(edit(PS_STEPS, 0, layer_reveal=-1)))


@breaks("assert_tour_invariants", "the layer map covers the whole map", "layers do not match the map: missing")
def _(kit):
    layers = dict(PS_RESPONSE.layers)
    layers.pop(sorted(layers)[0])
    tour_call(kit, tour_response(layers=layers))


@breaks("assert_tour_invariants", "the layer map names only map regions", r"layers do not match the map: missing \[\], extra \['flux-capacitor'\]")
def _(kit):
    tour_call(kit, tour_response(layers={**PS_RESPONSE.layers, "flux-capacitor": 1}))


@breaks("assert_tour_invariants", "a layers= argument is checked for a bare Tour", "layers do not match the map")
def _(kit):
    layers = dict(PS_RESPONSE.layers)
    layers.pop(sorted(layers)[0])
    kit.assert_tour_invariants(PS_RESPONSE.tour, PS_MAP, PS_TRACE, PS_SIGNATURE, layers=layers)


@breaks("assert_tour_invariants", "no step reveals deeper than the deepest layer", "but the deepest layer is")
def _(kit):
    last = len(PS_STEPS) - 1
    tour_call(kit, tour_response(edit(PS_STEPS, last, layer_reveal=DEEPEST + 1)))


@breaks("assert_tour_invariants", "a trace cursor is not past the end of the trace", "outside 0\\.\\.")
def _(kit):
    tour_call(kit, tour_response(edit(PS_STEPS, CURSORED[-1], trace_cursor=len(PS_TRACE))))


@breaks("assert_tour_invariants", "a trace cursor is not negative", "outside 0\\.\\.")
def _(kit):
    tour_call(kit, tour_response(edit(PS_STEPS, CURSORED[0], trace_cursor=-1)))


@breaks("assert_tour_invariants", "the tour never runs the simulation backwards", "trace_cursor runs backwards")
def _(kit):
    later = next(i for i in CURSORED[1:] if PS_STEPS[CURSORED[0]].trace_cursor is not None)
    steps = edit(PS_STEPS, CURSORED[0], trace_cursor=len(PS_TRACE) - 1)
    assert steps[later].trace_cursor < len(PS_TRACE) - 1, "fixture: pick another step"
    tour_call(kit, tour_response(steps))


@breaks("assert_tour_invariants", "every step has a positive duration", "non-positive duration")
def _(kit):
    # Move the time to a neighbour so the tour's total length is unchanged.
    moved = PS_STEPS[MID].duration_ms
    steps = edit(PS_STEPS, MID, duration_ms=0)
    steps[0] = steps[0].model_copy(update={"duration_ms": steps[0].duration_ms + moved})
    tour_call(kit, tour_response(steps))


@breaks("assert_tour_invariants", "a tour is at least two minutes", "it must land in 120-360 s")
def _(kit):
    tour_call(kit, tour_response([s.model_copy(update={"duration_ms": 5_000}) for s in PS_STEPS]))


@breaks("assert_tour_invariants", "a tour is at most six minutes", "it must land in 120-360 s")
def _(kit):
    tour_call(kit, tour_response([s.model_copy(update={"duration_ms": 90_000}) for s in PS_STEPS]))


@breaks("assert_tour_invariants", "every photo is credited", "missing credit")
def _(kit):
    tour_call(kit, tour_response(photos=edit(PS_PHOTOS, 0, credit="  ")))


@breaks("assert_tour_invariants", "a photo URL is rooted, not relative", "is not a local file")
def _(kit):
    tour_call(kit, tour_response(photos=edit(PS_PHOTOS, 0, url=PS_PHOTOS[0].url.lstrip("/"))))


@breaks("assert_tour_invariants", "a photo URL is never a hotlink", "is not a local file")
def _(kit):
    tour_call(kit, tour_response(photos=edit(PS_PHOTOS, 0, url="//upload.example.org/array.webp")))


@breaks("assert_tour_invariants", "a photo names a file that ships", "does not exist")
def _(kit):
    tour_call(kit, tour_response(photos=edit(PS_PHOTOS, 0, url="/no-such-photo.webp")))


@passes("assert_tour_invariants", "without public_dir the file is not looked for")
def _(kit):
    response = tour_response(photos=edit(PS_PHOTOS, 0, url="/no-such-photo.webp"))
    tour_call(kit, response, public_dir=None)


@breaks("assert_tour_invariants", "a step's photo is one the tour carries", "unknown photo 'ghost'")
def _(kit):
    tour_call(kit, tour_response(edit(PS_STEPS, MID, photo_id="ghost")))


@breaks("assert_tour_invariants", "a tour that shows photos says what they show", "pass photo_regions")
def _(kit):
    tour_call(kit, photo_regions=None)


# Questions inside a tour (spec 29). The fixture question is built here, on a
# step of the real tour, so these cases do not depend on what the twin asks.

from twinkit.tour import TourChoice, TourQuestion  # noqa: E402

QUESTION = TourQuestion(
    prompt="Where is the second copy kept?",
    choices=[
        TourChoice(text="On the other node"),
        TourChoice(text="On a mirrored pair in the shared bay", correct=True),
        TourChoice(text="Nowhere until later"),
    ],
    explanation="Both copies sit on drives outside either node.",
)
NO_QUESTIONS = [s.model_copy(update={"question": None}) for s in PS_STEPS]


def asked(index: int = MID, **update: Any) -> list[Any]:
    """The real tour with exactly one question, on step ``index``."""
    return edit(NO_QUESTIONS, index, question=QUESTION.model_copy(update=update))


def choices(*flags: bool) -> list[Any]:
    return [TourChoice(text=f"Choice {i}", correct=flag) for i, flag in enumerate(flags)]


@passes("assert_tour_invariants", "a tour with no question at all")
def _(kit):
    tour_call(kit, tour_response(NO_QUESTIONS))


@passes("assert_tour_invariants", "a question with one correct choice on a middle step")
def _(kit):
    tour_call(kit, tour_response(asked()))


@passes("assert_tour_invariants", "a question may sit on the first step")
def _(kit):
    tour_call(kit, tour_response(asked(0)))


@breaks("assert_tour_invariants", "the last step carries no question", "the last step carries a question")
def _(kit):
    tour_call(kit, tour_response(asked(len(PS_STEPS) - 1)))


@breaks("assert_tour_invariants", "a question has a prompt", "question has an empty prompt")
def _(kit):
    tour_call(kit, tour_response(asked(prompt="  ")))


@breaks("assert_tour_invariants", "a question has an explanation", "question has an empty explanation")
def _(kit):
    tour_call(kit, tour_response(asked(explanation="")))


@breaks("assert_tour_invariants", "a question has at least two choices", "it needs two to four")
def _(kit):
    tour_call(kit, tour_response(asked(choices=choices(True))))


@breaks("assert_tour_invariants", "a question has at most four choices", "it needs two to four")
def _(kit):
    tour_call(kit, tour_response(asked(choices=choices(True, False, False, False, False))))


@breaks("assert_tour_invariants", "no choice is empty", "question has an empty choice")
def _(kit):
    blank = [*choices(True, False), TourChoice(text=" ")]
    tour_call(kit, tour_response(asked(choices=blank)))


@breaks("assert_tour_invariants", "no choice is offered twice", "question repeats a choice")
def _(kit):
    twice = [*choices(True, False), TourChoice(text="Choice 1")]
    tour_call(kit, tour_response(asked(choices=twice)))


@breaks("assert_tour_invariants", "a question has a correct choice", "question has 0 correct choices")
def _(kit):
    tour_call(kit, tour_response(asked(choices=choices(False, False, False))))


@breaks("assert_tour_invariants", "a question has only one correct choice", "question has 2 correct choices")
def _(kit):
    tour_call(kit, tour_response(asked(choices=choices(True, False, True))))


@breaks("assert_tour_invariants", "a question carries no thinking time", "thinking time is never part")
def _(kit):
    class TimedQuestion(TourQuestion):
        think_ms: int = 30_000

    timed = TimedQuestion(**{k: getattr(QUESTION, k) for k in ("prompt", "choices", "explanation")})
    tour_call(kit, tour_response(edit(NO_QUESTIONS, MID, question=timed)))


@passes("assert_tour_invariants", "a question leaves the tour's length alone")
def _(kit):
    # Six minutes exactly is the upper bound: a question on top of it still passes.
    scale = kit.TOUR_MAX_MS / sum(s.duration_ms for s in NO_QUESTIONS)
    steps = [s.model_copy(update={"duration_ms": int(s.duration_ms * scale)}) for s in asked()]
    tour_call(kit, tour_response(steps))


@passes("assert_tour_invariants", "a tour that shows no photo needs no photo_regions")
def _(kit):
    steps = [s.model_copy(update={"photo_id": None}) for s in PS_STEPS]
    tour_call(kit, tour_response(steps), photo_regions=None)


@breaks("assert_tour_invariants", "photo_regions names only photos the tour carries", "does not carry")
def _(kit):
    tour_call(kit, photo_regions={**PS_PHOTO_REGIONS, "ghost": (PS_UNLIT,)})


@breaks("assert_tour_invariants", "a photo illustrates real regions", "illustrates unknown regions")
def _(kit):
    pid = PS_SHOWING.photo_id
    tour_call(kit, photo_regions={**PS_PHOTO_REGIONS, pid: (*PS_PHOTO_REGIONS[pid], "no-such-part")})


@breaks("assert_tour_invariants", "every shown photo is declared", "has no entry in photo_regions")
def _(kit):
    declared = {k: v for k, v in PS_PHOTO_REGIONS.items() if k != PS_SHOWING.photo_id}
    tour_call(kit, photo_regions=declared)


@breaks("assert_tour_invariants", "a step lights something its photo shows", "lights none of")
def _(kit):
    tour_call(kit, photo_regions={**PS_PHOTO_REGIONS, PS_SHOWING.photo_id: (PS_UNLIT,)})


@breaks("assert_tour_invariants", "a whole-machine photo is not shown over lit parts", "whole-machine photo")
def _(kit):
    tour_call(kit, photo_regions={**PS_PHOTO_REGIONS, PS_SHOWING.photo_id: ()})


@passes("assert_tour_invariants", "a whole-machine photo on a step that lights nothing")
def _(kit):
    i = PS_STEPS.index(PS_SHOWING)
    steps = edit(PS_STEPS, i, region_ids=[])
    tour_call(kit, tour_response(steps), photo_regions={**PS_PHOTO_REGIONS, PS_SHOWING.photo_id: ()})


@breaks("assert_tour_invariants", "the tour module is pure", "must stay pure")
def _(kit):
    tour_call(kit, module=PS_IMPURE)


# --- assert_lab_invariants ------------------------------------------------------

_grade_cache: dict[tuple[str, str], Any] = {}


def GRADE(lab_id: str, scenario: Any) -> Any:
    """The app's real, pure grader, memoised: grading runs the engine, and the
    mutation test calls this several thousand times."""
    key = (lab_id, scenario.model_dump_json())
    if key not in _grade_cache:
        _grade_cache[key] = _th_labs.grade_scenario(lab_id, scenario)
    return _grade_cache[key]


def lab_call(kit, labs=LABS, *, grade=GRADE, refs=REFS, gaming=GAMING,
             explain_ids=EXPLAIN_IDS, registry=REGISTRY, module=_th_labs, **kw):
    kit.assert_lab_invariants(
        labs, grade, refs, explain_ids=explain_ids, registry=registry,
        parse_start=PARSE_START, gaming_attempts=gaming, module=module, **kw,
    )


L0 = LABS[0]


def relab(**update: Any) -> list[Any]:
    return edit(LABS, 0, **update)


def recrit(index: int = 0, **update: Any) -> list[Any]:
    return relab(criteria=edit(list(L0.criteria), index, **update))


def reobjective(**update: Any) -> list[Any]:
    return relab(objective=L0.objective.model_copy(update=update))


def regoal(**update: Any) -> list[Any]:
    return relab(goal=L0.goal.model_copy(update=update))


def role(lab_id: str, scenario: Any) -> str:
    if scenario is REFS[lab_id]:
        return "reference"
    if any(scenario is s for s in GAMING[lab_id].values()):
        return "gaming"
    return "start"


def doctored(which: str, **update: Any) -> Callable[[str, Any], Any]:
    """The real grader, with one field of one kind of result overwritten —
    for the rules about a result that contradicts itself."""
    def grade(lab_id: str, scenario: Any) -> Any:
        result = GRADE(lab_id, scenario)
        if lab_id == L0.id and role(lab_id, scenario) == which:
            return result.model_copy(update=update)
        return result
    return grade


@passes("assert_lab_invariants", "a real app's labs")
def _(kit):
    lab_call(kit)


@breaks("assert_lab_invariants", "there are labs", "no labs")
def _(kit):
    lab_call(kit, [], refs={}, gaming={})


@breaks("assert_lab_invariants", "gaming_attempts cannot be None", "gaming_attempts is required")
def _(kit):
    lab_call(kit, gaming=None)


@breaks("assert_lab_invariants", "lab ids are unique", "duplicate lab ids")
def _(kit):
    lab_call(kit, edit(LABS, 1, id=L0.id))


for _bad_id, _why in (
    ("PSU-Sweet-Spot", "upper case"), ("psu sweet spot", "a space"),
    ("psu_sweet_spot", "an underscore"), ("", "empty"),
):
    @breaks("assert_lab_invariants", f"lab ids are kebab-case ({_why})", "is not kebab-case")
    def _(kit, bad=_bad_id):
        lab_call(kit, relab(id=bad))


@breaks("assert_lab_invariants", "difficulty never falls through the list", "not in rising difficulty")
def _(kit):
    lab_call(kit, list(reversed(LABS)))


@breaks("assert_lab_invariants", "every lab has a reference solution", "every lab needs a reference solution: missing")
def _(kit):
    lab_call(kit, refs={k: v for k, v in REFS.items() if k != L0.id})


@breaks("assert_lab_invariants", "no reference solution is orphaned", r"missing \[\], extra \['ghost-lab'\]")
def _(kit):
    lab_call(kit, refs={**REFS, "ghost-lab": REFS[L0.id]})


@breaks("assert_lab_invariants", "gaming attempts are filed under real lab ids", "lab ids that do not exist")
def _(kit):
    lab_call(kit, gaming={**GAMING, "ghost-lab": GAMING[L0.id]})


@breaks("assert_lab_invariants", "a lab has a title", "empty title")
def _(kit):
    lab_call(kit, relab(title=" "))


@breaks("assert_lab_invariants", "a lab has criteria", "no criteria")
def _(kit):
    lab_call(kit, relab(criteria=[]))


@breaks("assert_lab_invariants", "criterion ids are unique", "duplicate criterion ids")
def _(kit):
    lab_call(kit, recrit(1, id=L0.criteria[0].id))


@breaks("assert_lab_invariants", "a lab has a delivered-work criterion", "an idle system would pass")
def _(kit):
    idle_ok = [c.model_copy(update={"guards_work": False}) for c in L0.criteria]
    lab_call(kit, relab(criteria=idle_ok))


@breaks("assert_lab_invariants", "a criterion cites a real Explain entry", "is not an Explain entry")
def _(kit):
    lab_call(kit, recrit(explain_id="no-such-explain"))


@breaks("assert_lab_invariants", "a criterion carries its equation", "no equation cited")
def _(kit):
    lab_call(kit, recrit(equation="  "))


@breaks("assert_lab_invariants", "a why is not empty", r"\.why: empty prose")
def _(kit):
    lab_call(kit, recrit(why=""))


@breaks("assert_lab_invariants", "a why is registered with L(...)", r"\.why: prose is not registered")
def _(kit):
    lab_call(kit, recrit(why="Because the wall meter says so."))


for _level in (1, 3, 5):
    @breaks("assert_lab_invariants", f"a why is authored at level {_level}", rf"\.why: no variant at level\(s\) \[{_level}\]")
    def _(kit, level=_level):
        text = L0.criteria[0].why
        thinner = {**REGISTRY, text: {k: v for k, v in REGISTRY[text].items() if k != level}}
        lab_call(kit, registry=thinner)


@breaks("assert_lab_invariants", "an objective cites a real Explain entry", "objective cites unknown explain id")
def _(kit):
    lab_call(kit, reobjective(explain_id="no-such-explain"))


@breaks("assert_lab_invariants", "an objective carries its equation", "objective cites no equation")
def _(kit):
    lab_call(kit, reobjective(equation=""))


@breaks("assert_lab_invariants", "par and worst differ", "objective par equals worst")
def _(kit):
    lab_call(kit, reobjective(worst=L0.objective.par))


@breaks("assert_lab_invariants", "par and worst sit on the right sides", "on the wrong sides")
def _(kit):
    flipped = "maximize" if L0.objective.direction == "minimize" else "minimize"
    lab_call(kit, reobjective(direction=flipped))


@breaks("assert_lab_invariants", "the goal statement is leveled", r"goal\.statement: prose is not registered")
def _(kit):
    lab_call(kit, regoal(statement="Make it efficient."))


@breaks("assert_lab_invariants", "the delivered-work prose is leveled", r"goal\.deliveredWork: prose is not registered")
def _(kit):
    lab_call(kit, regoal(delivered_work="Work is work."))


@breaks("assert_lab_invariants", "a goal lists its constraints", "no constraints listed")
def _(kit):
    lab_call(kit, regoal(constraints=[]))


@breaks("assert_lab_invariants", "every constraint is leveled", r"goal\.constraints\[0\]: prose is not registered")
def _(kit):
    lab_call(kit, regoal(constraints=["Do not trip.", *L0.goal.constraints[1:]]))


@breaks("assert_lab_invariants", "hints are progressive", "progressive hints need at least two")
def _(kit):
    lab_call(kit, relab(hints=L0.hints[:1]))


@breaks("assert_lab_invariants", "hints are not repeated", "duplicate hints")
def _(kit):
    lab_call(kit, relab(hints=[L0.hints[0], L0.hints[0], *L0.hints[2:]]))


@breaks("assert_lab_invariants", "every hint is leveled", r"hints\[1\]: prose is not registered")
def _(kit):
    lab_call(kit, relab(hints=[L0.hints[0], "Try harder.", *L0.hints[2:]]))


@breaks("assert_lab_invariants", "the reference solution passes", "reference solution fails")
def _(kit):
    lab_call(kit, refs={**REFS, L0.id: GAMING[L0.id]["zero load"]})


@breaks("assert_lab_invariants", "a passing reference scores at least the floor", "reference scored 69")
def _(kit):
    lab_call(kit, grade=doctored("reference", score=69))


@breaks("assert_lab_invariants", "a reference cannot score above 100", "reference scored 101")
def _(kit):
    lab_call(kit, grade=doctored("reference", score=101))


@breaks("assert_lab_invariants", "the result lines are the lab's criteria, in order", "result lines drifted")
def _(kit):
    lab_call(kit, relab(criteria=list(reversed(L0.criteria))))


@breaks("assert_lab_invariants", "the reference reaches par", "par is out of reach")
def _(kit):
    short = GRADE(L0.id, REFS[L0.id]).objective.model_copy(update={"fraction": 0.5})
    lab_call(kit, grade=doctored("reference", objective=short))


@breaks("assert_lab_invariants", "a lab with an objective reports one", "par is out of reach")
def _(kit):
    lab_call(kit, grade=doctored("reference", objective=None))


@breaks("assert_lab_invariants", "a lab has a start scenario", "no start scenario")
def _(kit):
    lab_call(kit, relab(start={}))


@breaks("assert_lab_invariants", "the start scenario does not already pass", "the start scenario already passes")
def _(kit):
    lab_call(kit, relab(start=REFS[L0.id].model_dump(by_alias=True, mode="json")))


@breaks("assert_lab_invariants", "a failing start scores below the floor", "naive run scored 70")
def _(kit):
    lab_call(kit, grade=doctored("start", score=70))


@breaks("assert_lab_invariants", "a score is never negative", "naive run scored -1")
def _(kit):
    lab_call(kit, grade=doctored("start", score=-1))


@breaks("assert_lab_invariants", "grading is deterministic", "grading is not deterministic")
def _(kit):
    calls = {"n": 0}

    def flaky(lab_id: str, scenario: Any) -> Any:
        result = GRADE(lab_id, scenario)
        if lab_id == L0.id and role(lab_id, scenario) == "reference":
            calls["n"] += 1
            return result.model_copy(update={"verdict": f"{result.verdict} (run {calls['n']})"})
        return result

    lab_call(kit, grade=flaky)


@breaks("assert_lab_invariants", "every lab has gaming attempts", "no zero-load gaming attempt")
def _(kit):
    lab_call(kit, gaming={k: v for k, v in GAMING.items() if k != L0.id})


@breaks("assert_lab_invariants", "one gaming attempt is zero load", "no zero-load gaming attempt")
def _(kit):
    loaded = {n: s for n, s in GAMING[L0.id].items() if "zero" not in n and "idle" not in n}
    assert loaded, "fixture: the lab has no gaming attempt other than zero load"
    lab_call(kit, gaming={**GAMING, L0.id: loaded})


for _name in ("zero load", "an idle box"):
    @passes("assert_lab_invariants", f"a gaming attempt named {_name!r} counts as zero load")
    def _(kit, name=_name):
        zero = GAMING[L0.id]["zero load"]
        lab_call(kit, gaming={**GAMING, L0.id: {name: zero}})


@breaks("assert_lab_invariants", "a gaming attempt must not pass", "gamed by 'run the answer'")
def _(kit):
    lab_call(kit, gaming={**GAMING, L0.id: {**GAMING[L0.id], "run the answer": REFS[L0.id]}})


@breaks("assert_lab_invariants", "a failed gaming attempt scores below the floor", "failed but scored 70")
def _(kit):
    lab_call(kit, grade=doctored("gaming", score=70))


@breaks("assert_lab_invariants", "the labs module is pure", "must stay pure")
def _(kit):
    lab_call(kit, module=PS_IMPURE)


@breaks("assert_lab_invariants", "gaming_attempts cannot be left out", "gaming_attempts")
def _(kit):
    try:
        kit.assert_lab_invariants(
            LABS, GRADE, REFS, explain_ids=EXPLAIN_IDS, registry=REGISTRY,
            parse_start=PARSE_START,
        )
    except TypeError as exc:   # a missing required argument
        raise AssertionError(str(exc)) from exc


# --- thermal-restriction matrices (twinkit.restrictions) -------------------------

from twinkit.restrictions import Cell as _Cell, EnvClass as _EnvClass, Matrix as _Matrix

#: A small matrix in the shape of a Dell table: two classes with different
#: altitude slopes, a processor judged by class, a card judged by temperature,
#: and nothing else.
RM = _Matrix(
    product="Toy server",
    source="Toy manual, Rev. A00",
    classes=(
        _EnvClass("A2", 10, 35, 900, 300, "Table 1"),
        _EnvClass("A3", 5, 40, 900, 175, "Table 2"),
    ),
    parts={"cpu": {"A2": _Cell("std", "", "Table 3"), "A3": _Cell("fan:HPR", "", "Table 3")}},
    ceilings={"card": _Cell("max:35", "", "Table 4")},
    fan_tiers=("STD", "HPR"),
)
RM_PRESETS = {"plain": ["cpu"], "with-card": ["cpu", "card"]}
RM_DERATE = [("A2", 900, 35.0), ("A2", 1500, 33.0), ("A3", 1500, 36.6)]


def rm_cell(cls_id: str, cell: Any) -> Any:
    return RM._replace(parts={"cpu": {**RM.parts["cpu"], cls_id: cell}})


@passes("assert_matrix_sourced", "a sourced matrix")
def _(kit):
    kit.assert_matrix_sourced(RM)


@breaks("assert_matrix_sourced", "the matrix names its document", "names no source document")
def _(kit):
    kit.assert_matrix_sourced(RM._replace(source=" "))


@breaks("assert_matrix_sourced", "the matrix declares classes", "declares no classes")
def _(kit):
    kit.assert_matrix_sourced(RM._replace(classes=(), parts={}))


@breaks("assert_matrix_sourced", "class ids are unique", "duplicate class ids")
def _(kit):
    kit.assert_matrix_sourced(RM._replace(classes=RM.classes + RM.classes[:1]))


@breaks("assert_matrix_sourced", "a class names its table", "class A3: no source table")
def _(kit):
    kit.assert_matrix_sourced(RM._replace(classes=(RM.classes[0], RM.classes[1]._replace(table=""))))


@breaks("assert_matrix_sourced", "a class carries its own slope", "class A3: no altitude slope")
def _(kit):
    kit.assert_matrix_sourced(
        RM._replace(classes=(RM.classes[0], RM.classes[1]._replace(derate_m_per_c=0)))
    )


@breaks("assert_matrix_sourced", "no cell outside the declared classes", "outside the declared classes")
def _(kit):
    kit.assert_matrix_sourced(rm_cell("A4", _Cell("std", "", "Table 3")))


@breaks("assert_matrix_sourced", "a cell carries a known verdict", "is not a verdict")
def _(kit):
    kit.assert_matrix_sourced(rm_cell("A3", _Cell("probably fine", "", "Table 3")))


@breaks("assert_matrix_sourced", "a cell names its table", "at A3: no source table")
def _(kit):
    kit.assert_matrix_sourced(rm_cell("A3", _Cell("fan:HPR", "", "")))


@breaks("assert_matrix_sourced", "a ceiling is a temperature", "is not a max:<°C> cell")
def _(kit):
    kit.assert_matrix_sourced(RM._replace(ceilings={"card": _Cell("std", "", "Table 4")}))


@breaks("assert_matrix_sourced", "a ceiling names its table", "ceiling of 'card': no source table")
def _(kit):
    kit.assert_matrix_sourced(RM._replace(ceilings={"card": _Cell("max:35", "", " ")}))


@passes("assert_presets_judged", "every preset is listed")
def _(kit):
    kit.assert_presets_judged(RM, RM_PRESETS)


@passes("assert_presets_judged", "an unlisted preset is allowed with a reason")
def _(kit):
    kit.assert_presets_judged(
        RM, {**RM_PRESETS, "new-card": ["cpu", "card-2"]},
        allow={"new-card": "on sale, no row in the manual yet"},
    )


@breaks("assert_presets_judged", "there are presets to judge", "no preset builds")
def _(kit):
    kit.assert_presets_judged(RM, {})


@breaks("assert_presets_judged", "a preset with an unlisted part", "part 'card-2' is not listed")
def _(kit):
    kit.assert_presets_judged(RM, {**RM_PRESETS, "new-card": ["cpu", "card-2"]})


@breaks("assert_presets_judged", "an allowance carries a reason", "allow-listed without a reason")
def _(kit):
    kit.assert_presets_judged(
        RM, {**RM_PRESETS, "new-card": ["cpu", "card-2"]}, allow={"new-card": " "},
    )


@breaks("assert_presets_judged", "an allowance the matrix now answers", "the matrix lists every part")
def _(kit):
    kit.assert_presets_judged(RM, RM_PRESETS, allow={"plain": "was missing once"})


@breaks("assert_presets_judged", "an allowance for no preset", "presets that do not exist")
def _(kit):
    kit.assert_presets_judged(RM, RM_PRESETS, allow={"gone": "removed last month"})


@passes("assert_derate", "pinned altitude figures, one above 900 m per class")
def _(kit):
    kit.assert_derate(RM, RM_DERATE)


@breaks("assert_derate", "there are cases", "no derate cases")
def _(kit):
    kit.assert_derate(RM, [])


@breaks("assert_derate", "a class slope that is not the pinned one", "derate: class A3 at 1500 m")
def _(kit):
    kit.assert_derate(RM, [("A2", 1500, 33.0), ("A3", 1500, 38.0)])


@breaks("assert_derate", "every class is pinned above its derate altitude", r"class\(es\) \['A3'\]")
def _(kit):
    kit.assert_derate(RM, [("A2", 1500, 33.0), ("A3", 900, 40.0)])


# --- assert_claims: the map's words against a toy engine --------------------------

#: Three regions in a row of air. ``a`` is upstream and coolest, ``c`` is
#: downstream, hottest, throttles first and is the one the fans follow.
CL_MAP = SimpleNamespace(
    id="toy",
    overview=(
        "Three seats share one airstream; the last seat is the hottest. "
        "Seat A is closest to its limit when the air is hottest."
    ),
    regions=[
        SimpleNamespace(id="a", label="Seat A", description="The first seat: coolest air, last to throttle."),
        SimpleNamespace(id="b", label="Seat B", description="The middle seat runs warmer than the first."),
        SimpleNamespace(id="c", label="Seat C", description="The last seat is the hottest, throttles first and sets the fans."),
    ],
)
CL_ABC = ("a", "b", "c")
CL_PRESETS = [
    SimpleNamespace(id=name, scenario=name, narration=["The last seat throttles first."], question="Which seat?")
    for name in ("steady", "crossed", "tied", "quiet", "all", "stray-fan", "cool-fan", "clockless")
]


def cl_simulate(scenario: str) -> Any:
    """A deterministic toy trace, eleven ticks. ``steady`` is the honest run;
    every other scenario bends one thing."""
    trace = []
    for t in range(11):
        temps = {"a": 30.0, "b": 40.0, "c": 50.0 + t}
        throttled = {r for r, at in (("c", 3), ("b", 5)) if t >= at}
        fan = "c"
        if scenario == "crossed" and t >= 6:
            temps["a"] = 45.0
        if scenario == "tied":
            throttled = {"b", "c"} if t >= 3 else set()
        if scenario == "quiet":
            throttled = set()
        if scenario == "all" and t >= 7:
            throttled = throttled | {"a"}
        if scenario == "stray-fan" and t >= 4:
            fan = "b"
        if scenario == "cool-fan":
            fan = "b"
        state = SimpleNamespace(region_temps=temps, throttled=throttled, fan=fan)
        if scenario != "clockless":
            state.t = t
        trace.append(state)
    # An engine answers with a bare trace or with (trace, log, summary).
    return trace if scenario == "steady" else (trace, [], None)


def claim(kit, kind: str, subject: str, among=CL_ABC, scenario="steady",
          window=(1, 10), text_ref=None, quote=None):
    words = {
        "a": "coolest air, last to throttle",
        "b": "runs warmer than the first",
        "c": "throttles first and sets the fans",
    }
    return kit.Claim(
        kind=kind, subject=subject, among=tuple(among), scenario=scenario, window=window,
        text_ref=subject if text_ref is None else text_ref,
        quote=words[subject] if quote is None else quote,
    )


def claims_call(kit, *claims, anatomy=CL_MAP, presets=CL_PRESETS, **kw):
    kw.setdefault("throttled", lambda state: state.throttled)
    kw.setdefault("fan_setter", lambda state: state.fan)
    kit.assert_claims(anatomy, presets, cl_simulate, claims=list(claims), **kw)


@passes("assert_claims", "one true claim of every kind")
def _(kit):
    claims_call(
        kit,
        claim(kit, "coolest", "a"),
        claim(kit, "hottest", "c"),
        claim(kit, "warmer_than", "b", among=("a",)),
        claim(kit, "first_to_throttle", "c"),
        claim(kit, "last_to_throttle", "a"),
        claim(kit, "sets_fans", "c"),
    )


@passes("assert_claims", "last to throttle when it does throttle, after everyone")
def _(kit):
    claims_call(kit, claim(kit, "last_to_throttle", "a", scenario="all"))


@passes("assert_claims", "maps as a dict, and a map-qualified text_ref")
def _(kit):
    claims_call(kit, claim(kit, "coolest", "a", text_ref="toy/a"), anatomy={"toy": CL_MAP})


@passes("assert_claims", "a claim on the overview and one on a scenario's narration")
def _(kit):
    claims_call(
        kit,
        claim(kit, "hottest", "c", text_ref="overview", quote="the last seat is the hottest"),
        claim(kit, "first_to_throttle", "c", text_ref="scenario/steady", quote="throttles first"),
        anatomy=[CL_MAP],
    )


@passes("assert_claims", "a quote from another reading level of the same text")
def _(kit):
    text = CL_MAP.regions[0].description
    claims_call(
        kit, claim(kit, "coolest", "a", quote="breathes the coldest air"),
        registry={text: {1: "The first seat breathes the coldest air of the three."}},
    )


@passes("assert_claims", "claims read off the regions when none are passed")
def _(kit):
    carrying = SimpleNamespace(
        id="toy", overview="", regions=[
            SimpleNamespace(id=r.id, label=r.label, description=r.description,
                            claims=[claim(kit, "coolest", "a")] if r.id == "a" else [])
            for r in CL_MAP.regions
        ],
    )
    kit.assert_claims(carrying, CL_PRESETS, cl_simulate)


@passes("assert_claims", "temperature claims need no throttle or fan reader")
def _(kit):
    kit.assert_claims(CL_MAP, CL_PRESETS, cl_simulate, claims=[claim(kit, "coolest", "a")])


@breaks("assert_claims", "there are claims", "no claims to check")
def _(kit):
    kit.assert_claims(CL_MAP, CL_PRESETS, cl_simulate)


@breaks("assert_claims", "a claim has a known kind", "'chilliest' is not a claim kind")
def _(kit):
    claims_call(kit, claim(kit, "chilliest", "a"))


@breaks("assert_claims", "text_ref names a text", "names no region, overview or scenario text")
def _(kit):
    claims_call(kit, claim(kit, "coolest", "a", text_ref="seat-z"))


@breaks("assert_claims", "a claim quotes its words", "quotes no words")
def _(kit):
    claims_call(kit, claim(kit, "coolest", "a", quote=" "))


@breaks("assert_claims", "the quoted words are still in the text", "are not in that text any more")
def _(kit):
    claims_call(kit, claim(kit, "coolest", "a", quote="coldest air of all"))


@breaks("assert_claims", "the scenario exists", "'monsoon' is not a guided scenario")
def _(kit):
    claims_call(kit, claim(kit, "coolest", "a", scenario="monsoon"))


@breaks("assert_claims", "there is something to compare with", "nothing to compare a with")
def _(kit):
    claims_call(kit, claim(kit, "coolest", "a", among=("a",)))


@breaks("assert_claims", "the window holds a tick", "holds no tick of 'steady'")
def _(kit):
    claims_call(kit, claim(kit, "coolest", "a", window=(50, 60)))


@breaks("assert_claims", "the state has a clock", "claims need a clock")
def _(kit):
    claims_call(kit, claim(kit, "coolest", "a", scenario="clockless"))


@breaks("assert_claims", "a throttle claim has a reader", "needs throttled=")
def _(kit):
    claims_call(kit, claim(kit, "first_to_throttle", "c"), throttled=None)


@breaks("assert_claims", "every compared region has a temperature", r"\['z'\] carry no temperature")
def _(kit):
    claims_call(kit, claim(kit, "coolest", "a", among=("a", "b", "z")))


@breaks("assert_claims", "a sets_fans claim has a reader", "needs fan_setter=")
def _(kit):
    claims_call(kit, claim(kit, "sets_fans", "c"), fan_setter=None)


@breaks("assert_claims", "a false coolest", r"claim fails: .*coolest.*at t=1 Seat B \(b\) 40\.0 °C against Seat A \(a\) 30\.0 °C")
def _(kit):
    claims_call(kit, claim(kit, "coolest", "b", quote="warmer than the first"))


@breaks("assert_claims", "coolest that stops holding inside the window", r"scenario 'crossed'.*at t=6 Seat A \(a\) 45\.0 °C against Seat B \(b\) 40\.0 °C")
def _(kit):
    claims_call(kit, claim(kit, "coolest", "a", scenario="crossed"))


@passes("assert_claims", "the window is what the claim is held to")
def _(kit):
    claims_call(kit, claim(kit, "coolest", "a", scenario="crossed", window=(0, 5)))


@breaks("assert_claims", "a false hottest", r"\(hottest\): at t=1 Seat B \(b\) 40\.0 °C against Seat C \(c\) 51\.0 °C")
def _(kit):
    claims_call(kit, claim(kit, "hottest", "b"))


@breaks("assert_claims", "a false warmer_than", r"\(warmer_than\): at t=1 Seat A \(a\) 30\.0 °C against Seat B \(b\) 40\.0 °C")
def _(kit):
    claims_call(kit, claim(kit, "warmer_than", "a", among=("b",)))


@breaks("assert_claims", "first to throttle, but it never does", r"Seat A \(a\) never throttles in the window")
def _(kit):
    claims_call(kit, claim(kit, "first_to_throttle", "a", quote="last to throttle"))


@breaks("assert_claims", "first to throttle, but another was earlier", r"Seat C \(c\) throttles at t=3, Seat B \(b\) at t=5: not first")
def _(kit):
    claims_call(kit, claim(kit, "first_to_throttle", "b"))


@breaks("assert_claims", "a tie is not first", r"Seat B \(b\) throttles at t=3, Seat C \(c\) at t=3: not first")
def _(kit):
    claims_call(kit, claim(kit, "first_to_throttle", "c", scenario="tied"))


@breaks("assert_claims", "last to throttle when nothing throttles", "nothing else throttles in the window")
def _(kit):
    claims_call(kit, claim(kit, "last_to_throttle", "a", scenario="quiet"))


@breaks("assert_claims", "last to throttle, but another came later", r"Seat B \(b\) throttles at t=5, Seat C \(c\) at t=3: not last")
def _(kit):
    claims_call(kit, claim(kit, "last_to_throttle", "c", among=("b", "c")))


@breaks("assert_claims", "last to throttle, but another never does", r"Seat B \(b\) throttles at t=5 and Seat A \(a\) never does: not last")
def _(kit):
    claims_call(kit, claim(kit, "last_to_throttle", "b"))


@breaks("assert_claims", "the fans follow another region", r"at t=4 the fan controller follows Seat B \(b\), not Seat C \(c\)")
def _(kit):
    claims_call(kit, claim(kit, "sets_fans", "c", scenario="stray-fan"))


@breaks("assert_claims", "the fans follow a region that is not the hottest", r"the fans follow Seat B \(b\) 40\.0 °C while Seat C \(c\) 51\.0 °C is hotter")
def _(kit):
    claims_call(kit, claim(kit, "sets_fans", "b", scenario="cool-fan"))


#: ``tightest_when_hottest``: the hottest of ``among`` is the weather, and
#: ``headroom`` says how far each seat is from its limit. In the toy, seat C's
#: temperature climbs one degree a tick, so the air is hottest at t=10; seat A's
#: headroom shrinks with it, seat B's grows.
def cl_headroom(state) -> dict[str, float]:
    c = state.region_temps["c"]
    return {"a": 100.0 - c, "b": c - 40.0}


def tight(kit, subject="a", among=("c",), **kw):
    kw.setdefault("text_ref", "overview")
    kw.setdefault("quote", "closest to its limit when the air is hottest")
    return claim(kit, "tightest_when_hottest", subject, among=among, **kw)


@passes("assert_claims", "closest to its limit when the air is hottest")
def _(kit):
    claims_call(kit, tight(kit), headroom=cl_headroom)


@passes("assert_claims", "tightest_when_hottest over a window from t=0, headroom for the subject alone")
def _(kit):
    claims_call(kit, tight(kit, window=(0, 10)), headroom=lambda s: {"a": 100.0 - s.region_temps["c"]})


@breaks("assert_claims", "a tightest_when_hottest claim has a reader", "needs headroom=")
def _(kit):
    claims_call(kit, tight(kit), headroom=None)


@breaks("assert_claims", "the subject carries a headroom", "a carries no headroom in the trace")
def _(kit):
    claims_call(kit, tight(kit), headroom=lambda s: {"b": 1.0})


@breaks("assert_claims", "the weather region carries a temperature", r"\['z'\] carry no temperature")
def _(kit):
    claims_call(kit, tight(kit, among=("z",)), headroom=cl_headroom)


@breaks("assert_claims", "tightest when it is coolest instead", r"\(tightest_when_hottest\): at t=1, with the weather at 51\.0 °C, Seat B \(b\) is 11\.0 K from its limit; at t=10, the hottest \(60\.0 °C\), it is 20\.0 K")
def _(kit):
    claims_call(kit, tight(kit, subject="b"), headroom=cl_headroom)


@breaks("assert_claims", "a tie with a cooler tick is not closest", r"at t=1, with the weather at 51\.0 °C, Seat A \(a\) is 5\.0 K from its limit; at t=10, the hottest \(60\.0 °C\), it is 5\.0 K")
def _(kit):
    claims_call(kit, tight(kit), headroom=lambda s: {"a": 5.0})


@breaks("assert_claims", "weather that never changes shows no order", "the weather is 30.0 °C on every tick of the window")
def _(kit):
    claims_call(kit, tight(kit, subject="b", among=("a",)), headroom=cl_headroom)


# --- the test -------------------------------------------------------------------

def test_case_ids_are_unique():
    ids = [case.id for case in CASES]
    assert len(ids) == len(set(ids))


def test_every_exported_assertion_has_a_passing_and_a_breaking_case():
    """A helper nobody breaks on purpose is a helper nobody has tested."""
    for name in real_kit.__all__:
        if not (name.startswith("assert_") or name == "TraceProfile"):
            continue
        kinds = {case.match is None for case in CASES if case.helper == name}
        assert kinds == {True, False}, f"{name}: needs both a passing and a breaking case"


@pytest.mark.parametrize("case", CASES, ids=[case.id for case in CASES])
def test_rule(case: Case):
    if case.match is None:
        case.run(real_kit)
    else:
        with pytest.raises(AssertionError, match=case.match):
            case.run(real_kit)
