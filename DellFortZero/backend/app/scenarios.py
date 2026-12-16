"""``engine-down``: the policy engine stops answering (TI-085). Pure.

Deleting the inside leaves one service between every person and every
resource. This script takes it away. Grants already issued run until they
expire, no new one can be issued, and one grant lifetime later nobody reaches
anything. Then one of two endings:

* wait: the engine returns and every session is decided again;
* bypass: somebody enables a standing allow rule for the internal segment,
  which admits people on position alone. ``implicit_trust_grants`` leaves
  zero for the only time in this twin, and the engine returning does not
  take the rule away.

What it rests on. NIST SP 800-207 (August 2020), read on 12 December 2026:
tenet 6 (authentication and authorization are strictly enforced before access
is allowed) and section 5.2, which says resources cannot connect without the
policy administrator's permission, that an operational error could stop an
entire enterprise if the policy engine or administrator became inaccessible,
and that replication lowers the risk without removing it. That section as
read says nothing about a bypass rule. Failing closed is this twin's reading
of the zero-trust principle: no published description of what Fort Zero does
when its engine fails, or of how it is made redundant, was found. The DoD
reference architecture was not read (the server refused the download).

Assumptions, all illustrative: six sessions; grants issued evenly across one
lifetime; a client renews when its lease expires, not before; enforcement
points cache no decision; the engine is down for 15 minutes; 0.999
availability for one engine.
"""

from __future__ import annotations

from .engine import PILLARS, simulate
from .leveling import L
from .models import (
    OutageState,
    ReplicaAvailability,
    ScenarioInfo,
    SessionEdge,
    SourceLink,
)
from .ttl import TRACE_TTL_S, exposure_s

ENGINE_DOWN = "engine-down"

#: The lifetime the default trace issues at ``grant``, seconds.
LIFETIME_S = int(TRACE_TTL_S)
#: Sessions in the cohort.
COHORT = 6
#: Seconds between one session's issue and the next: evenly spaced.
SPACING_S = LIFETIME_S // COHORT
#: When the rule is switched on, when the intruder uses it, when the engine
#: returns. Seconds after the engine stops. Illustrative.
BYPASS_AT_S = LIFETIME_S + 60
INHERIT_AT_S = LIFETIME_S + 120
RECOVERY_AT_S = 900
#: Availability of one engine. An assumption, not a Dell figure.
ENGINE_AVAILABILITY = 0.999
REPLICAS = 2
_MINUTES_PER_YEAR = 365.25 * 24 * 60

_NAMES = "ABCDEF"


def replica_availability(single: float, replicas: int = REPLICAS) -> float:
    """At least one of ``replicas`` engines up, if their failures are
    independent: 1 - (1 - a)^n."""
    return 1 - (1 - single) ** replicas


def downtime_minutes_per_year(availability: float) -> float:
    return (1 - availability) * _MINUTES_PER_YEAR


def seconds_left(t: int) -> list[int]:
    """Seconds left on each session's lease ``t`` seconds after the engine
    stops. Session i was issued (COHORT - 1 - i) * SPACING_S before."""
    return [max(0, (i + 1) * SPACING_S - t) for i in range(COHORT)]


def sessions_live(t: int) -> int:
    return sum(1 for s in seconds_left(t) if s > 0)


def locked_out_by(outage_s: float, lifetime_s: float = LIFETIME_S) -> float:
    """Fraction of evenly spaced sessions cut off by an outage this long."""
    return min(1.0, outage_s / lifetime_s)


def _state(
    step: int,
    phase: str,
    t: int,
    label: str,
    description: str,
    active: list[str],
    *,
    left: list[int],
    issued: int,
    engine_up: bool = False,
    rule: bool = False,
    intruder: bool = False,
    cost: int = 1,
) -> OutageState:
    edges = [
        SessionEdge(
            id=f"session-{_NAMES[i].lower()}",
            label=f"Session {_NAMES[i]}",
            via="rule" if rule else ("lease" if s > 0 else "closed"),
            seconds_left=0 if rule else s,
        )
        for i, s in enumerate(left)
    ]
    if rule:
        edges.append(
            SessionEdge(
                id="intruder",
                label="Intruder's host",
                via="rule" if intruder else "closed",
                seconds_left=0,
                intruder=True,
            )
        )
    live = [e for e in edges if e.via == "lease"]
    return OutageState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=active,
        engine_up=engine_up,
        sessions_live=len(live),
        sessions_on_rule=sum(1 for e in edges if e.via == "rule"),
        implicit_trust_grants=sum(1 for e in edges if e.via == "rule"),
        engine_grants_issued=issued,
        trust_ttl_seconds=max((e.seconds_left for e in live), default=0),
        elapsed_seconds=t,
        edges=edges,
        cycle_cost=cost,
    )


