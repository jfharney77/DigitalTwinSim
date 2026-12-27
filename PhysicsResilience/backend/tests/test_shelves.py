"""The copy shelves and the gap gate the map draws (DCI-056).

The engine already kept one list of copies per side of the gap and emitted
only their intact counts. It now emits the lists, how long until the gap
next opens, and how many slots a shelf has. These tests hold the new fields
to the old ones on every tick of every preset and every guided scenario.
"""

from __future__ import annotations

import pytest

from app.engine import simulate
from app.models import ResilienceConfig, Scenario, SimEvent, SimState
from app.presets import CONFIG_PRESETS, GUIDED_SCENARIOS, REPO_ONLY, VAULTED
from app.validation import validate

INCIDENT = [
    SimEvent(at_h=240, action="incident", value=500),
    SimEvent(at_h=280, action="contain"),
    SimEvent(at_h=290, action="attempt-restore"),
]
SLOW = [
    SimEvent(at_h=100, action="slow-incident"),
    SimEvent(at_h=400, action="attempt-restore"),
]


def assert_shelves(s: SimState, cfg: ResilienceConfig) -> None:
    """The four invariants of DCI-056 on one tick."""
    at = f"at h+{s.t_h}"
    for name, shelf, count in (
        ("repo", s.repo_shelf, s.repo_copies_intact),
        ("vault", s.vault_shelf, s.vault_copies_intact),
    ):
        # 1. The shelf and the count are the same list.
        assert sum(c.intact for c in shelf) == count, f"{name} shelf vs count {at}"
        # 2. Ages are whole hours, never negative, oldest first.
        ages = [c.age_h for c in shelf]
        assert all(a >= 0 for a in ages), f"{name} shelf has a negative age {at}"
        assert ages == sorted(ages, reverse=True), f"{name} shelf is not oldest-first {at}"
        # 3. Retention bounds the shelf.
        assert len(shelf) <= s.retention_copies, f"{name} shelf over retention {at}"
    assert s.retention_copies == cfg.retention_copies
    # 4. The countdown reads 0 in exactly the hours the gap is lit, unless a
    #    detector has suspended the sync, when the gap stays shut.
    if cfg.vault:
        assert 0 <= s.next_sync_in_h < cfg.vault_sync_every_h, at
        opens = s.next_sync_in_h == 0 and not s.sync_suspended
        assert opens == (s.region_load["gap"] == 100), (
            f"gate and gap load disagree {at}"
        )
        assert (s.t_h + s.next_sync_in_h) % cfg.vault_sync_every_h == 0, at
        assert opens or not s.vault_copied, f"a copy crossed a shut gap {at}"
    else:
        assert s.next_sync_in_h == -1, f"no vault, so no next sync {at}"
        assert s.vault_shelf == [], f"no vault, so nothing on its shelf {at}"
        assert not s.sync_suspended and not s.vault_copied, at
    # 5. No shelf holds the same copy twice.
    for shelf in (s.repo_shelf, s.vault_shelf):
        assert len({c.age_h for c in shelf}) == len(shelf), f"duplicate copy {at}"


PRESET_RUNS = [
    pytest.param(Scenario(config=p.config, duration_h=720, events=events),
                 id=f"{p.id}-{label}")
    for p in CONFIG_PRESETS
    for label, events in (("quiet", []), ("incident", INCIDENT), ("slow", SLOW))
]
GUIDED_RUNS = [pytest.param(g.scenario, id=g.id) for g in GUIDED_SCENARIOS]


@pytest.mark.parametrize("scenario", PRESET_RUNS + GUIDED_RUNS)
def test_the_four_shelf_invariants_hold_on_every_tick(scenario):
    trace, _, _ = simulate(scenario)
    for s in trace:
        assert_shelves(s, scenario.config)


def test_every_preset_is_covered():
    assert len(PRESET_RUNS) == 3 * len(CONFIG_PRESETS)
    assert {p.id for p in CONFIG_PRESETS} >= {"vaulted", "repo-only"}


