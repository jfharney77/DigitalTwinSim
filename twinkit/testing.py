"""The trace invariants every component's ``test_engine.py`` restated.

Counted across the components before this module existed: the same six
assertions appeared 23, 23, 23, 23, 19 and 25 times respectively, each written
out locally with its own loop and its own message. They are the interesting
property a simulation trace has — it starts at zero and steps one at a time,
its phases never run backwards, its clock never runs backwards, it only ever
lights regions that exist on the map, and every step costs at least one cycle
— and the engine that produces it is pure.

A component's ``test_engine.py`` now spends four lines on all of that and
keeps its file for what is actually its own: the dual-node symmetry, the
heat balance, the atomic NVLink fuse, the air gap that stays shut.

    from twinkit.testing import TraceProfile, assert_trace_invariants

    PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

    def test_trace_invariants():
        assert_trace_invariants(simulate(), PROFILE)
"""

from __future__ import annotations

import ast
from dataclasses import dataclass, field
from typing import Any, Iterable, Sequence

__all__ = [
    "TraceProfile",
    "claim_backend",
    "activate_backend_for",
    "assert_trace_invariants",
    "assert_deterministic",
    "assert_engine_is_pure",
    "IMPURE_MODULES",
    "assert_tour_invariants",
    "TOUR_MIN_MS",
    "TOUR_MAX_MS",
    "assert_lab_invariants",
    "assert_matrix_sourced",
    "assert_presets_judged",
    "assert_derate",
    "Claim",
    "CLAIM_KINDS",
    "assert_claims",
]

#: Imports an engine must never carry. The engine is a pure function from a
#: scenario to a list of states; the clock lives in the frontend and the IO
#: lives in ``main.py``. ``random`` is on the list because a trace has to be
#: reproducible to be worth testing at all.
IMPURE_MODULES = frozenset(
    {"fastapi", "time", "asyncio", "threading", "os", "io", "random"}
)

#: The elapsed-clock field a state might carry. Components measure in seconds
#: (bring-up), hours (data lifecycles), days (fleet lifecycles) or months
#: (material lifecycles); the physics apps tick on ``t`` / ``t_h`` / ``t_d`` /
#: ``day``; and a few carry no clock at all.
_ELAPSED_FIELDS = (
    "elapsed_seconds",
    "elapsed_minutes",
    "elapsed_hours",
    "elapsed_days",
    "elapsed_months",
    "elapsed_ms",
    "t",
    "t_h",
    "t_d",
    "day",
)

#: The step-index field: ``step`` on the twins, ``cycle`` on the GPU and
#: Alienware traces. Physics traces carry a clock instead and skip the check.
_STEP_FIELDS = ("step", "cycle")


#: The state fields that list lit region ids on the narrative twins. A profile
#: adds its own with ``region_fields`` (ids that must exist) and ``painted``
#: (dicts that must colour exactly the map).
_REGION_FIELDS = ("active_regions", "active_blocks", "active_pillars")


def _reason(value: Any, name: str) -> bool:
    """Is ``value`` a written reason? ``None`` is "not given"; anything else
    must be a sentence, so that ``allow_bare=True`` cannot stand in for one."""
    if value is None:
        return False
    assert isinstance(value, str) and len(value.strip()) >= 12, (
        f"TraceProfile.{name} must be a written reason (a sentence saying why), "
        f"not {value!r}"
    )
    return True


@dataclass(frozen=True)
class TraceProfile:
    """What a trace should be true of.

    A profile has to take a position on two things, phases and regions, and a
    profile that takes none is refused at construction: with neither declared
    :func:`assert_trace_invariants` used to collapse silently to "the trace is
    not empty and the clock advances", which is how seventeen scenario apps
    ran two checks under a docstring that promised six.

    ``phases`` is the phase order in full — the invariant is both that the
    trace never runs backwards through it *and* that every declared phase
    actually appears, because a phase nobody reaches is a phase nobody tested.
    A per-tick physics trace has no narrative phases; say so with
    ``no_phases="<why>"``. That is checked too (no state may then carry a
    ``phase``), and it obliges the profile to name its ``clock``, because the
    clock is then the only ordering the trace has.

    ``anatomy`` is the component's map (anything with a ``.regions`` or
    ``.blocks`` or ``.pillars`` list of id-bearing items); pass it and every
    lit region id is checked to exist. ``region_ids`` is the same check given
    the ids directly. A trace that paints nothing says ``no_regions="<why>"``.

    ``painted`` names the state fields that colour the map — the physics
    apps' ``region_temps`` / ``region_load`` dicts. Each must be present on
    every state and its keys must be exactly the map's ids: an id the map
    does not draw is a typo, and a region the engine never paints is a grey
    box on the diagram. ``region_fields`` names further id-bearing fields
    (``limiting_regions``) whose entries must merely exist on the map.

    ``clock`` names the elapsed-time field. Given, it must be on every state;
    omitted, the first of the known clock fields the trace carries is used.
    ``strict_clock=False`` relaxes "strictly increasing" to "never runs
    backwards" for a trace that deliberately holds the clock still.

    ``allow_bare="<why>"`` is the opt-out: a profile that declares nothing
    and checks only that the trace is ordered. It needs a written reason.
    """

    phases: Sequence[str] | None = None
    anatomy: Any = None
    region_ids: Iterable[str] | None = None
    strict_clock: bool = True
    min_cycle_cost: int = 1
    extra: dict[str, Any] = field(default_factory=dict)
    no_phases: str | None = None
    no_regions: str | None = None
    painted: Sequence[str] = ()
    region_fields: Sequence[str] = ()
    clock: str | None = None
    allow_bare: str | None = None

    def __post_init__(self) -> None:
        for name in ("painted", "region_fields"):
            assert not isinstance(getattr(self, name), str), (
                f"TraceProfile.{name} takes a sequence of field names, not a bare string"
            )
        has_phases = self.phases is not None
        has_regions = self.anatomy is not None or self.region_ids is not None
        no_phases = _reason(self.no_phases, "no_phases")
        no_regions = _reason(self.no_regions, "no_regions")
        if _reason(self.allow_bare, "allow_bare"):
            assert not (has_phases or has_regions or no_phases or no_regions), (
                "TraceProfile: allow_bare is for a profile that declares nothing; "
                "this one declares phases or regions, so drop allow_bare"
            )
            return
        assert has_phases or has_regions or no_phases or no_regions, (
            "bare TraceProfile(): it declares no phases and no regions, which "
            "leaves assert_trace_invariants checking only that the trace is "
            "ordered. Declare phases= (or no_phases='<why>') and anatomy= (or "
            "no_regions='<why>'), or opt out with allow_bare='<why>'"
        )
        assert has_phases != no_phases, (
            "TraceProfile: declare phases= or no_phases='<why>' — exactly one. "
            "A profile silent about phases skips the phase checks without saying so"
        )
        assert has_regions != no_regions, (
            "TraceProfile: declare anatomy=/region_ids= or no_regions='<why>' — "
            "exactly one. A profile silent about regions skips the region check "
            "without saying so"
        )
        assert has_regions or not (self.painted or self.region_fields), (
            "TraceProfile: painted=/region_fields= need a map to check against; "
            "pass anatomy= or region_ids="
        )
        assert has_phases or self.clock is not None, (
            "TraceProfile: a trace with no phases is ordered only by its clock; "
            "name it with clock='<field>'"
        )

    def known_region_ids(self) -> set[str] | None:
        if self.region_ids is not None:
            return set(self.region_ids)
        if self.anatomy is None:
            return None
        for attr in ("regions", "blocks", "pillars", "areas"):
            items = getattr(self.anatomy, attr, None)
            if items:
                return {item.id for item in items}
        raise AssertionError(
            "TraceProfile.anatomy has no regions/blocks/pillars list to read "
            "ids from; pass region_ids= instead"
        )


