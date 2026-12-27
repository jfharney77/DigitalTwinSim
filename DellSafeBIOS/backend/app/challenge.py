"""Three ways an off-host check could ask for a measurement (TI-089).

``engine.off_host_check`` compares two strings, so it passes whoever sends the
right one. The off-host decision says where the verdict is reached; it does not
say the number was freshly taken from the image. This module runs that gap as a
generic design comparison. It is a threat model: the attacker's abilities are
assumed, no exploit is known or claimed, and none of the three designs is
claimed to be what Dell SafeBIOS does. Dell documents some protection around
the result (see ``UNCONFIRMED``), so the default and offline traces are left as
they were and no scenario plays this against the product.

* ``none``: the cloud accepts any value equal to the reference.
* ``nonce``: the answer is a hash over a fresh challenge plus the image.
* ``rooted``: hardware below the operating system measures the image and signs
  the challenge and the measurement with a key the operating system never
  holds. A keyed hash stands in for the signature.

The attacker has administrator rights and has altered the firmware with the
modelled 54 bytes. Every row is computed by running the comparison. The
challenges are fixed strings so the module stays deterministic; a real design
would draw a new one each time. Same purity rule as the engine.
"""

from __future__ import annotations

import hashlib
import hmac

from .engine import (
    BLOCKS,
    DECIDER,
    REFERENCE,
    differing_bytes,
    measure,
    off_host_check,
    released_image,
    tampered_image,
    verdicts_decided_on_host,
)
from .leveling import L
from .models import ChallengeAnswer, ChallengeDesign, ChallengeOutcome, ChallengeSource

CHALLENGES = ("none", "nonce", "rooted")
SAVED_HASH = "saved-hash"
CLEAN_COPY = "clean-copy"

#: The challenge from an earlier check, which an attacker could have recorded,
#: and the one asked now.
EARLIER_NONCE = hashlib.sha512(b"earlier check").digest()[:32]
FRESH_NONCE = hashlib.sha512(b"this check").digest()[:32]
#: The modelled hardware key. Nothing above the hardware holds it.
_DEVICE_KEY = hashlib.sha512(b"modelled device key").digest()

#: The regions the assumed attacker reaches, for the map.
REACH_REGION_IDS = ["windows", "dtd-agent", "bios-image"]


def measure_with_nonce(nonce: bytes, image: dict[str, bytes]) -> str:
    """A SHA-512 over the challenge and then the image's blocks."""
    digest = hashlib.sha512(nonce)
    for name, _ in BLOCKS:
        digest.update(image[name])
    return digest.hexdigest()


def _sign(nonce: bytes, measured: str) -> str:
    return hmac.new(_DEVICE_KEY, nonce + measured.encode(), hashlib.sha512).hexdigest()


def hardware_report(nonce: bytes, image: dict[str, bytes]) -> tuple[bytes, str, str]:
    """(challenge, measurement, signature) from hardware below the OS, which
    reads the image that is really in flash."""
    measured = measure(image)
    return nonce, measured, _sign(nonce, measured)


def cloud_verdict_none(answer: str) -> str:
    return off_host_check(answer, REFERENCE)[0]


def cloud_verdict_nonce(answer: str, nonce: bytes) -> str:
    return off_host_check(answer, measure_with_nonce(nonce, released_image()))[0]


def cloud_verdict_rooted(report: tuple[bytes, str, str], nonce: bytes) -> str:
    said, measured, signature = report
    if said != nonce or not hmac.compare_digest(signature, _sign(said, measured)):
        return "fail"
    return off_host_check(measured, REFERENCE)[0]


def _outcome(attacker: str, name: str, sent: str, verdict: str, why: str) -> ChallengeOutcome:
    altered = differing_bytes(tampered_image())
    return ChallengeOutcome(
        attacker=attacker,
        attacker_name=name,
        sent_digest=sent[:12],
        verdict=verdict,
        differing_bytes=altered,
        false_passes=int(verdict == "pass" and altered > 0),
        verdicts_decided_on_host=verdicts_decided_on_host([DECIDER]),
        why=why,
    )


_SAVED = L(
    standard="Replays a value saved from a clean check",
    novice="Sends again an answer it saved while the laptop was still clean",
    expert="Replay of a saved value",
)
_CLEAN = L(
    standard="Kept a clean copy of the image and computes what is asked",
    novice="Kept a copy of the original startup program and does the sum on that",
    expert="Computes over a retained clean image",
)