def _grant_text() -> str:
    return L(
        novice=(
            f"Six people are working. Each was given permission to reach one "
            f"thing for {LIFETIME_S} seconds, and they were let in one after "
            f"another, {SPACING_S} seconds apart, so their permissions run "
            f"out one after another too. All of that depends on one service, "
            f"the policy engine: the part that decides who gets in. Nobody is "
            f"inside anything, so there is no other way to be let in. Watch "
            f"what happens when that one service stops."
        ),
        plain=(
            f"Six sessions, each holding a {LIFETIME_S} second lease on one "
            f"resource, issued {SPACING_S} seconds apart. Every lease came "
            f"from the policy engine and will need the engine again when it "
            f"runs out. With no trusted inside, there is no other way to get "
            f"access."
        ),
        standard=(
            f"Six sessions are live, each with a {LIFETIME_S} second grant on "
            f"one resource, issued {SPACING_S} seconds apart. This is the "
            f"ordinary state of a zero-trust estate, and it shows the price "
            f"of deleting the inside: one decision service stands between "
            f"every person and every resource, and every lease has to come "
            f"back to it to be renewed."
        ),
        technical=(
            f"Cohort of six, TTL {LIFETIME_S} s, issue times spaced "
            f"{SPACING_S} s. Renewal at expiry, no enforcement-point decision "
            f"cache. The PDP is on the path of every renewal and there is no "
            f"ambient authorization to fall back on."
        ),
        expert=(
            f"Six sessions, TTL {LIFETIME_S} s, {SPACING_S} s spacing. PDP on "
            f"every renewal path; no ambient authorization."
        ),
    )


def _outage_text() -> str:
    return L(
        novice=(
            "The policy engine stops answering. It could be a broken update, "
            "a lost network link or an attack on the service itself. Nothing "
            "changes on screen for the six people yet, because a permission "
            "already given still counts until its time is up. But no new "
            "permission can be given to anyone. The system could let people "
            "through while it cannot check them. It does not: no decision "
            "means no access. That is the zero-trust principle as this "
            "model reads it; what Dell's product does here has not been "
            "published."
        ),
        plain=(
            "The policy engine stops answering. Existing leases stay good "
            "until they expire, and no new one can be issued to anyone. "
            "Access fails closed: with no decision there is no access. That "
            "is this twin's reading of zero trust, not a published Fort Zero "
            "behaviour."
        ),
        standard=(
            "The policy engine stops answering. The six grants already issued "
            "stay good until they expire, and from this moment no new grant "
            "can be issued to anyone. The system fails closed, because a "
            "request that cannot be decided has not been allowed. That is the "
            "zero-trust principle and this twin's reading of it; Fort Zero's "
            "behaviour on engine failure is not published as far as this twin "
            "found."
        ),
        technical=(
            "PDP unreachable. Issued grants run to expiry; issuance stops. "
            "Fail-closed, per the principle that authorization is enforced "
            "before access; Fort Zero's own failure mode is unpublished as "
            "far as found. Enforcement-point decision caching would behave "
            "like a longer TTL."
        ),
        expert=(
            "PDP down: issuance stops, issued grants run out. Fail-closed "
            "(principle, not a published Fort Zero behaviour)."
        ),
    )


def _expiring_text(name: str, live: int, t: int) -> str:
    return L(
        novice=(
            f"Session {name}'s permission has run out, {t} seconds after the "
            f"engine stopped. The software asks for a new one and nothing "
            f"answers, so that person loses access. People still working: "
            f"{live} of 6. Nobody has done anything wrong and nothing has "
            f"been attacked. Their time was up and there is no one to renew "
            f"it."
        ),
        plain=(
            f"Session {name}'s lease expires {t} seconds into the outage. The "
            f"renewal gets no answer and the connection closes. Live "
            f"sessions: {live} of 6."
        ),
        standard=(
            f"{t} seconds into the outage session {name}'s lease runs out, "
            f"the renewal gets no answer and its path to the resource closes. "
            f"Live sessions: {live} of 6. Because the leases were issued at "
            f"even intervals, access drains in a straight line, not all at "
            f"once."
        ),
        technical=(
            f"t+{t} s: grant {name} expires, renewal unanswered. Live "
            f"{live}/6; linear drain follows from uniform issue times."
        ),
        expert=f"t+{t} s: {name} expires. Live {live}/6.",
    )


