"""Mirroring, neighborhoods and node outages that end (DCI-008, 2026-12-26).

``/api/durability`` prices three things the protection explorer leaves out.
These tests pin the rules read from the sources, the reductions to the
explorer's own answers, and what the page may claim. The chain itself is
tested in ``twinkit/tests/test_durability.py``; the second, independent
implementation is ``tools/onefs_durability_check.py``.
"""

from __future__ import annotations

import ast
import importlib.util
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import durability_views as V
from app import protection as P
from app.leveling import variant_for
from app.main import app
from app.models import DurabilityQuery, ProtectionQuery
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)
REPO = Path(__file__).resolve().parents[3]


def view(**kw):
    return V.durability(DurabilityQuery(**kw))


def by_id(rows):
    return {r.id: r for r in rows}


# --- Mirroring -----------------------------------------------------------------

def test_mirrors_two_to_eight():
    """The blog's table: "2x to 8x: Mirrored over 2 to 8 nodes"."""
    m = by_id(view().mirrors)
    assert list(m) == ["2x", "3x", "4x", "5x", "6x", "7x", "8x"]
    assert m["3x"].tolerates == "2 drives or 2 nodes"
    assert m["2x"].tolerates == "1 drive or 1 node"
    assert m["3x"].efficiency_pct == pytest.approx(100 / 3)
    # Six nodes hold at most six copies.
    assert m["6x"].supported and not m["7x"].supported
    assert m["7x"].why_not == "needs at least 7 nodes"
    assert by_id(view(nodes=8).mirrors)["8x"].supported


def test_a_mirror_reads_one_copy_so_it_beats_the_same_tolerance_in_parity():
    """3x and +2n both survive two nodes. Without unreadable sectors they are
    the same chain on six nodes (u = 1, m = 2), so the same MTTDL; with the
    URE term the mirror's reprotect reads one unit, not four, so it does
    better."""
    m = by_id(view().mirrors)
    e = by_id(P.explore(ProtectionQuery()).rows)
    assert m["3x"].mttdl_years_no_ure == pytest.approx(e["+2n"].mttdl_years_no_ure, rel=1e-9)
    assert m["3x"].mttdl_years > e["+2n"].mttdl_years
    assert m["2x"].mttdl_years_no_ure == pytest.approx(e["+1n"].mttdl_years_no_ure, rel=1e-9)


def test_more_copies_never_hurt():
    m = [r for r in view().mirrors if r.supported]
    for lo, hi in zip(m, m[1:]):
        assert hi.mttdl_years > lo.mttdl_years
        assert hi.mttdl_years_no_ure > lo.mttdl_years_no_ure


# --- Neighborhoods ---------------------------------------------------------------

def test_neighborhood_sizes_follow_the_growth_patterns_the_blog_lists():
    """Stand-alone: "(39), (20, 20) ... (20, 39), (20, 20, 20)" (the blog's
    "(2, 20)" read as (20, 20)). Chassis: "(10, 10), (10, 11), (11, 11) ....
    (19, 20), (10, 10, 10, 10)"."""
    n = V.neighborhoods
    assert n(39, "stand-alone") == [39]
    assert n(40, "stand-alone") == [20, 20]
    assert n(59, "stand-alone") == [20, 39]
    assert n(60, "stand-alone") == [20, 20, 20]
    assert n(19, "chassis") == [19]
    assert n(20, "chassis") == [10, 10]
    assert sorted(n(21, "chassis")) == [10, 11]
    assert n(22, "chassis") == [11, 11]
    assert n(40, "chassis") == [10, 10, 10, 10]
    for style in ("stand-alone", "chassis"):
        for nodes in range(4, 41):
            sizes = n(nodes, style)
            assert sum(sizes) == nodes
            # The blog's chassis pattern ends "(19, 20)" before the split at
            # 40, one over its own stated maximum of 19; the twin follows the
            # pattern.
            slack = 1 if style == "chassis" else 0
            assert max(sizes) <= V.NEIGHBORHOOD_RULES[style]["maximum"] + slack or len(sizes) == 1


def test_chassis_nodes_spread_as_the_blog_says():
    c = V.chassis_nodes_together
    assert c(16, "chassis") == 4      # one neighborhood holds whole chassis
    assert c(20, "chassis") == 2      # partner nodes in different neighborhoods
    assert c(40, "chassis") == 1      # each node of a chassis in its own
    assert c(40, "stand-alone") is None