def _backups_arent_enough() -> Scenario:
    return next(g for g in GUIDED_SCENARIOS if g.id == "backups-arent-enough").scenario


def test_the_repo_shelf_goes_bad_in_one_step_and_the_vault_takes_one_at_a_time():
    """Acceptance: all solid to all hatched at the step the engine marks the
    copies bad. The vault's locked tiles stay solid; corrupt ones arrive only
    through the syncs that follow, one each."""
    scenario = _backups_arent_enough()
    trace, log, _ = simulate(scenario)
    marked = next(e.t_h for e in log if "retained copies are corrupted" in e.message)
    before, at = trace[marked - 1], trace[marked]
    assert before.repo_shelf and all(c.intact for c in before.repo_shelf)
    assert at.repo_shelf and not any(c.intact for c in at.repo_shelf)
    assert len(at.repo_shelf) == len(before.repo_shelf) + (
        1 if marked % scenario.config.backup_every_h == 0 else 0
    )
    # No other step of the run is the flip.
    flips = [
        b.t_h for a, b in zip(trace, trace[1:])
        if any(c.intact for c in a.repo_shelf) and b.repo_shelf
        and not any(c.intact for c in b.repo_shelf)
    ]
    assert flips == [marked]
    # The vault: nothing already inside is ever touched. A copy is judged
    # by the hour it was taken, and only those from the onset on are bad.
    for s in trace:
        for c in s.vault_shelf:
            taken = s.t_h - c.age_h
            assert c.intact == (not marked <= taken < 352), (s.t_h, taken)
    assert sum(c.intact for c in at.vault_shelf) == 9 and len(at.vault_shelf) == 10
    ordered = trace[290].vault_shelf
    assert sum(c.intact for c in ordered) == 9 and len(ordered) == 12


def test_the_vault_is_one_sync_behind_the_repository():
    """The newest vault tile is the repository copy the last sync took."""
    trace, _, _ = simulate(Scenario(config=VAULTED, duration_h=200))
    s = trace[100]
    assert [c.age_h for c in s.repo_shelf] == [76, 52, 28, 4]
    assert [c.age_h for c in s.vault_shelf] == [76, 52, 28, 4]
    assert s.next_sync_in_h == 20


def _quiet_slow_run(cfg: ResilienceConfig, duration_h: int = 2160):
    """A slow incident from h+1200 that nobody ever contains."""
    return simulate(Scenario(config=cfg, duration_h=duration_h, events=[
        SimEvent(at_h=1200, action="slow-incident", value=20),
    ]))


@pytest.mark.parametrize("backup,sync,keep", [(24, 24, 14), (168, 24, 5), (6, 36, 7)])
def test_an_incident_unnoticed_past_retention_leaves_no_clean_vault_copy(backup, sync, keep):
    """Acceptance: longer than retention x sync cadence, and the vault is
    full of corrupt copies."""
    cfg = VAULTED.model_copy(update={
        "backup_every_h": backup, "vault_sync_every_h": sync,
        "retention_copies": keep,
    })
    assert 2160 - 1200 > keep * max(backup, sync)
    trace, _, _ = _quiet_slow_run(cfg)
    assert trace[1199].vault_copies_intact == len(trace[1199].vault_shelf) > 0
    assert trace[-1].vault_shelf and trace[-1].vault_copies_intact == 0


def test_the_same_run_with_detection_keeps_a_clean_vault_copy():
    """Acceptance: the detector suspends the sync, and says so once."""
    cfg = VAULTED.model_copy(update={"detection": True, "sensitivity": 5})
    trace, log, _ = _quiet_slow_run(cfg)
    lines = [e for e in log if e.message.startswith("Vault sync suspended")]
    assert len(lines) == 1 and lines[0].t_h == 1224  # latency 2 x 60 / 5
    assert trace[-1].vault_copies_intact == 13
    assert all(s.sync_suspended for s in trace[1224:])
    assert not any(s.vault_copied for s in trace[1224:])
    assert not any(s.sync_suspended for s in trace[:1224])
    # The hour the detector fires is a sync hour, and nothing crosses.
    assert trace[1224].next_sync_in_h == 0 and trace[1224].region_load["gap"] == 0


