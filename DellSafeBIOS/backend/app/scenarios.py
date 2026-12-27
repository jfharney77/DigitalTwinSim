"""The offline-laptop scenario for the SafeBIOS twin (DCI-155).

``engine.simulate()`` is the story with a connected laptop: the alteration
waits for the next scheduled check and that check fails it. Here the laptop
is offline when that check comes round. The agent measures, cannot reach
Dell's cloud, and the check ends with code 13 and no verdict, so the stale
pass stays on record. Dell documents no early retry after code 13 (the twin
found none in the pages it read), so the next chance is the next scheduled
check a day later, which finds the laptop online and fails the image.

The first seven steps are the default trace's, unchanged. The last four are
the default's last four moved one interval later, with prose written for this
timeline; the step that is new is ``offline``. Same purity rule as the
engine: no FastAPI, no IO, no timers, nothing random. Timings are
illustrative; code 13 and the 24-hour default are Dell's.
"""

from __future__ import annotations

from .engine import CHECK_INTERVAL_MINUTES, CODE_NETWORK_ERROR, measure, simulate, tampered_image
from .leveling import L
from .models import ScenarioInfo, VerifyState

BASELINE = "baseline"
OFFLINE_LAPTOP = "offline-laptop"

SCENARIOS = [
    ScenarioInfo(
        id=BASELINE,
        name="Connected laptop",
        summary=L(
            standard=(
                "The alteration waits for the next scheduled check, which "
                "fails it about 17.6 hours later (illustrative)."
            ),
            novice=(
                "The laptop is online when its next daily check comes "
                "round, and the check catches the change about seventeen "
                "and a half hours after it was made. The timing is an "
                "example."
            ),
            expert="Next scheduled check fails the image at ~17.6 h (illustrative).",
        ),
    ),
    ScenarioInfo(
        id=OFFLINE_LAPTOP,
        name="Offline laptop",
        summary=L(
            standard=(
                "The laptop is offline at the next scheduled check, which "
                "ends with code 13 and no verdict. Nothing retries early, so "
                "the alteration goes unseen for another full day: about "
                "41.6 hours in all (illustrative)."
            ),
            novice=(
                "When the daily check comes round the laptop has no "
                "internet connection, so the check cannot reach Dell and "
                "gives no answer at all. The next try is a whole day later. "
                "The change goes unnoticed for about forty-one and a half "
                "hours instead of seventeen and a half. The timing is an "
                "example."
            ),
            expert="Scheduled check offline: code 13, no verdict; next check +24 h fails it at ~41.6 h.",
        ),
    ),
]

SCENARIO_IDS = [s.id for s in SCENARIOS]


