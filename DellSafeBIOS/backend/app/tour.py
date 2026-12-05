"""The narrated tour of the SafeBIOS twin: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that move a camera across the map of the decision, peel the device from its
operating system down to the firmware underneath, pin the verification trace
at the moments that carry the story, and narrate each one. The frontend
player owns the clock; nothing here knows about time, IO or the web
(AST-checked in ``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``verdict-from-outside``: the firmware's own report
reads healthy, the comparison in Dell's cloud fails, and the second is the
one that counts. Every claim the scripts make is one the engine, the anatomy
or ``tests/test_engine.py`` already makes; the trace index named in each beat
is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the map model:

    0  what is visible from outside the device: Windows, the device's edge,
       and everything off the host
    1  inside Windows: the agent, the result record, the captured-image folder
    2  below the operating system: the BIOS image, its own checks, ME firmware
"""

from __future__ import annotations

from twinkit.tour import (
    TourChoice,
    TourQuestion,
    CameraTarget,
    Tour,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import TrustMap

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "verdict-from-outside"

_OUTSIDE = 0
_IN_WINDOWS = 1
_BELOW_THE_OS = 2

_FIRMWARE = ["bios-image", "self-check", "me-firmware"]
_OFF_HOST = ["known-good", "verifier"]


def layer_map(anatomy: TrustMap) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"firmware", "selfcheck", "me"}:
            layers[region.id] = _BELOW_THE_OS
        elif region.kind in {"agent", "record", "capture"}:
            layers[region.id] = _IN_WINDOWS
        else:
            layers[region.id] = _OUTSIDE
    return layers