def _state_phase(state: Any) -> str | None:
    return getattr(state, "phase", None)


def _where(state: Any) -> Any:
    for name in _STEP_FIELDS + _ELAPSED_FIELDS:
        if hasattr(state, name):
            return getattr(state, name)
    return "?"


def _ids_in(value: Any) -> list[str]:
    """Region ids carried by a state field: a dict's keys or a list's items."""
    if value is None:
        return []
    return list(value.keys()) if hasattr(value, "keys") else list(value)


def assert_trace_invariants(trace: Sequence[Any], profile: TraceProfile) -> None:
    """Assert the invariants every trace in this repo has.

    Six families, each run whenever the profile and the trace give it
    something to check, and none skipped silently: (1) step indices are
    sequential from zero; (2) phases never regress and every declared phase is
    reached — or, declared absent, are absent; (3) the clock advances; (4)
    every lit region exists on the map; (5) every ``painted`` field colours
    exactly the map; (6) every step costs at least one cycle. A trace must
    carry a step index or a clock, so "ordered" is never vacuous.

    Raises ``AssertionError`` with the offending step named, in the house
    style — the message should tell you which step broke, not merely that one
    did.
    """
    assert trace, "empty trace"

    # 1. Steps are sequential from zero.
    has_steps = False
    for name in _STEP_FIELDS:
        if hasattr(trace[0], name):
            has_steps = True
            steps = [getattr(s, name) for s in trace]
            assert steps == list(range(len(trace))), (
                f"{name}s are not sequential from zero: {steps[:12]}..."
            )
            break

    # 2. The phase order never regresses, and every declared phase appears.
    if profile.phases is not None:
        order = list(profile.phases)
        seen = [_state_phase(s) for s in trace]
        unknown = {p for p in seen if p not in order}
        assert not unknown, f"trace has phases not in the declared order: {unknown}"
        indices = [order.index(p) for p in seen]
        for i, (a, b) in enumerate(zip(indices, indices[1:]), start=1):
            assert a <= b, (
                f"step {i}: phase regressed from {seen[i - 1]!r} to {seen[i]!r}"
            )
        missing = set(order) - set(seen)
        assert not missing, f"declared phases never reached: {sorted(missing)}"
    elif profile.no_phases is not None:
        for state in trace:
            assert _state_phase(state) is None, (
                f"step {_where(state)}: the profile declares no phases, but the "
                f"state carries phase {_state_phase(state)!r} — declare phases="
            )

    # 3. The clock never runs backwards.
    clock = profile.clock
    if clock is None:
        clock = next((n for n in _ELAPSED_FIELDS if hasattr(trace[0], n)), None)
    assert has_steps or clock is not None, (
        "trace carries neither a step index nor a clock field — nothing orders it"
    )
    if clock is not None:
        for state in trace:
            assert hasattr(state, clock), (
                f"step {_where(state)}: no clock field {clock!r} on the state"
            )
        elapsed = [getattr(s, clock) for s in trace]
        for i, (a, b) in enumerate(zip(elapsed, elapsed[1:]), start=1):
            if profile.strict_clock:
                assert a < b, f"step {i}: {clock} did not advance ({a} -> {b})"
            else:
                assert a <= b, f"step {i}: {clock} ran backwards ({a} -> {b})"

    # 4. Every lit region exists on the map.
    known = profile.known_region_ids()
    if known is not None:
        painted = tuple(profile.painted)
        fields = _REGION_FIELDS + tuple(profile.region_fields) + painted
        assert any(hasattr(s, f) for s in trace for f in fields), (
            f"the profile declares a map but no state carries a region field "
            f"(looked for {list(fields)}) — the region check would be vacuous"
        )
        for state in trace:
            for attr in tuple(profile.region_fields) + painted:
                assert hasattr(state, attr), (
                    f"step {_where(state)}: no region field {attr!r} on the state"
                )
            for attr in fields:
                for rid in _ids_in(getattr(state, attr, None)):
                    assert rid in known, (
                        f"step {_where(state)}: unknown region {rid!r} in {attr}"
                    )
            # 5. Every painted field colours the whole map.
            for attr in painted:
                unpainted = known - set(_ids_in(getattr(state, attr)))
                assert not unpainted, (
                    f"step {_where(state)}: {attr} leaves map regions unpainted: "
                    f"{sorted(unpainted)}"
                )

    # 6. Every step costs at least one cycle.
    if hasattr(trace[0], "cycle_cost"):
        for state in trace:
            assert state.cycle_cost >= profile.min_cycle_cost, (
                f"step {_where(state)}: cycle_cost {state.cycle_cost} below "
                f"{profile.min_cycle_cost}"
            )