def test_the_sync_resumes_after_recovery_with_copies_made_since():
    cfg = VAULTED.model_copy(update={"detection": True, "sensitivity": 5})
    trace, _, summary = simulate(Scenario(config=cfg, duration_h=720, events=INCIDENT))
    assert summary.recovery_succeeded
    done = next(s.t_h for s in trace if s.recovered)
    assert not trace[done].sync_suspended
    after = [s for s in trace[done + 1:] if s.vault_copied]
    assert after and all(s.vault_shelf[-1].intact for s in after)
    assert all(s.t_h - s.vault_shelf[-1].age_h > done for s in after)


def test_weekly_backups_reach_the_vault_once_a_week():
    """Acceptance: a daily window with nothing newer behind it takes nothing."""
    cfg = VAULTED.model_copy(update={"backup_every_h": 168, "vault_sync_every_h": 24})
    trace, _, _ = simulate(Scenario(config=cfg, duration_h=2160))
    taken = [s.t_h for s in trace if s.vault_copied]
    assert taken == list(range(168, 2161, 168))
    assert len(trace[-1].vault_shelf) == 2160 // 168


def test_the_validation_line_states_the_coverage():
    def line(cfg):
        return next(v for v in validate(Scenario(config=cfg)) if v.rule_id == "vault-coverage")

    blind = line(VAULTED)
    assert "about 14 days" in blind.message and blind.level == "warning"
    assert "about 98 days" in line(VAULTED.model_copy(update={"backup_every_h": 168})).message
    seeing = line(VAULTED.model_copy(update={"detection": True}))
    assert seeing.level == "ok" and "suspends the sync" in seeing.message
    assert not [v for v in validate(Scenario(config=REPO_ONLY)) if v.rule_id == "vault-coverage"]


def test_retention_trims_the_oldest_copy():
    trace, _, _ = simulate(Scenario(config=VAULTED, duration_h=720))
    last = trace[-1]
    assert len(last.repo_shelf) == VAULTED.retention_copies == last.retention_copies
    assert last.repo_shelf[0].age_h == 24 * (VAULTED.retention_copies - 1)
    assert last.repo_shelf[-1].age_h == 0


def test_repo_only_has_no_gate_and_an_empty_vault_shelf():
    """Acceptance: with vault=False, next_sync_in_h is -1 on every tick."""
    trace, _, _ = simulate(Scenario(config=REPO_ONLY, duration_h=720, events=INCIDENT))
    assert {s.next_sync_in_h for s in trace} == {-1}
    assert all(s.vault_shelf == [] for s in trace)
    assert any(s.repo_shelf for s in trace)


def test_the_gate_is_open_exactly_in_the_sync_hours():
    """Acceptance: open on exactly the states where the gap load is 100."""
    for every in (6, 24, 36, 168):
        cfg = VAULTED.model_copy(update={"vault_sync_every_h": every})
        trace, _, _ = simulate(Scenario(config=cfg, duration_h=720, events=INCIDENT))
        open_hours = [s.t_h for s in trace if s.next_sync_in_h == 0]
        lit_hours = [s.t_h for s in trace if s.region_load["gap"] == 100]
        assert open_hours == lit_hours == list(range(0, 721, every))


def test_the_wire_keys_are_camel_case():
    trace, _, _ = simulate(Scenario(config=VAULTED, duration_h=48))
    wire = trace[-1].model_dump(by_alias=True)
    assert {"repoShelf", "vaultShelf", "nextSyncInH", "retentionCopies"} <= set(wire)
    assert set(wire["repoShelf"][0]) == {"ageH", "intact"}