def build_tour(anatomy: TrustMap) -> Tour:
    """The SafeBIOS tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="a-pc-and-its-judge",
            title="A PC, an edge, and what lies beyond it",
            script=L(
                novice=(
                    "This is not a picture of a laptop. It is a picture of "
                    "a question: can this laptop's startup software be "
                    "trusted, and who gets to say? The left half is the "
                    "laptop. The tall strip in the middle is its edge. "
                    "Everything to the right of the strip is somewhere "
                    "else: Dell's records, Dell's checking service, and "
                    "the screen where a company's IT staff watch their "
                    "machines. A free Dell program called Trusted Device "
                    "is installed. Nothing has been checked yet."
                ),
                standard=(
                    "This map is a decision, not a chassis. The device is "
                    "on the left and the strip in the middle is its edge. "
                    "To the right, off the host, are the known-good "
                    "measurements Dell holds, the comparison Dell's cloud "
                    "runs, and the customer's fleet console. The Dell "
                    "Trusted Device agent is installed and nothing has "
                    "been measured. Dell SafeBIOS is the name for all of "
                    "it; the part this tour follows is the off-host check."
                ),
                expert=(
                    "Map of the decision: device left, device edge, "
                    "off-host reference, verifier and console right. Agent "
                    "installed, nothing measured."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="below-the-os",
            title="Underneath Windows",
            script=L(
                novice=(
                    "Peel Windows away and this is what is underneath. "
                    "The big block is the BIOS: the first program the "
                    "laptop runs, stored on a chip, before Windows exists. "
                    "Next to it are the checks the laptop runs on that "
                    "program by itself, such as refusing updates not "
                    "signed by Dell. They are good checks and they stop "
                    "most attacks. But see where they are drawn: in the "
                    "same row as the thing they check. They are part of "
                    "it. The third block is a separate small processor's "
                    "software, checked the same way as the BIOS."
                ),
                standard=(
                    "Below the operating system sit three things. The BIOS "
                    "image is the firmware the processor runs first. "
                    "Beside it are the on-device protections Dell lists "
                    "under SafeBIOS: Secure Boot, verified boot, "
                    "authenticated updates, measured boot, recovery. They "
                    "are drawn in the same row as the image on purpose, "
                    "because what they report is produced by the firmware "
                    "or passes through it. The third block is the Intel "
                    "Management Engine firmware, which Trusted Device "
                    "verifies the same off-host way."
                ),
                expert=(
                    "Below the OS: BIOS image, its on-host protections in "
                    "the same row, ME firmware. On-host checks report "
                    "through what they check."
                ),
            ),
            camera=frame("windows", *_FIRMWARE, "dtd-agent"),
            region_ids=_FIRMWARE,
            layer_reveal=_BELOW_THE_OS,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="a-fingerprint-is-taken",
            title="A measurement, taken on the device",
            script=L(
                novice=(
                    "Trusted Device reads the startup program and works "
                    "out its fingerprint: a long number calculated from "
                    "every byte, so that changing one byte changes the "
                    "whole number. It does the same for the management "
                    "engine's software. Notice who is doing this. The "
                    "program taking the fingerprint runs in Windows, on "
                    "the laptop, on top of the thing it is measuring. So "
                    "the measuring happens here. What does not happen "
                    "here comes next."
                ),
                standard=(
                    "The agent measures the BIOS image: it reads it and "
                    "computes a hash, SHA-512 on supported platforms "
                    "since version 7.2 according to Dell. The Intel ME "
                    "firmware is measured alongside. Note where this is "
                    "done. The measurement is taken on the host, by "
                    "software running above the firmware it reads. "
                    "Off-host describes the reference and the comparison, "
                    "not the measuring, and Dell does not publish how the "
                    "agent reads the image."
                ),
                expert=(
                    "Agent hashes the BIOS image (SHA-512) and ME "
                    "firmware, in-OS, on-host. The read path is "
                    "unpublished."
                ),
            ),
            camera=frame("dtd-agent", "bios-image", "me-firmware"),
            region_ids=["dtd-agent", "bios-image", "me-firmware"],
            layer_reveal=_BELOW_THE_OS,
            trace_cursor=1,
            duration_ms=26_000,
        ),
        TourStep(
            id="the-reference-lives-elsewhere",
            title="The right answer is kept somewhere else",
            script=L(
                novice=(
                    "The fingerprint has crossed the edge of the laptop "
                    "and now only the right-hand side is lit. Dell wrote "
                    "the startup program, so Dell knows what its "
                    "fingerprint should be and keeps that number on its "
                    "own servers. Dell's service compares the two. They "
                    "match: pass. The laptop was never shown the correct "
                    "number and did not make the decision. If the correct "
                    "number were stored on the laptop, anyone able to "
                    "change the startup program could change the number "
                    "to match."
                ),
                standard=(
                    "The measurement has crossed the device's edge, over "
                    "HTTPS with a pinned certificate, and only off-host "
                    "regions are lit. Dell's cloud holds a known-good "
                    "measurement for each BIOS it has released and "
                    "compares the device's measurement against it. They "
                    "are equal, so the verdict is a pass. The device never "
                    "holds the reference. A reference kept on the machine "
                    "could be rewritten by whoever rewrote the firmware."
                ),
                expert=(
                    "Off-host: measured digest equals stored known-good, "
                    "pass. The device never holds the reference."
                ),
            ),
            camera=frame("device-edge", *_OFF_HOST),
            region_ids=_OFF_HOST,
            layer_reveal=_BELOW_THE_OS,
            trace_cursor=3,
            duration_ms=28_000,
        ),
        TourStep(
            id="green-and-wrong",
            title="Healthy, by its own account",
            script=L(
                novice=(
                    "Hours later an attacker has changed the startup "
                    "program, and also the part of it that reports on its "
                    "own health. The tour pauses here because this is the "
                    "dangerous stretch. The laptop's own report says "
                    "healthy. Dell's last answer on record says pass, but "
                    "that was this morning, before the change. Every sign "
                    "anyone can see is green and every sign is wrong. "
                    "Nothing on the laptop can settle it, because "
                    "everything on the laptop runs on top of the altered "
                    "program. This lasts until the next daily check."
                ),
                standard=(
                    "The firmware has been altered: an implant, and a "
                    "patch to the code that reports the firmware's own "
                    "status. This is the longest stage in the trace. The "
                    "self-report reads healthy, because the thing that "
                    "writes it is part of what changed. The verdict on "
                    "record is a pass, and it is stale. Both green signs "
                    "are wrong, and they stay wrong until the next "
                    "scheduled check, 24 hours after the last by default. "
                    "The attack and its 54 altered bytes are illustrative."
                ),
                expert=(
                    "Image altered, status block patched: self-report "
                    "healthy, recorded pass stale. Blind until the 24 h "
                    "check. Attack illustrative."
                ),
            ),
            camera=frame("windows", "bios-image", "self-check"),
            region_ids=["bios-image", "self-check", "windows"],
            layer_reveal=_BELOW_THE_OS,
            trace_cursor=6,
            duration_ms=34_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer (spec 29).
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The firmware has been altered, and it still "
                        "reports that it is healthy. The next daily check "
                        "is about to run. What do you think the check "
                        "will say?"
                    ),
                    standard=(
                        "The firmware is altered and its own report reads "
                        "healthy. The next scheduled check is about to "
                        "run. What verdict comes back?"
                    ),
                    expert=(
                        "Tampered image, self-report healthy. Next "
                        "scheduled verification returns?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "Pass. The altered firmware controls what the "
                            "PC says about itself, so it can make the "
                            "check come out clean"
                        ),
                        standard=(
                            "A pass, because the altered firmware "
                            "controls what the device reports about "
                            "itself"
                        ),
                        expert=(
                            "Pass; the implant controls the report"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "Fail. The decision is made in Dell's cloud "
                            "by comparing the new fingerprint with the "
                            "correct one kept there, even though the "
                            "firmware still calls itself healthy"
                        ),
                        standard=(
                            "A fail, decided in Dell's cloud against the "
                            "known-good measurement, while the firmware's "
                            "own report still reads healthy"
                        ),
                        expert=(
                            "Fail, decided off-host; self-report still "
                            "healthy"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "Fail, and the firmware's own report changes "
                            "to unhealthy at the same moment, because the "
                            "protections built into the PC notice the "
                            "change too"
                        ),
                        standard=(
                            "A fail, and the firmware's own report flips "
                            "to unhealthy as the on-device protections "
                            "catch it too"
                        ),
                        expert=(
                            "Fail on both; self-report flips"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The check sends a new fingerprint of the "
                        "firmware, and in Dell's cloud it does not match "
                        "the correct one. The verdict is a fail. At that "
                        "same step the firmware's own report still says "
                        "healthy. The firmware cannot vouch for itself, "
                        "and nobody asked it to. Both verdicts in the "
                        "trace were decided beyond the edge of the PC, so "
                        "the number of verdicts decided on the PC itself "
                        "is zero."
                    ),
                    standard=(
                        "The next scheduled check sends a new "
                        "measurement, and in Dell's cloud it does not "
                        "match the known-good one. The verdict is a fail. "
                        "On this same step the firmware's own report "
                        "still reads healthy. The firmware cannot vouch "
                        "for itself, and it was not asked to. The count "
                        "of verdicts decided on the host is zero."
                    ),
                    expert=(
                        "New measurement mismatches the known-good in "
                        "Dell's cloud: fail. Self-report still healthy. "
                        "Verdicts decided on host: zero."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The verdict comes from outside",
            script=L(
                novice=(
                    "The daily check runs again. The new fingerprint goes "
                    "to Dell, Dell compares it with the one on record, "
                    "and this time they differ: fail. Now two answers "
                    "disagree. The laptop's own report still says "
                    "healthy. Dell's says fail. The one to believe is the "
                    "one from outside, made with a record the attacker "
                    "could not reach. The thing being judged does not get "
                    "to be the judge. Two verdicts have been given in "
                    "this story and the laptop decided neither."
                ),
                standard=(
                    "The next scheduled check sends a new measurement, "
                    "and in Dell's cloud it does not match the known-good "
                    "one. The verdict is a fail. On this same step the "
                    "firmware's own report still reads healthy. The "
                    "firmware cannot vouch for itself, and it was not "
                    "asked to. Both verdicts in the trace were decided "
                    "past the device's edge, so the count of verdicts "
                    "decided on the host is zero. On a server a separate "
                    "chip in the box plays this part. Here it is a "
                    "service outside the box."
                ),
                expert=(
                    "Re-check: digest differs from known-good, fail, "
                    "decided off-host. Self-report still healthy. Zero "
                    "verdicts decided on the host."
                ),
            ),
            camera=frame("bios-image", "self-check", "device-edge", *_OFF_HOST),
            region_ids=["bios-image", "self-check", "device-edge", *_OFF_HOST],
            layer_reveal=_BELOW_THE_OS,
            trace_cursor=8,
            duration_ms=42_000,
        ),
        TourStep(
            id="keep-the-evidence",
            title="Keep the evidence",
            script=L(
                novice=(
                    "A fail raises a question: what exactly was changed? "
                    "Because the check failed, Trusted Device copies the "
                    "altered startup program into a file on the laptop. "
                    "The file is signed so it cannot be quietly swapped, "
                    "and it is kept for 200 days. An analyst can compare "
                    "it with Dell's original and see what the attacker "
                    "put there. Simply restoring a good copy would fix "
                    "the laptop and throw the evidence away. Note that "
                    "nothing has been repaired yet."
                ),
                standard=(
                    "A failed off-host verification triggers Image "
                    "Capture. Dell's guide says the agent copies the "
                    "tampered image from memory to a signed file, kept "
                    "for 200 days and exportable by an administrator, so "
                    "that analysts can see what changed. Restoring a "
                    "known-good BIOS first would destroy that evidence. "
                    "The capture is taken on the compromised host, so it "
                    "is evidence to weigh. The firmware is still altered."
                ),
                expert=(
                    "Fail triggers capture: signed image file from "
                    "memory, kept 200 days. Taken on the compromised "
                    "host. No repair."
                ),
            ),
            camera=frame("dtd-agent", "image-capture", "bios-image"),
            region_ids=["bios-image", "dtd-agent", "image-capture"],
            layer_reveal=_BELOW_THE_OS,
            trace_cursor=9,
            duration_ms=28_000,
        ),
        TourStep(
            id="someone-is-told",
            title="Someone is told",
            script=L(
                novice=(
                    "Last, the news reaches a person. The fail is written "
                    "in the laptop's log, the company's management tools "
                    "collect it, and on the IT staff's screen this one "
                    "laptop is marked as failing. What they do next is up "
                    "to them: cut it off from the network, collect the "
                    "saved copy, restore a clean startup program. Look at "
                    "the whole map once more. The laptop still says it is "
                    "healthy. The answer that mattered was made on the "
                    "far side of its edge."
                ),
                standard=(
                    "The fail leaves the device again, to the customer's "
                    "own tools: Dell names Microsoft Intune, CrowdStrike "
                    "Falcon, Carbon Black and SIEM products reading the "
                    "Windows events. One alert is raised. Isolation, "
                    "analysis and BIOS recovery are the administrator's "
                    "decisions and are not modelled. The final state is "
                    "the argument: firmware altered, self-report healthy, "
                    "off-host verdict fail, and no verdict ever decided "
                    "on the host."
                ),
                expert=(
                    "Console alerted via Intune, EDR or SIEM. Final: "
                    "altered, self-report healthy, off-host fail, zero "
                    "on-host verdicts."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["event-log", "fleet-console"],
            layer_reveal=_OUTSIDE,
            trace_cursor=10,
            duration_ms=28_000,
        ),
    ]

    return Tour(
        id="safebios-tour",
        title="Who decides whether the firmware is sound",
        intro=L(
            novice=(
                "A guided walk through one laptop's firmware check, before "
                "and after an attack, narrated beat by beat. Sit back and "
                "watch, or pause and click anything to look closer; the "
                "tour waits for you."
            ),
            standard=(
                "A narrated walk through off-host BIOS verification, clean "
                "and then tampered. Watch it play, or pause and explore; "
                "Resume tour brings the camera back."
            ),
            expert="Narrated off-host BIOS verification. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: TrustMap) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