def test_below_the_split_neighborhoods_change_nothing():
    v = view().neighborhoods
    assert v.sizes == [6] and not v.split
    for r in v.rows:
        if r.supported:
            assert r.mttdl_years == pytest.approx(r.one_group_mttdl_years, rel=1e-12)
    e = by_id(P.explore(ProtectionQuery()).rows)
    assert by_id(v.rows)["+2d:1n"].mttdl_years == pytest.approx(e["+2d:1n"].mttdl_years, rel=1e-12)


def test_splitting_a_wide_pool_helps_where_drive_and_node_failures_dominate():
    """Without the URE term, two neighborhoods of 20 beat one group of 40
    for every policy: each holds half the failures and loses data only when
    its own components fail together."""
    v = view(nodes=40).neighborhoods
    assert v.sizes == [20, 20]
    for r in v.rows:
        if r.supported and r.one_group_mttdl_years_no_ure is not None:
            assert r.mttdl_years_no_ure > r.one_group_mttdl_years_no_ure, r.id


def test_a_neighborhood_too_small_for_a_policy_says_so():
    v = by_id(view(nodes=20, node_style="chassis").neighborhoods.rows)
    # Ten nodes per neighborhood: +4n needs nine nodes, fine; 8x needs eight.
    assert v["+4n"].supported and v["8x"].supported
    small = by_id(view(nodes=8, node_style="chassis").neighborhoods.rows)
    assert not small["+4n"].supported and small["+4n"].why_not.startswith("each neighborhood")


# --- Outages that end ----------------------------------------------------------

def test_every_outage_permanent_gives_the_explorers_answer():
    t = by_id(view(permanent_share_pct=100).transient.rows)
    e = by_id(P.explore(ProtectionQuery()).rows)
    for pid, row in t.items():
        if pid in e and e[pid].supported:
            assert row.mttdl_years == pytest.approx(e[pid].mttdl_years, rel=1e-12), pid
            assert row.mttdl_years_no_ure == pytest.approx(e[pid].mttdl_years_no_ure, rel=1e-12)
            assert row.permanent_mttdl_years == pytest.approx(e[pid].mttdl_years, rel=1e-12)
            assert row.unavailable_hours_per_year == 0.0


def test_the_default_split_and_where_it_lands():
    """A tenth of outages permanent, the rest back in a day. Dell's default
    +2d:1n then comes out at about 90 years with the URE ceiling and about
    8,000 without, against about 9 and 800 with every outage permanent:
    Dell's stated aim of 5,000+ years falls inside the bracket only here."""
    t = by_id(view().transient.rows)["+2d:1n"]
    assert 80 < t.mttdl_years < 100
    assert 7_000 < t.mttdl_years_no_ure < 9_000
    assert 8 < t.permanent_mttdl_years < 10
    assert 700 < t.permanent_mttdl_years_no_ure < 800
    assert t.mttdl_years < 5_000 < t.mttdl_years_no_ure
    assert t.dominant == "ure"


def test_defaults_are_the_estimates_listed():
    q = DurabilityQuery()
    assert q.permanent_share_pct == V.EXTRA_CONSTANTS["permanent_share_pct"].value
    assert q.return_hours == V.EXTRA_CONSTANTS["return_hours"].value
    assert all(c.estimated for c in V.EXTRA_CONSTANTS.values())
    p = ProtectionQuery()
    for f in ("nodes", "drives_per_node", "drive_tb", "fill_pct", "node_afr_pct",
              "reprotect_mbps_per_drive"):
        assert getattr(q, f) == getattr(p, f), f
    assert V.pool_of(q) == p


def test_fewer_permanent_outages_never_hurt_when_nodes_come_back_quickly():
    a = by_id(view(permanent_share_pct=50).transient.rows)
    b = by_id(view(permanent_share_pct=10).transient.rows)
    for pid in a:
        if a[pid].supported:
            assert b[pid].mttdl_years_no_ure >= a[pid].mttdl_years_no_ure * (1 - 1e-6), pid


# --- Copy, routes and wire ----------------------------------------------------

def test_every_new_block_reads_at_five_levels():
    blocks = [V.INTRO, V.MIRROR_NOTE, V.NEIGHBORHOOD_NOTE, V.TRANSIENT_NOTE, V.CAVEAT,
              *V.LOSS_WORDS.values()]
    for text in blocks:
        variants = {variant_for(text, level) for level in (1, 2, 3, 4, 5)}
        assert len(variants) == 5, text[:60]