def _none() -> ChallengeDesign:
    saved = measure(released_image())  # what the agent sent on the clean check
    outcomes = [
        _outcome(
            SAVED_HASH, _SAVED, saved, cloud_verdict_none(saved),
            L(
                standard=(
                    "The value equals the reference, so the check passes. The "
                    "verdict was reached off the device, about an image nobody "
                    "measured. An attacker holding a clean copy would send the "
                    "same value."
                ),
                novice=(
                    "The number matches Dell's, so the answer is pass. Dell's "
                    "side made the decision, but about an old number: nobody "
                    "looked at the changed startup program."
                ),
                expert="Saved digest equals reference: pass, off-host, unmeasured image.",
            ),
        )
    ]
    return ChallengeDesign(
        id="none",
        name=L(standard="No challenge", novice="No fresh question", expert="Bare digest"),
        summary=L(
            standard="The cloud asks for the image's hash and accepts it.",
            novice="Dell's side asks for the fingerprint and takes whatever arrives.",
            expert="Verifier accepts a bare digest.",
        ),
        outcomes=outcomes,
        false_passes=sum(o.false_passes for o in outcomes),
    )


def _nonce() -> ChallengeDesign:
    stale = measure_with_nonce(EARLIER_NONCE, released_image())
    computed = measure_with_nonce(FRESH_NONCE, released_image())
    outcomes = [
        _outcome(
            SAVED_HASH, _SAVED, stale, cloud_verdict_nonce(stale, FRESH_NONCE),
            L(
                standard=(
                    "The saved value answers an earlier challenge and does not "
                    "match this one."
                ),
                novice=(
                    "The question has changed since the answer was saved, so "
                    "the old answer is wrong."
                ),
                expert="Stale response: mismatch.",
            ),
        ),
        _outcome(
            CLEAN_COPY, _CLEAN, computed, cloud_verdict_nonce(computed, FRESH_NONCE),
            L(
                standard=(
                    "Software that holds a clean copy can answer any challenge "
                    "correctly. A fresh question proves the answer is new, not "
                    "that it came from the image in the chip."
                ),
                novice=(
                    "The attacker has the original program, so it can work out "
                    "the right answer to any new question while the chip holds "
                    "the changed one."
                ),
                expert="Freshness without provenance: pass.",
            ),
        ),
    ]
    return ChallengeDesign(
        id="nonce",
        name=L(standard="Fresh challenge", novice="A new question each time", expert="Nonce"),
        summary=L(
            standard=(
                "The cloud sends a new random value, and the answer must be a "
                "hash over that value and the image."
            ),
            novice=(
                "Dell's side sends a new random number, and the fingerprint has "
                "to be worked out from that number and the program together."
            ),
            expert="Answer = H(nonce || image).",
        ),
        outcomes=outcomes,
        false_passes=sum(o.false_passes for o in outcomes),
    )


def _rooted() -> ChallengeDesign:
    replayed = hardware_report(EARLIER_NONCE, released_image())
    forged = (FRESH_NONCE, measure(released_image()), "no key")
    outcomes = [
        _outcome(
            SAVED_HASH, _SAVED, replayed[1], cloud_verdict_rooted(replayed, FRESH_NONCE),
            L(
                standard=(
                    "The saved report is properly signed but carries the "
                    "earlier challenge."
                ),
                novice=(
                    "The old report is genuine, but it answers last time's "
                    "question, so it is refused."
                ),
                expert="Old challenge in a validly signed report: refused.",
            ),
        ),
        _outcome(
            CLEAN_COPY, _CLEAN, forged[1], cloud_verdict_rooted(forged, FRESH_NONCE),
            L(
                standard=(
                    "The agent can compute the right number but cannot sign it, "
                    "because the key never reaches the operating system. If it "
                    "passes the hardware's own report through instead, that "
                    "report measures the altered image."
                ),
                novice=(
                    "The attacker can work out the right number but cannot put "
                    "the chip's seal on it. If it forwards the chip's own "
                    "report, that report shows the changed program."
                ),
                expert="No signing key; the honest report mismatches.",
            ),
        ),
    ]
    return ChallengeDesign(
        id="rooted",
        name=L(standard="Measured below the OS", novice="The chip does the measuring", expert="Hardware-rooted"),
        summary=L(
            standard=(
                "Hardware below the operating system measures the image and "
                "signs the challenge with the result. The agent only carries "
                "the report. This is a design option, not a claim about SafeBIOS."
            ),
            novice=(
                "A part of the machine that Windows cannot reach reads the "
                "program, and seals its report. Trusted Device would only "
                "deliver it. This is an idea for comparison, not something Dell "
                "says SafeBIOS does."
            ),
            expert="Signed hardware quote over nonce. Design option, not a SafeBIOS claim.",
        ),
        outcomes=outcomes,
        false_passes=sum(o.false_passes for o in outcomes),
    )


