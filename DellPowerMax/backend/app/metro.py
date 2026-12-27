"""SRDF/Metro: which array keeps serving after a failure (TI-133).

A small pure state machine, separate from the power-on engine. Two arrays hold
one volume active/active. When an array stops hearing from its partner it
cannot tell a cut link from a destroyed site, so something has to decide which
side may keep acknowledging writes:

* ``bias``: a rule set in advance. The preferred (R1) side serves and the other
  side stops, whatever actually happened.
* ``witness``: a third party in its own failure domain grants a lock to one
  side. The preferred side asks first, so it wins a tie; a lone survivor is
  the only one asking.

What the two rules do follows Dell's SRDF/Metro Overview and Best Practices
(H14556.7, read from a mirror copy; see ``sources.json``). One failure at a
time, no timings. The write counts are illustrative.
"""

from __future__ import annotations

from .leveling import L
from .models import (
    MetroChoice,
    MetroOutcome,
    MetroStep,
    MetroStudy,
    SourceLink,
)

FAILURES = ("link", "preferred-site", "other-site")
ARBITERS = ("bias", "witness")

# Writes the hosts send in one step of the drawing (illustrative).
BATCH = 100
# Writes acknowledged, and so held by both arrays, before anything fails
# (illustrative).
MIRRORED_BEFORE = 1000

SOURCES = [
    SourceLink(
        label=(
            "Dell EMC PowerMax and VMAX All Flash: SRDF/Metro Overview and Best "
            "Practices, H14556.7 (a mirror copy; the diagrams were not read)"
        ),
        url="https://manuals.plus/m/30ad318db0862254fc2472db0908c6ee873a6024e9b448264a8a3d7122c746a5.pdf",
    ),
    SourceLink(
        label=(
            "Dell KB 000209777: setting SRDF/Metro preference for witness "
            "protected groups (read as a summary)"
        ),
        url="https://www.dell.com/support/kbdoc/en-us/000209777/powermax",
    ),
]


def decide(failure: str, arbiter: str) -> tuple[bool, bool]:
    """``(preferred serves, other serves)`` once the arbiter has acted."""
    if failure not in FAILURES:
        raise ValueError(f"unknown failure {failure!r}")
    if arbiter not in ARBITERS:
        raise ValueError(f"unknown arbiter {arbiter!r}")
    preferred_alive = failure != "preferred-site"
    other_alive = failure != "other-site"
    if arbiter == "bias":
        # The rule never looks at what failed: preferred on, other off.
        return preferred_alive, False
    # Witness: one lock, first request wins, and the preferred side asks first.
    if preferred_alive:
        return True, False
    return False, other_alive


def _step(
    step: int,
    label: str,
    description: str,
    preferred: str,
    other: str,
    link: str,
    acked: int,
    only_preferred: int = 0,
    only_other: int = 0,
    ruling: str = "",
) -> MetroStep:
    # A write is lost when its only copy sits on a destroyed array.
    lost = (only_preferred if preferred == "destroyed" else 0) + (
        only_other if other == "destroyed" else 0
    )
    # The copies have diverged when each array holds acknowledged writes that
    # the other lacks: neither can be discarded without losing one.
    divergent = (
        only_preferred + only_other if only_preferred and only_other else 0
    )
    serving = (preferred == "serving", other == "serving")
    return MetroStep(
        step=step,
        label=label,
        description=description,
        ruling=ruling,
        preferred=preferred,
        other=other,
        preferred_serving=serving[0],
        other_serving=serving[1],
        link=link,
        writes_acked=acked,
        writes_only_on_preferred=only_preferred,
        writes_only_on_other=only_other,
        acked_writes_divergent=divergent,
        rpo_writes_lost=lost,
        service="up" if any(serving) else "stopped",
    )


def _before() -> MetroStep:
    return _step(
        0,
        "Before the failure",
        L(
            standard=(
                "Both arrays serve the same volume. A write is acknowledged "
                "only after both hold it."
            ),
            novice=(
                "Two storage systems, in two places, look like one disk to "
                "the servers. A server is told a write is finished only when "
                "both systems have stored it."
            ),
            expert="Active/active; acknowledgement after commit on R1 and R2.",
        ),
        "serving",
        "serving",
        "up",
        MIRRORED_BEFORE,
    )


def _what_is_seen(failure: str) -> str:
    if failure == "link":
        return L(
            standard=(
                "The link between the sites is cut. Each array only knows "
                "that its partner has stopped answering."
            ),
            novice=(
                "The connection between the two places is cut. Both systems "
                "are fine, but each one only notices that the other has gone "
                "quiet."
            ),
            expert="Link partition: each side sees its partner not ready.",
        )
    if failure == "preferred-site":
        return L(
            standard=(
                "The preferred site is destroyed. The other array only knows "
                "that its partner has stopped answering, which is exactly "
                "what a cut link looks like."
            ),
            novice=(
                "The favoured site is lost, for example in a fire. The system "
                "at the other site only notices that its partner has gone "
                "quiet. A broken cable would look just the same."
            ),
            expert="R1 site loss; R2 cannot distinguish it from a partition.",
        )
    return L(
        standard=(
            "The other, non-preferred site is destroyed. The preferred array "
            "only knows that its partner has stopped answering."
        ),
        novice=(
            "The site that was not favoured is lost. The system at the "
            "favoured site only notices that its partner has gone quiet."
        ),
        expert="R2 site loss; R1 sees its partner not ready.",
    )