def assert_deterministic(produce: Any) -> None:
    """Run a simulation twice and require byte-identical output.

    ``produce`` is a zero-argument callable — ``simulate`` itself for the
    twins, ``lambda: simulate(SCENARIO)`` for the scenario-driven apps. Traces
    are compared through ``model_dump`` where the states are pydantic models,
    so a float that differs in the last bit fails. A run that produces nothing
    fails too: ``None == None`` is not determinism.
    """

    def dump(value: Any) -> Any:
        if hasattr(value, "model_dump"):
            return value.model_dump()
        if isinstance(value, (list, tuple)):
            return [dump(v) for v in value]
        return value

    first, second = dump(produce()), dump(produce())
    assert first is not None and first != [], (  # dump() turns tuples into lists
        "the simulation produced nothing — two empty results are equal, "
        "and prove nothing"
    )
    assert first == second, "the same input produced two different traces"


def assert_engine_is_pure(module: Any, also_ban: Iterable[str] = ()) -> None:
    """AST-check that an engine module imports nothing impure.

    Reading the source rather than the imported module is deliberate: an
    engine that imports ``time`` only inside a function would still pass a
    ``sys.modules`` check, and would still be able to put a clock in the
    trace.
    """
    banned = IMPURE_MODULES | set(also_ban)
    source = open(module.__file__, encoding="utf-8").read()
    tree = ast.parse(source)
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            imported.add(node.module.split(".")[0])
    offending = sorted(imported & banned)
    assert not offending, (
        f"{module.__name__} imports {offending} — the engine must stay pure "
        "(the clock lives in the frontend, the IO lives in main.py)"
    )


#: Top-level package names a component backend owns. Every component has an
#: ``app`` package and a ``tests`` package; running them all in one interpreter
#: means taking turns. (Leaving ``tests`` out is silent and wrong: pytest's
#: importlib mode reuses a cached ``tests.test_engine`` and collects the first
#: component's tests again under every later component's path.)
OWNED_PACKAGES = ("app", "tests")


#: backend dir -> the ``app.*``/``tests.*`` modules it imported, while another backend
#: holds the name.
_STASH: dict[str, dict[str, Any]] = {}
_OWNER: list[str | None] = [None]


def _owned(modules: dict[str, Any]) -> list[str]:
    prefixes = tuple(f"{name}." for name in OWNED_PACKAGES)
    return [
        name
        for name in modules
        if name in OWNED_PACKAGES or name.startswith(prefixes)
    ]


def _activate(backend: str) -> None:
    import sys as _sys

    if _OWNER[0] != backend:
        if _OWNER[0] is not None:
            _STASH[_OWNER[0]] = {name: _sys.modules[name] for name in _owned(_sys.modules)}
        for name in _owned(_sys.modules):
            del _sys.modules[name]
        _sys.modules.update(_STASH.get(backend, {}))
        _OWNER[0] = backend
    while backend in _sys.path:
        _sys.path.remove(backend)
    _sys.path.insert(0, backend)


def claim_backend(conftest_file: str) -> None:
    """Make this backend the one whose ``app`` package is importable.

    Called from each ``<component>/backend/conftest.py``, which pytest imports
    before it imports anything under that directory. The previous owner's
    ``app.*`` modules are stashed rather than dropped, so that
    :func:`activate_backend_for` can put them back before that backend's tests
    run — a test that does ``from app.models import X`` inside its body must
    get the same class its module imported at collection, not a fresh copy
    (or, worse, a different component's). This is the only way a root
    ``pytest`` can run 42 components that all spell their package ``app``.

    Running one component from inside its own directory is unaffected: there
    is no previous owner and nothing to stash.
    """
    import pathlib as _pathlib

    _activate(str(_pathlib.Path(conftest_file).resolve().parent))


def activate_backend_for(path: Any) -> None:
    """Before a test runs, give ``app`` back to the backend that owns it.

    Called from the root ``conftest.py``'s ``pytest_runtest_setup``. Paths
    outside every claimed backend (twinkit's own tests) leave things alone.
    """
    import pathlib as _pathlib

    target = str(_pathlib.Path(path).resolve())
    candidates = [
        backend
        for backend in list(_STASH) + ([_OWNER[0]] if _OWNER[0] else [])
        if target == backend or target.startswith(backend + "/")
    ]
    if candidates:
        _activate(max(candidates, key=len))


# --- tour mode ---------------------------------------------------------------

#: A tour lands between two and six minutes (ACTIVE_TWIN_SPEC.md section 6):
#: shorter is a slideshow, longer is a lecture nobody finishes.
TOUR_MIN_MS = 2 * 60 * 1000
TOUR_MAX_MS = 6 * 60 * 1000