def _lockedout_text() -> str:
    return L(
        novice=(
            f"{LIFETIME_S} seconds after the engine stopped, the last "
            f"permission has run out. Nobody can reach anything. It could not "
            f"have taken longer, because no permission lasts more than "
            f"{LIFETIME_S} seconds. The system has given nothing away by "
            f"mistake, and the business has stopped. Now somebody has to "
            f"choose: wait for the engine to come back, or switch on a rule "
            f"that lets people in without asking it."
        ),
        plain=(
            f"Every lease has expired, {LIFETIME_S} seconds after the engine "
            f"stopped, which is one lifetime. Nothing was wrongly allowed and "
            f"nobody can work. The choice is to wait or to add a rule that "
            f"skips the engine."
        ),
        standard=(
            f"One lifetime after the engine stopped, at {LIFETIME_S} seconds, "
            f"the last grant expires and nobody reaches anything. No implicit "
            f"trust has been granted and no work is being done. Somebody now "
            f"has two choices: wait for the engine to return, or enable a "
            f"standing rule that admits people without it."
        ),
        technical=(
            f"t+{LIFETIME_S} s: live grants 0. Upper bound on time to total "
            f"lockout is one TTL. Implicit grants still 0. Decision point: "
            f"hold fail-closed, or stand up a PDP bypass."
        ),
        expert=(
            f"t+{LIFETIME_S} s: zero live grants, bound = one TTL. Hold or "
            f"bypass."
        ),
    )


def _wait_recovery_text() -> str:
    idle = RECOVERY_AT_S - LIFETIME_S
    return L(
        novice=(
            f"The engine comes back after {RECOVERY_AT_S // 60} minutes. All "
            f"six ask again, and each request is checked from the start, as "
            f"any new one would be. Nothing was left open in the meantime, so "
            f"there is nothing to clean up. The cost was {idle} seconds in "
            f"which nobody could work. All six asking at the same moment is "
            f"also a small rush on the engine that has just restarted."
        ),
        plain=(
            f"The engine returns at {RECOVERY_AT_S} seconds and decides all "
            f"six again from scratch. The price of failing closed was {idle} "
            f"seconds with no access for anyone."
        ),
        standard=(
            f"The engine returns {RECOVERY_AT_S} seconds after it stopped and "
            f"all six are decided again on current evidence. The price of "
            f"waiting was {idle} seconds in which nobody could work, and no "
            f"rule to find and remove afterwards. The six now renew together, "
            f"which is the renewal burst the grant-lifetime planner counts."
        ),
        technical=(
            f"PDP restored at t+{RECOVERY_AT_S} s; six fresh decisions. Cost: "
            f"{idle} s of total unavailability, zero residual policy. The "
            f"cohort is now synchronised, the renewal-burst case in the TTL "
            f"planner."
        ),
        expert=(
            f"Restored t+{RECOVERY_AT_S} s. {idle} s dark, no residual rule, "
            f"cohort now synchronised."
        ),
    )


def _bypass_text() -> str:
    return L(
        novice=(
            "Somebody with the authority to do it switches on a rule: "
            "anything on the office network may reach these six things, no "
            "questions asked. Everyone is working again within a minute. Look "
            "at the row for implicit trust, which means access given just "
            "for where you are. It has read zero everywhere else in this "
            "model. It now reads 6. No time limit is attached to the rule and "
            "nobody is checking who is using it. This is the old wall, built "
            "again in a hurry."
        ),
        plain=(
            "A standing rule is enabled: the internal network segment may "
            "reach the six resources. Work resumes. Implicit trust grants go "
            "from 0 to 6, and nothing about the rule expires. It is a "
            "perimeter again."
        ),
        standard=(
            "A standing bypass rule is enabled: anything on the internal "
            "segment may reach the six resources without a decision. Work "
            "resumes, and implicit trust grants go from 0 to 6 for the first "
            "time in this twin. The rule carries no expiry, checks no identity "
            "and no device, and is the perimeter rebuilt."
        ),
        technical=(
            "Static allow for the internal segment, no PDP consultation. Six "
            "sessions restored on position alone; implicit_trust_grants 6, no "
            "TTL, no posture or identity evaluation. Perimeter semantics."
        ),
        expert="Static segment allow. Implicit grants 6, no TTL: a perimeter.",
    )