def test_the_explorer_is_not_leveled_by_these_words():
    """The registry is keyed on the level-3 text: a phrase shared with
    protection.py would change /api/protection at levels 1, 2, 4 and 5."""
    ours = set(V.LOSS_WORDS.values())
    for body in ({}, {"nodes": 40}, {"nodeAfrPct": 20, "driveTb": 0.5}):
        def words(level):
            r = client.post(f"/api/protection?level={level}", json=body).json()
            return [x["dominantText"] for x in [*r["rows"], r["comparison"]]]
        assert not ours & set(words(3))
        for level in (1, 2, 4, 5):
            assert words(level) == words(3)


def test_what_the_caveat_says_about_dells_aim():
    """On the default pool +2d:1n reaches 5,000 years only with outages that
    end and no URE term; +2n and 3x reach it with the ceiling as a rate."""
    t = by_id(view().transient.rows)
    d = t["+2d:1n"]
    assert max(d.mttdl_years, d.permanent_mttdl_years, d.permanent_mttdl_years_no_ure) < 5_000
    assert d.mttdl_years_no_ure > 5_000
    assert min(t["+2n"].mttdl_years, t["3x"].mttdl_years) > 5_000


def test_a_long_outage_can_be_worse_than_a_failure_and_is_not_always():
    """What the sentence beside the sliders says: +1n with half its outages
    lasting 30 days comes out below the all-permanent figure (no URE term);
    at the slider's 168 h, a tenth permanent, nothing does."""
    t = by_id(view(permanent_share_pct=50, return_hours=720).transient.rows)["+1n"]
    assert t.mttdl_years_no_ure < t.permanent_mttdl_years_no_ure
    for r in view(return_hours=168).transient.rows:
        if r.supported:
            assert r.mttdl_years > r.permanent_mttdl_years
            assert r.mttdl_years_no_ure > r.permanent_mttdl_years_no_ure


def test_the_page_never_claims_a_dell_figure():
    r = view()
    assert "not a Dell durability figure" in r.caveat
    assert "5,000 years" in r.caveat
    for c in V.EXTRA_CONSTANTS.values():
        assert "Estimate" in c.source


def test_routes():
    g = client.get("/api/durability").json()
    assert g["scenario"] == DurabilityQuery().model_dump(by_alias=True)
    assert client.post("/api/durability", json=g["scenario"]).json() == g
    q = client.post("/api/durability", json={**g["scenario"], "nodes": 40,
                                             "nodeStyle": "chassis"}).json()
    assert q["neighborhoods"]["sizes"] == [10, 10, 10, 10]
    assert q["neighborhoods"]["chassisNodesTogether"] == 1
    assert client.post("/api/durability", json={"nodes": 3, "nodeStyle": "chassis"}).status_code == 422
    assert client.post("/api/durability", json={"permanentSharePct": 0}).status_code == 422
    novice = client.get("/api/durability?level=1").json()
    assert novice["intro"] != g["intro"]


def test_the_explorers_answers_did_not_move():
    """/api/durability is a new route; /api/protection at the default level is
    what it was (the golden store pins the digest; this pins two figures)."""
    r = client.get("/api/protection").json()
    row = next(x for x in r["rows"] if x["id"] == "+2d:1n")
    assert 9 < row["mttdlYears"] < 9.5 and 750 < row["mttdlYearsNoUre"] < 775


def test_modules_are_pure():
    assert_engine_is_pure(V)
    assert_engine_is_pure(P)


def test_wire_keys_match_the_frontend_types():
    ts = (REPO / "DellPowerScale/frontend/src/types.ts").read_text()
    g = client.get("/api/durability").json()
    for obj in (g, g["neighborhoods"], g["neighborhoods"]["rows"][0], g["transient"],
                g["transient"]["rows"][0], g["scenario"]):
        for key in obj:
            assert f"  {key}" in ts, key


# --- The browser serves absent fields as absent ------------------------------------

def test_no_model_relies_on_exclude_if():
    """The pydantic in Pyodide has no ``exclude_if``; a serializer does it."""
    src = (REPO / "DellPowerScale/backend/app/models.py").read_text()
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.keyword):
            assert node.arg != "exclude_if"