def assert_tour_invariants(
    tour: Any,
    anatomy: Any,
    trace: Sequence[Any],
    signature_step_id: str,
    *,
    module: Any = None,
    layers: dict[str, int] | None = None,
    public_dir: Any = None,
    max_travel: float | None = None,
    photo_regions: dict[str, Iterable[str]] | None = None,
) -> None:
    """Assert the tour-mode invariants of ACTIVE_TWIN_SPEC.md section 6.

    ``tour`` is a :class:`twinkit.tour.Tour` or a
    :class:`twinkit.tour.TourResponse` (whose ``layers`` are then checked to
    cover the map). ``anatomy`` is the component's map, ``trace`` the engine's
    full trace, and ``signature_step_id`` the step the product's one idea lives
    in — a tour without it fails.

    Optional: ``module`` — the component's ``app.tour`` module, AST-checked for
    purity exactly like an engine; ``layers`` — the region-to-layer mapping when
    ``tour`` is a bare ``Tour``; ``public_dir`` — the frontend's ``public/``
    directory, so every photo URL must name a file that actually ships;
    ``max_travel`` — the camera-travel bound between steps whose boxes do not
    overlap (default ``(W + H) / 2``, in map units).

    ``photo_regions`` — what each photo shows, as region ids (the component's
    ``app.tour.PHOTO_REGIONS``). It is required as soon as any step shows a
    photo: a step may show a photo only while it lights at least one of the
    regions that photo illustrates. An empty tuple declares a picture of the
    machine as a whole, which may appear only on a step that lights nothing.
    """
    import pathlib as _pathlib

    from .tour import boxes_overlap, camera_travel, region_boxes

    if hasattr(tour, "tour") and hasattr(tour, "layers"):
        layers = tour.layers if layers is None else layers
        tour = tour.tour
    steps = list(tour.steps)
    assert steps, "tour has no steps"

    known = set(region_boxes(anatomy))
    W, H = float(anatomy.width), float(anatomy.height)
    bound = max_travel if max_travel is not None else (W + H) / 2

    # Ids are unique and kebab-case — they key deep links and audio files.
    ids = [s.id for s in steps]
    assert len(ids) == len(set(ids)), f"duplicate step ids: {ids}"
    for sid in ids:
        assert sid and sid == sid.lower() and " " not in sid and "_" not in sid, (
            f"step id {sid!r} is not kebab-case"
        )
    assert signature_step_id in ids, (
        f"signature step {signature_step_id!r} missing — the tour cannot ship "
        "without the product's one idea"
    )

    # Scripts and titles are non-empty; the script *is* the content.
    for s in steps:
        assert s.title.strip(), f"step {s.id}: empty title"
        assert s.script.strip(), f"step {s.id}: empty script"

    # Every lit region resolves.
    for s in steps:
        for rid in s.region_ids:
            assert rid in known, f"step {s.id}: unknown region {rid!r}"

    # Camera boxes: positive area, inside the map.
    eps = 1e-6
    for s in steps:
        c = s.camera
        assert c.w > 0 and c.h > 0, f"step {s.id}: camera has no area"
        assert c.x >= -eps and c.y >= -eps, f"step {s.id}: camera starts off the map"
        assert c.x + c.w <= W + eps and c.y + c.h <= H + eps, (
            f"step {s.id}: camera {c} runs past the map ({W} x {H})"
        )

    # No teleporting: consecutive boxes overlap, or the move is bounded.
    for a, b in zip(steps, steps[1:]):
        if not boxes_overlap(a.camera, b.camera):
            travel = camera_travel(a.camera, b.camera)
            assert travel <= bound, (
                f"camera jumps {travel:.1f} units from {a.id} to {b.id} "
                f"(bound {bound:.1f}) with no overlap"
            )

    # Layers peel inward; at most one decrease, and only into the final step.
    reveals = [s.layer_reveal for s in steps]
    for i, (a, b) in enumerate(zip(reveals, reveals[1:]), start=1):
        if b < a:
            assert i == len(steps) - 1, (
                f"layer_reveal falls at {steps[i].id} ({a} -> {b}); only the "
                "final reassemble step may close the product back up"
            )
    assert all(r >= 0 for r in reveals), "negative layer_reveal"

    # Layer map covers the whole map and nothing else.
    if layers is not None:
        assert set(layers) == known, (
            f"layers do not match the map: missing {sorted(known - set(layers))}, "
            f"extra {sorted(set(layers) - known)}"
        )
        deepest = max(layers.values())
        assert max(reveals) <= deepest, (
            f"a step reveals layer {max(reveals)} but the deepest layer is {deepest}"
        )

    # Trace cursor: valid, and the tour never runs the simulation backwards.
    cursors = [s.trace_cursor for s in steps if s.trace_cursor is not None]
    for s in steps:
        if s.trace_cursor is not None:
            assert 0 <= s.trace_cursor < len(trace), (
                f"step {s.id}: trace_cursor {s.trace_cursor} outside 0..{len(trace) - 1}"
            )
    for a, b in zip(cursors, cursors[1:]):
        assert a <= b, f"trace_cursor runs backwards ({a} -> {b})"

    # Duration: every step positive, the whole tour 2-6 minutes. The total is
    # narration time only: a question adds nothing to it (checked below).
    for s in steps:
        assert s.duration_ms > 0, f"step {s.id}: non-positive duration"
    total = sum(s.duration_ms for s in steps)
    assert TOUR_MIN_MS <= total <= TOUR_MAX_MS, (
        f"tour runs {total / 1000:.0f} s; it must land in 120-360 s"
    )

    # Questions (spec 29): two to four distinct choices, exactly one correct,
    # never on the last step, and no time of their own.
    assert getattr(steps[-1], "question", None) is None, (
        f"step {steps[-1].id}: the last step carries a question, and no step "
        "follows to answer it"
    )
    for s in steps:
        q = getattr(s, "question", None)
        if q is None:
            continue
        assert q.prompt.strip(), f"step {s.id}: question has an empty prompt"
        assert q.explanation.strip(), f"step {s.id}: question has an empty explanation"
        count = len(q.choices)
        assert 2 <= count <= 4, (
            f"step {s.id}: question has {count} choices; it needs two to four"
        )
        for c in q.choices:
            assert c.text.strip(), f"step {s.id}: question has an empty choice"
        texts = [c.text.strip() for c in q.choices]
        assert len(set(texts)) == count, f"step {s.id}: question repeats a choice"
        right = sum(1 for c in q.choices if c.correct)
        assert right == 1, (
            f"step {s.id}: question has {right} correct choices; exactly one is correct"
        )
        extra = sorted(set(vars(q)) - {"prompt", "choices", "explanation"})
        assert not extra, (
            f"step {s.id}: question carries {extra}; a question is a prompt, "
            "choices and an explanation, and thinking time is never part of a "
            "tour's duration"
        )

    # Photos resolve, are local, and are credited.
    photos = {p.id: p for p in getattr(tour, "photos", [])}
    for p in photos.values():
        assert p.credit.strip(), f"photo {p.id}: missing credit"
        assert p.url.startswith("/") and "//" not in p.url, (
            f"photo {p.id}: {p.url!r} is not a local file — no hotlinking"
        )
        if public_dir is not None:
            path = _pathlib.Path(public_dir) / p.url.lstrip("/")
            assert path.is_file(), f"photo {p.id}: {path} does not exist"
    for s in steps:
        if s.photo_id is not None:
            assert s.photo_id in photos, f"step {s.id}: unknown photo {s.photo_id!r}"

    # A step shows a photo only of something it lights.
    shown = [s for s in steps if s.photo_id is not None]
    if shown:
        assert photo_regions is not None, (
            "the tour shows photos; pass photo_regions (app.tour.PHOTO_REGIONS) "
            "so each can be checked against the regions its step lights"
        )
    if photo_regions is not None:
        declared = {pid: tuple(ids) for pid, ids in photo_regions.items()}
        for pid, ids in declared.items():
            assert pid in photos, f"photo_regions names {pid!r}, which the tour does not carry"
            stray = set(ids) - known
            assert not stray, f"photo {pid}: illustrates unknown regions {sorted(stray)}"
        for s in shown:
            assert s.photo_id in declared, (
                f"step {s.id}: photo {s.photo_id!r} has no entry in photo_regions"
            )
            ids = declared[s.photo_id]
            if ids:
                assert set(ids) & set(s.region_ids), (
                    f"step {s.id} shows photo {s.photo_id!r} but lights none of {list(ids)}"
                )
            else:
                assert not s.region_ids, (
                    f"step {s.id} shows whole-machine photo {s.photo_id!r} "
                    f"while lighting {list(s.region_ids)}"
                )

    if module is not None:
        assert_engine_is_pure(module)