def _offline_trace() -> list[VerifyState]:
    base = simulate()
    by_phase = {s.phase: s for s in base}
    head = [s for s in base if s.phase not in {"remeasure", "mismatch", "capture", "notify"}]
    shift = CHECK_INTERVAL_MINUTES
    remeasure = by_phase["remeasure"]
    offline_digest = measure(tampered_image())[:12]

    offline = remeasure.model_copy(
        update={
            "step": len(head),
            "phase": "offline",
            "label": "The scheduled check runs offline: code 13, no verdict",
            "description": L(
                novice=(
                    "The daily check comes round on time. Trusted Device "
                    "reads the startup program and works out its "
                    "fingerprint, which is now quite different from this "
                    "morning's. But the laptop has no internet connection: "
                    "it is on a train, or in a hotel whose network blocks "
                    "the connection. The fingerprint cannot reach Dell, so "
                    "nobody compares it with the right one. The check ends "
                    "with error 13, which means no connection, and gives no "
                    "answer. No answer is not a pass. But the last answer on "
                    "record is still this morning's pass, so the laptop "
                    "still looks fine. Dell does not describe trying again "
                    "when the connection returns, so the next chance is "
                    "tomorrow's check."
                ),
                standard=(
                    "The 24-hour interval comes round and the agent hashes "
                    "the altered image (measuredDigest changes), but the "
                    "laptop is offline. The measurement never leaves the "
                    "device, so measurementsSent stays at 1, no verdict is "
                    "issued, and resultCode reads 13, the code Dell "
                    "documents for a network connectivity error. No "
                    "connection means no verdict; it never means a pass. "
                    "The recorded verdict is still the morning's pass, now "
                    "a day old. Dell's pages describe no automatic retry "
                    "after code 13, so the model waits for the next "
                    "scheduled check. A retry when the network returns "
                    "would close most of this gap; that is a design option, "
                    "not a documented feature."
                ),
                expert=(
                    "Scheduled check offline: digest computed, not sent; "
                    "code 13, no verdict; stale pass stands. No documented "
                    "retry, so next chance +24 h."
                ),
            ),
            "measured_digest": offline_digest,
            "measurements_sent": by_phase["selfreport"].measurements_sent,
            "result_code": CODE_NETWORK_ERROR,
        }
    )

    def later(state: VerifyState, step: int, label: str, description: str, **update) -> VerifyState:
        return state.model_copy(
            update={
                "step": step,
                "label": label,
                "description": description,
                "elapsed_minutes": state.elapsed_minutes + shift,
                "undetected_tamper_minutes": state.undetected_tamper_minutes + shift,
                **update,
            }
        )

    hours = (by_phase["mismatch"].undetected_tamper_minutes + shift) / 60
    tail = [
        later(
            remeasure, len(head) + 1,
            "A day later, online again, the check measures and sends",
            L(
                novice=(
                    "Another day passes and the next daily check runs. This "
                    "time the laptop is connected, so the fingerprint "
                    "reaches Dell. On the laptop nothing has changed: the "
                    "error from yesterday is the last result, the health "
                    "report says 'healthy', and the last real answer is a "
                    "pass from two days ago."
                ),
                standard=(
                    "One interval after the offline attempt the agent runs "
                    "again, and this time the measurement leaves the device: "
                    "measurementsSent goes to 2. resultCode still reads 13 "
                    "from yesterday, and the recorded verdict is the pass "
                    "from the first check, now nearly two days old."
                ),
                expert="Next scheduled check, online: measurement sent (2). Code 13 still on record.",
            ),
            verdict_age_minutes=remeasure.verdict_age_minutes + shift,
            result_code=CODE_NETWORK_ERROR,
        ),
        later(
            by_phase["mismatch"], len(head) + 2,
            "The comparison fails, off the device, a day late",
            L(
                novice=(
                    f"Dell's service compares the fingerprint with the "
                    f"right one, they differ, and the answer is fail. It "
                    f"came about {hours:.1f} hours after the change, an "
                    f"example figure, against about seventeen and a half "
                    f"on a laptop that was online. One missed check cost a "
                    f"whole day, because nothing tried again sooner. The "
                    f"laptop still decided nothing: the verdict came from "
                    f"outside, as before."
                ),
                standard=(
                    f"The cloud compares and issues a fail. "
                    f"undetectedTamperMinutes stops at about {hours:.1f} "
                    f"hours (illustrative), one full interval more than the "
                    f"connected laptop's 17.6, because the check that would "
                    f"have caught it found no network. This is the offline "
                    f"row of the blind-window panel in one trace: each "
                    f"missed check adds an interval. Both verdicts were "
                    f"decided off the host; verdictsDecidedOnHost is 0."
                ),
                expert=f"Off-host fail at ~{hours:.1f} h (illustrative): one missed check adds one interval. 0 on-host verdicts.",
            ),
        ),
        later(
            by_phase["capture"], len(head) + 3,
            by_phase["capture"].label,
            L(
                novice=(
                    "As on a connected laptop, the failed check makes "
                    "Trusted Device save a copy of the altered startup "
                    "program for investigators. It is just a day later."
                ),
                standard=(
                    "The fail triggers the image capture exactly as in the "
                    "connected story, a day later: a signed copy of the "
                    "image read from memory, kept on the device for "
                    "investigation."
                ),
                expert="Fail triggers capture, one interval late.",
            ),
        ),
        later(
            by_phase["notify"], len(head) + 4,
            by_phase["notify"].label,
            L(
                novice=(
                    "The company's IT screen is told, a day later than it "
                    "would have been. Until now the IT staff saw one thing "
                    "about this laptop: an error 13 from yesterday, which "
                    "looks like a network problem, not an attack. A fleet "
                    "with many laptops that are often offline should watch "
                    "for repeated error 13s for that reason."
                ),
                standard=(
                    "The fleet console is alerted. Before this step the "
                    "only sign it had was yesterday's code 13, which reads "
                    "as a connectivity problem. A laptop that is offline "
                    "often stretches its blind window by whole intervals, "
                    "which is why repeated code 13s on one device are worth "
                    "a look of their own."
                ),
                expert="Console alerted a day late. Repeated code 13 is itself a signal worth watching.",
            ),
        ),
    ]
    return [*head, offline, *tail]


def simulate_scenario(scenario: str = BASELINE) -> list[VerifyState]:
    """The default trace or the offline-laptop one; KeyError if unknown."""
    if scenario == BASELINE:
        return simulate()
    if scenario == OFFLINE_LAPTOP:
        return _offline_trace()
    raise KeyError(scenario)