def _ruling(failure: str, arbiter: str) -> str:
    if arbiter == "bias":
        if failure == "preferred-site":
            return L(
                standard=(
                    "Bias is a rule set in advance: the non-preferred side "
                    "stops when it loses its partner. The survivor follows "
                    "the rule, so no array is serving."
                ),
                novice=(
                    "With bias, the rule was fixed beforehand: if the two "
                    "lose touch, the system that is not favoured must stop. "
                    "The survivor obeys it, even though the favoured one no "
                    "longer exists. Nothing is left serving the data."
                ),
                expert=(
                    "Bias: R2 goes not ready regardless of cause. R1 is gone. "
                    "No host-accessible side."
                ),
            )
        return L(
            standard=(
                "Bias is a rule set in advance: the preferred side keeps "
                "serving and the other side stops."
            ),
            novice=(
                "With bias, the rule was fixed beforehand: the favoured "
                "system carries on and the other one stops."
            ),
            expert="Bias: R1 stays read/write, R2 not ready.",
        )
    if failure == "preferred-site":
        return L(
            standard=(
                "The survivor asks the witness at the third site for the "
                "lock. The destroyed side never asks, so the survivor gets "
                "it and serves."
            ),
            novice=(
                "The surviving system asks the referee at a third place for "
                "permission to carry on. The lost system cannot ask, so the "
                "survivor is given permission and keeps serving."
            ),
            expert="R2 takes the witness lock uncontested and serves.",
        )
    if failure == "link":
        return L(
            standard=(
                "Both arrays ask the witness for the lock. The preferred side "
                "asks first and gets it, so the other side stops."
            ),
            novice=(
                "Both systems ask the referee for permission to carry on. "
                "The favoured one is allowed to ask first, wins, and the "
                "other one stops."
            ),
            expert="Both request the lock; R1 has priority. R2 not ready.",
        )
    return L(
        standard=(
            "The preferred array asks the witness for the lock, gets it, and "
            "carries on serving."
        ),
        novice=(
            "The favoured system asks the referee for permission to carry on "
            "and is given it."
        ),
        expert="R1 takes the lock and serves.",
    )


def _after(preferred_serves: bool, other_serves: bool) -> str:
    if preferred_serves or other_serves:
        return L(
            standard=(
                "Hosts that can reach the serving array carry on. New writes "
                "exist on that array only, so there is one copy until the "
                "pair is rebuilt."
            ),
            novice=(
                "Servers that can reach the working system carry on. New data "
                "is now stored in one place only, until the pair is put back "
                "together."
            ),
            expert="Service continues unmirrored on the winner.",
        )
    return L(
        standard=(
            "No write is acknowledged anywhere. The data on the survivor is "
            "whole, but it stays unavailable until someone intervenes and "
            "forces it into service."
        ),
        novice=(
            "No server can store or read anything. The data at the surviving "
            "site is complete, but a person has to step in and order that "
            "system to start serving."
        ),
        expert="Outage until the survivor is forced; data intact on R2.",
    )


def steps_for(failure: str, arbiter: str) -> list[MetroStep]:
    """Before, the decision, and one batch of writes later."""
    preferred_serves, other_serves = decide(failure, arbiter)

    def state(dead: bool, serves: bool) -> str:
        return "destroyed" if dead else "serving" if serves else "stopped"

    preferred = state(failure == "preferred-site", preferred_serves)
    other = state(failure == "other-site", other_serves)
    link = "cut" if failure == "link" else "lost"
    return [
        _before(),
        _step(
            1,
            "The decision",
            _what_is_seen(failure),
            preferred,
            other,
            link,
            MIRRORED_BEFORE,
            # A field of its own: the reading level resolves whole strings.
            ruling=_ruling(failure, arbiter),
        ),
        _step(
            2,
            "Afterwards",
            _after(preferred_serves, other_serves),
            preferred,
            other,
            link,
            MIRRORED_BEFORE + (BATCH if preferred_serves or other_serves else 0),
            only_preferred=BATCH if preferred_serves else 0,
            only_other=BATCH if other_serves else 0,
        ),
    ]