# --- graded labs ---------------------------------------------------------------

#: The reading levels a lab's prose must be authored at (3 is the standard text).
LAB_AUTHORED_LEVELS = (1, 3, 5)


def assert_lab_invariants(
    labs: Sequence[Any],
    grade: Any,
    reference_solutions: dict[str, Any],
    *,
    explain_ids: Iterable[str],
    registry: dict[str, dict[int, str]],
    parse_start: Any,
    gaming_attempts: dict[str, dict[str, Any]],
    module: Any = None,
) -> None:
    """Assert the graded-lab invariants of ``docs/LAB_PATTERN.md``.

    ``labs`` is the app's ``list[twinkit.labs.Lab]``; ``grade`` is its pure
    ``grade_scenario(lab_id, scenario) -> LabResult``; ``reference_solutions``
    maps every lab id to a scenario that passes it. ``explain_ids`` are the ids
    the app's Explain entries carry; ``registry`` is the app's leveling
    registry (``app.leveling.registry()``); ``parse_start`` turns a lab's
    ``start`` JSON back into the app's Scenario (usually
    ``Scenario.model_validate``). ``gaming_attempts`` — per lab, named
    scenarios that must NOT pass; it is required, and every lab needs one
    whose name says ``zero`` or ``idle``, because the anti-gaming block used
    to vanish when the argument was left out. Optional: ``module`` — the app's ``labs`` module, AST-checked for purity like an
    engine.

    What it pins:

    * ids unique and kebab-case; difficulty never falls through the list;
    * every lab has a delivered-work criterion (``guards_work``) — a lab a
      powered-down or idle system could pass is not a lab;
    * every criterion and objective cites a real Explain entry and carries the
      equation it tests;
    * the reference solution passes and the lab's own ``start`` scenario — the
      naive default — fails; the score agrees with ``passed`` either way;
    * grading is deterministic (two calls, identical dumps) and pure;
    * hints exist, and hints, goal prose and every ``why`` are authored at
      levels 1, 3 and 5;
    * every named gaming attempt fails.
    """
    from .labs import PASS_FLOOR

    labs = list(labs)
    assert labs, "no labs"
    assert gaming_attempts is not None, (
        "gaming_attempts is required — without it nothing checks that an idle "
        "or tripped system cannot pass a lab"
    )
    known_explains = set(explain_ids)

    ids = [lab.id for lab in labs]
    assert len(ids) == len(set(ids)), f"duplicate lab ids: {ids}"
    for lid in ids:
        assert lid and lid == lid.lower() and " " not in lid and "_" not in lid, (
            f"lab id {lid!r} is not kebab-case"
        )
    difficulties = [lab.difficulty for lab in labs]
    assert difficulties == sorted(difficulties), (
        f"labs are not in rising difficulty: {difficulties}"
    )
    assert set(reference_solutions) == set(ids), (
        "every lab needs a reference solution: "
        f"missing {sorted(set(ids) - set(reference_solutions))}, "
        f"extra {sorted(set(reference_solutions) - set(ids))}"
    )
    assert set(gaming_attempts) <= set(ids), (
        "gaming attempts are filed under lab ids that do not exist: "
        f"{sorted(set(gaming_attempts) - set(ids))}"
    )

    def _levelled(text: str, where: str) -> None:
        assert text.strip(), f"{where}: empty prose"
        variants = registry.get(text)
        assert variants is not None, f"{where}: prose is not registered with L(...)"
        missing = [lv for lv in LAB_AUTHORED_LEVELS if lv not in variants]
        assert not missing, f"{where}: no variant at level(s) {missing}"

    for lab in labs:
        where = f"lab {lab.id}"
        assert lab.title.strip(), f"{where}: empty title"

        # Criteria: unique ids, a work floor, and a citation on every line.
        cids = [c.id for c in lab.criteria]
        assert cids, f"{where}: no criteria"
        assert len(cids) == len(set(cids)), f"{where}: duplicate criterion ids"
        assert any(c.guards_work for c in lab.criteria), (
            f"{where}: no delivered-work criterion — an idle system would pass"
        )
        for c in lab.criteria:
            assert c.explain_id in known_explains, (
                f"{where}/{c.id}: explain id {c.explain_id!r} is not an Explain entry"
            )
            assert c.equation.strip(), f"{where}/{c.id}: no equation cited"
            _levelled(c.why, f"{where}/{c.id}.why")
        if lab.objective is not None:
            o = lab.objective
            assert o.explain_id in known_explains, (
                f"{where}: objective cites unknown explain id {o.explain_id!r}"
            )
            assert o.equation.strip(), f"{where}: objective cites no equation"
            assert o.par != o.worst, f"{where}: objective par equals worst"
            assert (o.par < o.worst) == (o.direction == "minimize"), (
                f"{where}: objective par/worst are on the wrong sides for {o.direction}"
            )

        # Prose at levels 1/3/5.
        _levelled(lab.goal.statement, f"{where}.goal.statement")
        _levelled(lab.goal.delivered_work, f"{where}.goal.deliveredWork")
        assert lab.goal.constraints, f"{where}: no constraints listed"
        for i, text in enumerate(lab.goal.constraints):
            _levelled(text, f"{where}.goal.constraints[{i}]")
        assert len(lab.hints) >= 2, f"{where}: progressive hints need at least two"
        assert len(set(lab.hints)) == len(lab.hints), f"{where}: duplicate hints"
        for i, text in enumerate(lab.hints):
            _levelled(text, f"{where}.hints[{i}]")

        # The reference passes; the score says so.
        ref = grade(lab.id, reference_solutions[lab.id])
        assert ref.passed, (
            f"{where}: reference solution fails — "
            f"{[c.id for c in ref.criteria if not c.passed]}"
        )
        assert PASS_FLOOR <= ref.score <= 100, f"{where}: reference scored {ref.score}"
        assert [c.id for c in ref.criteria] == cids, f"{where}: result lines drifted"
        if lab.objective is not None:
            assert ref.objective is not None and ref.objective.fraction >= 0.9, (
                f"{where}: the reference earns only "
                f"{ref.objective.fraction if ref.objective else 0:.2f} of the "
                "objective — par is out of reach"
            )

        # The naive default — the scenario the lab page opens with — fails.
        assert lab.start, f"{where}: no start scenario"
        naive = grade(lab.id, parse_start(lab.start))
        assert not naive.passed, f"{where}: the start scenario already passes"
        assert 0 <= naive.score < PASS_FLOOR, f"{where}: naive run scored {naive.score}"

        # Deterministic: the same scenario earns the same result, byte for byte.
        again = grade(lab.id, reference_solutions[lab.id])
        assert again.model_dump() == ref.model_dump(), f"{where}: grading is not deterministic"

        # The cheap ways out are closed.
        attempts = gaming_attempts.get(lab.id, {})
        assert any("zero" in name or "idle" in name for name in attempts), (
            f"{where}: no zero-load gaming attempt is tested"
        )
        for name, scenario in attempts.items():
            result = grade(lab.id, scenario)
            assert not result.passed, f"{where}: gamed by {name!r} (score {result.score})"
            assert result.score < PASS_FLOOR, (
                f"{where}: gaming attempt {name!r} failed but scored {result.score}"
            )

    if module is not None:
        assert_engine_is_pure(module)