#: What was read on 2026-12-12, and how.
UNCONFIRMED = [
    ChallengeSource(
        text=L(
            standard=(
                "Dell's support article lists return code 2, \"The verification "
                "result is tampered.\" So some check on the result exists. The "
                "article does not say what is checked or how."
            ),
            novice=(
                "Dell says the tool can report that a result has been tampered "
                "with, so there is some protection. Dell's article does not say "
                "how it works."
            ),
            expert="KB 000130811: return code 2, result tampered. Mechanism unstated.",
        ),
        how_read="opened",
        url="https://www.dell.com/support/kbdoc/en-us/000130811/how-to-run-bios-verification-using-dell-trusted-device",
    ),
    ChallengeSource(
        text=L(
            standard=(
                "A search excerpt of Dell's administrator guide says the BIOS "
                "verification command line accepts a nonce, a one-time value. "
                "The page would not open, and the excerpt does not say how the "
                "nonce is used."
            ),
            novice=(
                "A search result suggests Dell's tool can be given a one-time "
                "number. The page itself could not be opened, so this is not "
                "confirmed, and what the number protects is not stated."
            ),
            expert="Guide excerpt (unopened): -noncestring / -noncefile options. Binding unstated.",
        ),
        how_read="search-excerpt",
        url="https://www.dell.com/support/manuals/en-us/trusted-device/trusted_device/run-the-bios-verification-agent?guid=guid-f748e448-123c-4812-b1a7-9a9366ed0225&lang=en-us",
    ),
    ChallengeSource(
        text=L(
            standard=(
                "Dell's April 2024 BIOS security white paper says the check is "
                "run by an application in the operating system against "
                "references held off the host. The text extracted from it "
                "mentions neither a nonce nor replay."
            ),
            novice=(
                "Dell's longer paper on this says a program in Windows does the "
                "check. The words for a one-time number or a replayed answer do "
                "not appear in the text we could read."
            ),
            expert="White paper (April 2024): in-OS app, off-host references; no nonce or replay in extracted text.",
        ),
        how_read="opened",
        url="https://media.bitpipe.com/io_33x/io_331787/item_2920129/dell-trusted-device-below-the-os-whitepaper.pdf",
    ),
]


def compare_challenges(challenge: str | None = None) -> ChallengeAnswer:
    """The comparison for one design, or all three; KeyError if unknown."""
    builders = {"none": _none, "nonce": _nonce, "rooted": _rooted}
    wanted = CHALLENGES if challenge is None else (challenge,)
    return ChallengeAnswer(
        title=L(
            standard="What the twin cannot confirm",
            novice="What this model cannot tell you",
            expert="Unconfirmed: freshness",
        ),
        assumption=L(
            standard=(
                "Assume an attacker with administrator rights who has changed "
                "54 bytes of the firmware and can answer in the agent's place. "
                "Deciding off the host does not by itself show that the number "
                "being judged was just taken from the chip. This is a threat "
                "model of three designs. No exploit is known or claimed, and "
                "none of the three is claimed to be how SafeBIOS works."
            ),
            novice=(
                "Imagine an attacker who controls Windows, has changed the "
                "startup program, and can send Dell whatever it likes in place "
                "of Trusted Device. Dell deciding does not prove the number it "
                "judged is new. This is a what-if about three possible designs. "
                "Nobody is known to have done this, and we do not know which "
                "design Dell's product is closest to."
            ),
            expert=(
                "Assumed: admin attacker, 54 altered bytes, controls the "
                "agent's reply. Generic design comparison; no known exploit, no "
                "claim about SafeBIOS internals."
            ),
        ),
        designs=[builders[c]() for c in wanted],
        sources=UNCONFIRMED,
        reach_region_ids=REACH_REGION_IDS,
    )