def both_keep_writing() -> list[MetroStep]:
    """The counterfactual: the link is cut and neither side stops."""
    rows = [_before()]
    text = L(
        standard=(
            "Both sides acknowledge writes the other never sees. The two "
            "volumes now disagree, and reconciling them means throwing away "
            "writes a host was told were safe."
        ),
        novice=(
            "Both systems keep accepting data that the other never receives. "
            "The two copies stop matching. To join them again, some data that "
            "a server was told was safe would have to be thrown away."
        ),
        expert="Split brain: divergent acknowledged writes on R1 and R2.",
    )
    for n, label in enumerate(("One batch later", "Two batches later"), start=1):
        rows.append(
            _step(
                n,
                label,
                text,
                "serving",
                "serving",
                "cut",
                MIRRORED_BEFORE + 2 * n * BATCH,
                only_preferred=n * BATCH,
                only_other=n * BATCH,
            )
        )
    return rows


def _outcomes() -> list[MetroOutcome]:
    out = []
    for arbiter in ARBITERS:
        for failure in FAILURES:
            last = steps_for(failure, arbiter)[-1]
            out.append(
                MetroOutcome(
                    failure=failure,
                    arbiter=arbiter,
                    preferred=last.preferred,
                    other=last.other,
                    service=last.service,
                )
            )
    return out


def study(failure: str, arbiter: str) -> MetroStudy:
    return MetroStudy(
        failure=failure,
        arbiter=arbiter,
        failures=[
            MetroChoice(id="link", name="Link cut"),
            MetroChoice(id="preferred-site", name="Preferred site destroyed"),
            MetroChoice(id="other-site", name="Other site destroyed"),
        ],
        arbiters=[
            MetroChoice(id="bias", name="Bias"),
            MetroChoice(id="witness", name="Witness"),
        ],
        intro=L(
            standard=(
                "An array that stops hearing from its partner cannot tell a "
                "cut link from a destroyed site. Something has to say which "
                "side may keep writing: a rule set in advance (bias) or a "
                "witness in a third place."
            ),
            novice=(
                "When one of the two storage systems stops hearing from the "
                "other, it cannot know whether the cable broke or the other "
                "site burned down. Something has to say which system may "
                "carry on. That is either a rule fixed beforehand (bias) or a "
                "referee in a third place (the witness)."
            ),
            expert=(
                "Partition and site loss are indistinguishable from one side. "
                "Arbitration: device bias or witness."
            ),
        ),
        steps=steps_for(failure, arbiter),
        counterfactual=both_keep_writing(),
        counterfactual_note=L(
            standard=(
                "What if the link were cut and neither side stopped? This is "
                "why one side is stopped on purpose."
            ),
            novice=(
                "Suppose the connection broke and both systems simply "
                "carried on. This shows why one of them is stopped on purpose."
            ),
            expert="Counterfactual: partition with no arbitration.",
        ),
        outcomes=_outcomes(),
        counters_note=L(
            standard=(
                "Divergent writes are acknowledged writes left on both sides "
                "that the other side lacks. Lost writes are acknowledged "
                "writes with no copy left on a surviving array. The write "
                "counts are illustrative."
            ),
            novice=(
                "Divergent means the two systems each hold finished writes "
                "the other does not have. Lost means a finished write has no "
                "copy left anywhere. The numbers of writes are made up to "
                "show the idea."
            ),
            expert="Counts illustrative; one batch per step.",
        ),
        witness_note=L(
            standard=(
                "The witness can be a third array or a virtual appliance. It "
                "belongs in a failure domain of its own, and Dell recommends "
                "at least two. If no witness is available, the pair falls "
                "back to bias, so the bias outcomes apply."
            ),
            novice=(
                "The referee can be a third storage system or a small program "
                "on a separate computer. It should sit somewhere that a "
                "disaster at either site would not reach, and Dell suggests "
                "having at least two. If no referee can be found, the pair "
                "goes back to the fixed rule."
            ),
            expert=(
                "Array Witness or vWitness, separate fault domain, two "
                "minimum. No witness available: effective type Bias."
            ),
        ),
        left_out=[
            L(
                standard=(
                    "One failure at a time. A witness lost in the same moment "
                    "as a site or the link is not modelled."
                ),
                novice=(
                    "Only one thing breaks at a time here. The referee "
                    "breaking at the same moment as something else is not "
                    "shown."
                ),
                expert="Single failures only; no concurrent witness loss.",
            ),
            L(
                standard=(
                    "With a witness, PowerMaxOS can choose a different winner "
                    "from the one you prefer, for example by host "
                    "connectivity or the health of each array. Here the "
                    "preferred side stays preferred."
                ),
                novice=(
                    "The real system may favour the other side if that side "
                    "is in better shape, for example if only it can reach the "
                    "servers. This drawing keeps the favourite fixed."
                ),
                expert="Winner-selection criteria not modelled.",
            ),
            L(
                standard=(
                    "No timings, no host path or cluster behaviour, and no "
                    "recovery or resynchronisation."
                ),
                novice=(
                    "How long each thing takes, what the servers' own "
                    "software does, and how the pair is repaired afterwards "
                    "are not shown."
                ),
                expert="No timings, multipathing, clustering or recovery.",
            ),
        ],
        sources=SOURCES,
    )