# --- thermal-restriction matrices ----------------------------------------------

#: How far a pinned derate figure may sit from the computed one, in °C. The
#: pins are written to one decimal place.
DERATE_TOLERANCE_C = 0.05


def assert_matrix_sourced(matrix: Any) -> None:
    """Assert that a ``twinkit.restrictions.Matrix`` is a transcription with a
    source on every line.

    * the matrix names its document, and declares its classes once each;
    * every class names its table and carries an altitude slope of its own;
    * every cell sits under a declared class, carries a verdict the shared
      functions understand, and names its table;
    * every ceiling is a ``max:<°C>`` cell and names its table.
    """
    from .restrictions import cell_max_c, is_verdict

    assert matrix.source.strip(), f"{matrix.product}: the matrix names no source document"
    ids = [cls.id for cls in matrix.classes]
    assert ids, f"{matrix.product}: the matrix declares no classes"
    assert len(ids) == len(set(ids)), f"{matrix.product}: duplicate class ids: {ids}"
    for cls in matrix.classes:
        assert cls.table.strip(), f"class {cls.id}: no source table"
        assert cls.derate_m_per_c > 0, f"class {cls.id}: no altitude slope"
    for part, row in matrix.parts.items():
        for cls_id, cell in row.items():
            assert cls_id in ids, (
                f"part {part!r}: cell under {cls_id!r}, outside the declared classes {ids}"
            )
            assert is_verdict(cell.verdict), (
                f"part {part!r} at {cls_id}: {cell.verdict!r} is not a verdict"
            )
            assert cell.table.strip(), f"part {part!r} at {cls_id}: no source table"
    for part, cell in matrix.ceilings.items():
        assert cell_max_c(cell.verdict) is not None, (
            f"ceiling of {part!r}: {cell.verdict!r} is not a max:<°C> cell"
        )
        assert cell.table.strip(), f"ceiling of {part!r}: no source table"


def assert_presets_judged(
    matrix: Any,
    presets: dict[str, Iterable[str]],
    allow: dict[str, str] | None = None,
) -> None:
    """Assert that the matrix has an answer for every preset build.

    ``presets`` maps a preset's name to its part ids. A build with a part the
    matrix does not list fails, unless ``allow`` names the preset with a
    reason. An allow-list entry that the matrix now answers, or that names no
    preset, fails too, so the list cannot go stale.
    """
    from .restrictions import NOT_LISTED, build_ceiling

    allow = dict(allow or {})
    assert presets, "no preset builds to judge"
    unknown = sorted(set(allow) - set(presets))
    assert not unknown, f"the allow-list names presets that do not exist: {unknown}"
    for name, parts in presets.items():
        answer = build_ceiling(matrix, list(parts))
        if name in allow:
            assert allow[name].strip(), f"preset {name!r}: allow-listed without a reason"
            assert answer.verdict == NOT_LISTED, (
                f"preset {name!r}: allow-listed, but the matrix lists every part"
            )
        else:
            assert answer.verdict != NOT_LISTED, (
                f"preset {name!r}: part {answer.part!r} is not listed in the matrix"
            )


def assert_derate(matrix: Any, cases: Iterable[tuple[str, float, float]]) -> None:
    """Assert pinned altitude figures: ``(class id, altitude in m, expected
    maximum in °C)``. Every declared class needs a case above its derate
    altitude, because that is the only kind that reads the class's slope."""
    from .restrictions import class_max_c

    cases = list(cases)
    assert cases, "no derate cases"
    by_id = {cls.id: cls for cls in matrix.classes}
    for cls_id, altitude_m, expected_c in cases:
        got = class_max_c(by_id[cls_id], altitude_m)
        assert abs(got - expected_c) <= DERATE_TOLERANCE_C, (
            f"derate: class {cls_id} at {altitude_m} m is {got:.2f} °C, pinned {expected_c}"
        )
    unpinned = sorted(
        cls.id for cls in matrix.classes
        if not any(c == cls.id and alt > cls.derate_above_m for c, alt, _ in cases)
    )
    assert not unpinned, f"no derate case above the derate altitude for class(es) {unpinned}"