def _inherited_text() -> str:
    return L(
        novice=(
            "The intruder from the main story is still on a computer inside "
            "the office network. Before, that position got them nothing. The "
            "new rule asks only where a request comes from, so it lets them "
            "in too. Implicit trust now reads 7: six staff and one intruder. "
            "Nothing was hacked to make this happen. The rule did it."
        ),
        plain=(
            "The compromised internal host, which reached nothing in the main "
            "trace, matches the rule. Implicit trust grants: 7. The rule "
            "cannot tell the intruder from staff, because it asks only where "
            "they are."
        ),
        standard=(
            "The compromised host from the breach step, which reached nothing "
            "there, now matches the rule and is let through with everyone "
            "else. Implicit trust grants: 7. The rule cannot tell staff from "
            "intruder because position is the only thing it asks about."
        ),
        technical=(
            "The breach-step host satisfies the segment match and is "
            "admitted. implicit_trust_grants 7; position is the sole "
            "predicate, so no discrimination is possible."
        ),
        expert="Breach-step host matches. Implicit grants 7.",
    )


def _bypass_recovery_text() -> str:
    return L(
        novice=(
            f"The engine comes back after {RECOVERY_AT_S // 60} minutes, and "
            f"nothing improves by itself. The rule is still switched on, so "
            f"nobody needs to ask the engine for anything, and the intruder "
            f"still has access. Implicit trust stays at 7 until a person "
            f"remembers the rule and removes it. An emergency rule needs an "
            f"owner and an end time decided before it is switched on."
        ),
        plain=(
            "The engine is back but the rule is still there. No session needs "
            "to ask the engine, so implicit trust stays at 7 until someone "
            "removes the rule."
        ),
        standard=(
            "The engine returns and nothing changes. The standing rule still "
            "admits everyone on the segment, so no session asks the engine for "
            "a grant and implicit trust stays at 7. It ends when a person "
            "removes the rule. An emergency path needs an owner, an alarm and "
            "an expiry written into it before the day it is used."
        ),
        technical=(
            "PDP restored; static allow persists and shadows it, so no "
            "renewals reach the PDP and implicit grants hold at 7. Removal is "
            "manual. Emergency access needs owner, alerting and built-in "
            "expiry."
        ),
        expert="PDP back, allow rule shadows it. Implicit 7 until removed.",
    )


def simulate_engine_down(bypass: bool = False) -> list[OutageState]:
    """The outage, then one of the two endings."""
    granted = COHORT
    states = [
        _state(
            0, "grant", 0, "Engine up: six sessions, one lease each", _grant_text(),
            ["identity", "device", "workload", "data", "policy"],
            left=seconds_left(0), issued=granted, engine_up=True,
        ),
        _state(
            1, "outage", 1, "The policy engine stops answering", _outage_text(),
            ["visibility", "automation"],
            left=seconds_left(1), issued=granted, cost=2,
        ),
    ]
    for i in range(COHORT - 1):
        t = (i + 1) * SPACING_S
        live = sessions_live(t)
        states.append(
            _state(
                len(states), "expiring", t,
                f"Session {_NAMES[i]}'s lease runs out: {live} of {COHORT} left",
                _expiring_text(_NAMES[i], live, t),
                ["identity", "workload", "data"],
                left=seconds_left(t), issued=granted,
            )
        )
    states.append(
        _state(
            len(states), "lockedout", LIFETIME_S,
            "Every lease has expired: nobody reaches anything",
            _lockedout_text(), ["identity", "visibility"],
            left=seconds_left(LIFETIME_S), issued=granted, cost=4,
        )
    )
    if not bypass:
        states.append(
            _state(
                len(states), "recovery", RECOVERY_AT_S,
                "The engine returns and decides all six again",
                _wait_recovery_text(), [*PILLARS, "policy"],
                left=[LIFETIME_S] * COHORT, issued=granted + COHORT,
                engine_up=True,
            )
        )
        return states
    closed = [0] * COHORT
    states.append(
        _state(
            len(states), "bypass", BYPASS_AT_S,
            "Someone enables a standing allow rule", _bypass_text(), ["network"],
            left=closed, issued=granted, rule=True, cost=2,
        )
    )
    states.append(
        _state(
            len(states), "inherited", INHERIT_AT_S,
            "The intruder's host matches the rule too", _inherited_text(),
            ["network"], left=closed, issued=granted, rule=True,
            intruder=True, cost=3,
        )
    )
    states.append(
        _state(
            len(states), "recovery", RECOVERY_AT_S,
            "The engine returns; the rule is still there",
            _bypass_recovery_text(), ["network", "policy"],
            left=closed, issued=granted, engine_up=True, rule=True,
            intruder=True,
        )
    )
    return states