def test_absent_fields_stay_off_the_wire():
    g = client.get("/api/protection").json()
    for key in ("fileKib", "policy", "mix"):
        assert key not in g["scenario"]
    assert "atSize" not in g
    trace = client.get("/api/namespace").json()["trace"]
    for step in trace:
        for key in ("protection", "layoutData", "layoutFec", "usableTb", "fileTb",
                    "onDiskTb", "reprotected"):
            assert key not in step
    # And they appear once set.
    assert "atSize" in client.get("/api/protection?file_kib=4").json()
    assert "protection" in client.get("/api/namespace?scenario=reprotect").json()["trace"][-1]


def test_absent_fields_stay_off_even_where_exclude_if_is_ignored():
    """Pyodide's pydantic ignores ``exclude_if``. The serializer must not
    lean on it: dump with every field's ``exclude_if`` stripped and nothing
    may come back null."""
    from app.models import NamespaceState, ProtectionQuery as Q, ProtectionResponse as R
    for model in (NamespaceState, Q, R):
        for f in model.model_fields.values():
            assert getattr(f, "exclude_if", None) is None
    body = P.explore(ProtectionQuery()).model_dump(by_alias=True, mode="json")
    assert "atSize" not in body and "fileKib" not in body["scenario"]


# --- The second implementation -------------------------------------------------------

def _tool():
    spec = importlib.util.spec_from_file_location(
        "onefs_durability_check", REPO / "tools/onefs_durability_check.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _twinkit_hours(nodes, dpn, u, m, limit, lp, lt, ld, mn, mr, md, pn, pd, stress):
    from twinkit.durability import absorb, node_chain_transient
    rates = node_chain_transient(
        nodes=nodes, drives_per_node=dpn, units_per_node=u, parity=m,
        lam_node=lp, lam_transient=lt, lam_drive=ld, mu_node=mn, mu_return=mr,
        mu_drive=md, p_ure_node=pn, p_ure_drive=pd, drive_limit=limit, stress=stress)
    return absorb(rates, (0, 0, 0))[0]


def test_the_independent_implementation_agrees():
    tool = _tool()
    for case in tool.CASES:
        mine = tool.mttdl_hours(**case)
        got = _twinkit_hours(**case)
        assert got == pytest.approx(mine, rel=1e-9), case
    for nodes in range(4, 41):
        for style in ("stand-alone", "chassis"):
            assert sorted(tool.neighborhoods(nodes, style)) == sorted(V.neighborhoods(nodes, style))


def test_the_independent_implementation_prices_the_default_pool_as_served():
    """The tool builds the pool from first principles (repair hours, URE
    odds); the served +2d:1n figures must match it."""
    tool = _tool()
    t = by_id(view().transient.rows)["+2d:1n"]
    hours = tool.mttdl_hours(**tool.pool("+2d:1n", permanent=0.1, stress=1.0))
    assert t.mttdl_years == pytest.approx(hours / 8760, rel=1e-9)
    clean = tool.mttdl_hours(**tool.pool("+2d:1n", permanent=0.1, ure=False))
    assert t.mttdl_years_no_ure == pytest.approx(clean / 8760, rel=1e-9)


@pytest.mark.parametrize("kw, sizes", [
    (dict(nodes=40), [20, 20]),
    (dict(nodes=21, node_style="chassis"), [11, 10]),
])
def test_the_independent_implementation_prices_neighborhoods_and_mirrors(kw, sizes):
    """Each neighborhood priced by the tool on its own nodes, loss rates
    summed, against the served figures."""
    tool = _tool()
    v = view(**kw)
    assert v.neighborhoods.sizes == sizes
    rows = by_id(v.neighborhoods.rows)
    for pid in ("+2d:1n", "+2n", "3x"):
        for ure, split, whole in (
            (True, rows[pid].mttdl_years, rows[pid].one_group_mttdl_years),
            (False, rows[pid].mttdl_years_no_ure, rows[pid].one_group_mttdl_years_no_ure),
        ):
            hours = [tool.mttdl_hours(**tool.pool(pid, nodes=n, ure=ure)) for n in sizes]
            assert split == pytest.approx(1 / sum(8760 / h for h in hours), rel=1e-9)
            assert whole == pytest.approx(
                tool.mttdl_hours(**tool.pool(pid, nodes=sum(sizes), ure=ure)) / 8760, rel=1e-9)
    m = by_id(view().mirrors)
    for pid in ("2x", "3x", "4x"):
        assert m[pid].mttdl_years == pytest.approx(
            tool.mttdl_hours(**tool.pool(pid)) / 8760, rel=1e-9)