# --- claims: the map's words, checked on the trace -----------------------------

#: What a sentence on the map may assert about a run. ``coolest`` and
#: ``hottest`` are strict: the subject is alone at that end on every tick of
#: the window. ``warmer_than`` is the same comparison against named regions
#: instead of a whole set. ``first_to_throttle`` is strict as well (a tie is
#: not "first"); ``last_to_throttle`` holds when something else throttles and
#: nothing throttles after the subject, which includes the subject never
#: throttling. ``sets_fans`` holds when the fan controller follows the subject
#: on every tick and no region of the set is hotter than it.
#: ``tightest_when_hottest`` compares one region with itself across time: the
#: subject is closer to its limit (smaller ``headroom``) on the ticks where the
#: hottest of ``among`` (the weather, the inlet) is at its peak than on every
#: other tick of the window. A tie is not "closest", and a window whose
#: weather never changes shows no order at all.
CLAIM_KINDS = (
    "coolest",
    "hottest",
    "first_to_throttle",
    "last_to_throttle",
    "sets_fans",
    "warmer_than",
    "tightest_when_hottest",
)

_THROTTLE_KINDS = frozenset({"first_to_throttle", "last_to_throttle"})


@dataclass(frozen=True)
class Claim:
    """One sentence's claim about a run, written beside the sentence.

    ``text_ref`` names the text the claim backs: a region id (``gpu-4``), a
    map-qualified one (``xe7745/gpu-4``), ``overview`` or ``<map>/overview``,
    or ``scenario/<id>`` for a guided scenario's narration. ``quote`` is the
    words themselves, so a reworded sentence cannot keep a claim it no longer
    makes, and so ``tools/claim_lint.py`` can tell which sentences are backed.
    The claim is backend-only: it rides on no model and reaches no response.
    """

    kind: str                      # one of CLAIM_KINDS
    subject: str                   # region id, e.g. "gpu-4"
    among: tuple[str, ...]         # comparison set; may include the subject
    scenario: str                  # guided scenario id that shows it
    window: tuple[float, float]    # trace clock, inclusive at both ends
    text_ref: str                  # whose words it backs
    quote: str = ""                # the words, as they stand in that text


def _claim_maps(anatomy: Any) -> list[Any]:
    if isinstance(anatomy, dict):
        return list(anatomy.values())
    if hasattr(anatomy, "regions"):
        return [anatomy]
    return list(anatomy)


def _claim_texts(maps: list[Any], presets: Iterable[Any]) -> dict[str, list[str]]:
    """Every text a claim may point at, by ``text_ref``. A bare region id or a
    bare ``overview`` means the first map that has one."""
    texts: dict[str, list[str]] = {}
    for m in maps:
        map_id = getattr(m, "id", "")
        overview = [getattr(m, "overview", "") or ""]
        texts[f"{map_id}/overview"] = overview
        texts.setdefault("overview", overview)
        for region in m.regions:
            description = [getattr(region, "description", "") or ""]
            texts[f"{map_id}/{region.id}"] = description
            texts.setdefault(region.id, description)
    for preset in presets:
        blocks = [str(b) for b in getattr(preset, "narration", ()) or ()]
        question = getattr(preset, "question", "")
        texts[f"scenario/{preset.id}"] = blocks + ([question] if question else [])
    return texts


def _claim_clock(state: Any) -> float:
    for name in _ELAPSED_FIELDS:
        if hasattr(state, name):
            return float(getattr(state, name))
    raise AssertionError("claims need a clock on the state; pass clock=")


def _first_throttle(ticks: list[Any], clock: Any, throttled: Any, region: str) -> float | None:
    for state in ticks:
        if region in throttled(state):
            return clock(state)
    return None


def _claim_problem(
    claim: Claim, others: list[str], ticks: list[Any],
    clock: Any, temps: Any, throttled: Any, fan_setter: Any, name: Any,
    headroom: Any = None,
) -> str | None:
    """What the trace shows instead of the claim, or ``None`` when it holds.
    The first offending tick is the one reported."""
    subject = claim.subject

    def reading(region: str, value: float) -> str:
        return f"{name(region)} {value:.1f} °C"

    if claim.kind in ("coolest", "hottest", "warmer_than"):
        low = claim.kind == "coolest"
        for state in ticks:
            t = temps(state)
            rival = (min if low else max)(others, key=lambda r: t[r])
            holds = t[subject] < t[rival] if low else t[subject] > t[rival]
            if not holds:
                return (
                    f"at t={clock(state):g} {reading(subject, t[subject])} "
                    f"against {reading(rival, t[rival])}"
                )
        return None

    if claim.kind == "tightest_when_hottest":
        def weather(state: Any) -> float:
            t = temps(state)
            return max(t[r] for r in others)

        peak = max(weather(s) for s in ticks)
        hot = [s for s in ticks if weather(s) == peak]
        rest = [s for s in ticks if weather(s) < peak]
        if not rest:
            return (
                f"the weather is {peak:.1f} °C on every tick of the window, "
                f"so the trace shows no hotter time to compare"
            )
        loosest_hot = max(hot, key=lambda s: headroom(s)[subject])
        tightest_rest = min(rest, key=lambda s: headroom(s)[subject])
        h_hot, h_rest = headroom(loosest_hot)[subject], headroom(tightest_rest)[subject]
        if h_rest <= h_hot:
            return (
                f"at t={clock(tightest_rest):g}, with the weather at "
                f"{weather(tightest_rest):.1f} °C, {name(subject)} is {h_rest:.1f} K "
                f"from its limit; at t={clock(loosest_hot):g}, the hottest "
                f"({peak:.1f} °C), it is {h_hot:.1f} K"
            )
        return None

    if claim.kind == "sets_fans":
        for state in ticks:
            t = temps(state)
            setter = fan_setter(state)
            if setter != subject:
                return (
                    f"at t={clock(state):g} the fan controller follows "
                    f"{name(setter) if setter else 'nothing'}, not {name(subject)}"
                )
            rival = max(others, key=lambda r: t[r])
            if t[rival] > t[subject]:
                return (
                    f"at t={clock(state):g} the fans follow {reading(subject, t[subject])} "
                    f"while {reading(rival, t[rival])} is hotter"
                )
        return None

    mine = _first_throttle(ticks, clock, throttled, subject)
    theirs = {r: _first_throttle(ticks, clock, throttled, r) for r in others}
    if claim.kind == "first_to_throttle":
        if mine is None:
            return f"{name(subject)} never throttles in the window"
        for region, at in theirs.items():
            if at is not None and at <= mine:
                return (
                    f"{name(region)} throttles at t={at:g}, "
                    f"{name(subject)} at t={mine:g}: not first"
                )
        return None

    # last_to_throttle
    if all(at is None for at in theirs.values()):
        return f"nothing else throttles in the window, so the trace shows no order for {name(subject)}"
    if mine is None:
        return None
    for region, at in theirs.items():
        if at is None:
            return (
                f"{name(subject)} throttles at t={mine:g} "
                f"and {name(region)} never does: not last"
            )
        if at >= mine:
            return (
                f"{name(region)} throttles at t={at:g}, "
                f"{name(subject)} at t={mine:g}: not last"
            )
    return None