def replicas() -> ReplicaAvailability:
    pair = replica_availability(ENGINE_AVAILABILITY)
    single_min = downtime_minutes_per_year(ENGINE_AVAILABILITY)
    pair_min = downtime_minutes_per_year(pair)
    return ReplicaAvailability(
        single=ENGINE_AVAILABILITY,
        replicas=REPLICAS,
        combined=pair,
        single_downtime_minutes=single_min,
        combined_downtime_minutes=pair_min,
        note=L(
            novice=(
                f"One way to make this rarer is to run two engines. If one "
                f"engine is up 99.9% of the time, it is down about "
                f"{single_min:.0f} minutes a year. Two that fail separately "
                f"are both down about {pair_min:.1f} minutes a year. The word "
                f"separately carries the whole result: two engines that use "
                f"the same list of users or the same rules can be broken by "
                f"one mistake, and then the second one adds little. The 99.9% "
                f"is an assumed figure."
            ),
            standard=(
                f"Two engines, each available 99.9% of the time, are both "
                f"down about {pair_min:.1f} minutes a year against "
                f"{single_min:.0f} for one, if they fail independently. A "
                f"shared identity source or shared policy data breaks that "
                f"independence, and one bad change then takes both. The 99.9% "
                f"is an assumption, not a Dell figure."
            ),
            expert=(
                f"1-(1-a)^2 with assumed a = 0.999: {pair_min:.1f} vs "
                f"{single_min:.0f} min/yr. Holds only without common-cause "
                f"failure (identity, policy data)."
            ),
        ),
    )


def lifetime_note() -> str:
    """Longer grants ride out outages and lengthen theft exposure."""
    outage = LIFETIME_S // 2
    double = 2 * LIFETIME_S
    cut = locked_out_by(outage) * COHORT
    cut_double = locked_out_by(outage, double) * COHORT
    exp = exposure_s(LIFETIME_S, None)
    exp_double = exposure_s(double, None)
    return L(
        novice=(
            f"How long a permission lasts matters both ways. An engine "
            f"failure of {outage} seconds cuts off {cut:g} of the 6 people "
            f"when permissions last {LIFETIME_S} seconds, and {cut_double:g} "
            f"of 6 on average when they last {double}. But a stolen "
            f"permission then stays usable for longer: {exp_double:.0f} "
            f"seconds on average instead of {exp:.0f}, if nothing cancels it "
            f"early."
        ),
        standard=(
            f"Longer grants ride out outages and lengthen theft exposure. A "
            f"{outage} s outage cuts off {cut:g} of 6 sessions at a "
            f"{LIFETIME_S} s lifetime and {cut_double:g} of 6 on average at "
            f"{double} s, while the average time a stolen grant stays usable, "
            f"with no push revocation, goes from {exp:.0f} s to "
            f"{exp_double:.0f} s. An enforcement point that caches decisions "
            f"rides out short outages the same way, and costs the same."
        ),
        expert=(
            f"{outage} s outage: {cut:g}/6 cut at T={LIFETIME_S}, "
            f"{cut_double:g}/6 at {double}; no-push exposure {exp:.0f} to "
            f"{exp_double:.0f} s. Decision caching is equivalent to longer T."
        ),
    )


def intro() -> str:
    return L(
        novice=(
            "Every request in this model is checked by one service. This "
            "story switches that service off and counts how long people can "
            "still work. Play it to the end, then try the other ending, "
            "where someone adds a shortcut rule to get everyone working "
            "again, and watch the row for implicit trust."
        ),
        standard=(
            "Removing the inside puts one decision service between every "
            "person and every resource. This scenario takes it away: issued "
            "grants run until they expire, none can be renewed, and one "
            "lifetime later nobody reaches anything. Then choose the ending: "
            "wait, or enable a bypass rule."
        ),
        expert=(
            "PDP outage, fail-closed: drain over one TTL. Two endings: hold, "
            "or a static allow that takes implicit grants above zero."
        ),
    )


def scenario_infos() -> list[ScenarioInfo]:
    return [
        ScenarioInfo(
            id=ENGINE_DOWN,
            title="The policy engine goes down",
            summary=intro(),
            hero="sessionsLive",
            is_failure=True,
            sources=[
                SourceLink(
                    label=(
                        "NIST SP 800-207, Zero Trust Architecture, "
                        "sections 2.1 and 5.2"
                    ),
                    url="https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-207.pdf",
                )
            ],
        )
    ]