def assert_claims(
    anatomy: Any,
    presets: Iterable[Any],
    simulate: Any,
    *,
    claims: Iterable[Claim] | None = None,
    registry: dict[str, dict[int, str]] | None = None,
    temps: Any = None,
    throttled: Any = None,
    fan_setter: Any = None,
    clock: Any = None,
    headroom: Any = None,
) -> None:
    """Run every claim's scenario and check the claim on the trace.

    ``anatomy`` is a map, a list of maps or a dict of them; ``presets`` the
    guided scenarios (``.id`` and ``.scenario``); ``simulate`` the engine,
    whose answer is a trace or a tuple that starts with one. Each scenario is
    run once. ``claims`` defaults to the ``claims`` attribute of the maps and
    their regions, for an app whose models carry them.

    How to read a state is the app's to say, because no two engines name
    their throttle or fan fields alike: ``temps(state)`` gives region id to
    temperature (default ``state.region_temps``), ``throttled(state)`` the
    region ids held back on that tick, ``fan_setter(state)`` the region the
    fan controller follows on that tick or ``None``, and ``clock(state)`` the
    tick's time (default: the state's own elapsed field). ``headroom(state)``
    gives region id to its distance from its limit, for
    ``tightest_when_hottest``. ``registry`` is the
    app's leveling registry; with it a claim may quote any reading level of
    the text it backs.

    A failure names the words, the scenario, the window and the readings that
    contradict them. When that happens, decide whether the sentence or the
    model is wrong; do not soften the claim to pass.
    """
    maps = _claim_maps(anatomy)
    presets = list(presets)
    if claims is None:
        claims = [
            c for m in maps
            for holder in (m, *m.regions)
            for c in (getattr(holder, "claims", None) or ())
        ]
    claims = list(claims)
    assert claims, "no claims to check"

    texts = _claim_texts(maps, presets)
    labels: dict[str, str] = {}
    for m in maps:
        for region in m.regions:
            labels.setdefault(region.id, getattr(region, "label", region.id))
    scenarios = {p.id: p.scenario for p in presets}
    temps = temps or (lambda state: state.region_temps)
    clock = clock or _claim_clock
    registry = registry or {}
    traces: dict[str, list[Any]] = {}

    def name(region: str) -> str:
        label = labels.get(region, region)
        return region if label == region else f"{label} ({region})"

    for claim in claims:
        where = f"claim on {claim.text_ref!r} ({claim.kind}, {claim.subject})"
        assert claim.kind in CLAIM_KINDS, f"{where}: {claim.kind!r} is not a claim kind"
        assert claim.text_ref in texts, (
            f"{where}: text_ref names no region, overview or scenario text"
        )
        assert claim.quote.strip(), f"{where}: the claim quotes no words"
        readings = [
            variant
            for block in texts[claim.text_ref]
            for variant in (block, *registry.get(block, {}).values())
        ]
        assert any(claim.quote in text for text in readings), (
            f"{where}: the words {claim.quote!r} are not in that text any more"
        )
        assert claim.scenario in scenarios, (
            f"{where}: {claim.scenario!r} is not a guided scenario"
        )
        others = [r for r in claim.among if r != claim.subject]
        assert others, f"{where}: nothing to compare {claim.subject} with"

        if claim.scenario not in traces:
            result = simulate(scenarios[claim.scenario])
            traces[claim.scenario] = list(result[0] if isinstance(result, tuple) else result)
        lo, hi = claim.window
        ticks = [s for s in traces[claim.scenario] if lo <= clock(s) <= hi]
        assert ticks, (
            f"{where}: the window {lo:g} to {hi:g} holds no tick of {claim.scenario!r}"
        )

        if claim.kind in _THROTTLE_KINDS:
            assert throttled is not None, f"{where}: a throttle claim needs throttled="
        else:
            painted = temps(ticks[0])
            compared = others if claim.kind == "tightest_when_hottest" else (claim.subject, *others)
            missing = [r for r in compared if r not in painted]
            assert not missing, f"{where}: {missing} carry no temperature in the trace"
        if claim.kind == "sets_fans":
            assert fan_setter is not None, f"{where}: a sets_fans claim needs fan_setter="
        if claim.kind == "tightest_when_hottest":
            assert headroom is not None, f"{where}: a tightest_when_hottest claim needs headroom="
            assert claim.subject in headroom(ticks[0]), (
                f"{where}: {claim.subject} carries no headroom in the trace"
            )

        problem = _claim_problem(
            claim, others, ticks, clock, temps, throttled, fan_setter, name,
            headroom,
        )
        assert problem is None, (
            f"claim fails: \"{claim.quote}\" ({claim.text_ref}) is not what "
            f"scenario {claim.scenario!r} shows over {lo:g} to {hi:g} "
            f"({claim.kind}): {problem}"
        )
