"""The narrated tour of Dell SafeID with ControlVault — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: ten beats that
follow one fingerprint from enrolment to sign-in, then a compromised host and
the ReVault firmware flaws, pin the trace at the moments that carry the
story, and narrate each one. The frontend player owns the clock; nothing here
knows about time, IO or the web (AST-checked in ``tests/test_tour.py``, the
same rule as ``engine.py``).

The signature beat is ``the-secret-never-crosses``: the match is made inside
the chip, every lit region is on the chip's side of the link, and nothing
crosses the link while it happens. Every claim the scripts make is one the
engine, the anatomy or ``tests/test_engine.py`` already makes; each beat's
``trace_cursor`` is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``SafeIdAnatomy`` is unchanged. The peel goes from the host inwards:

    0  the host: sign-in, OS, memory, drive, and the TPM on its board
    1  the way in: the USB link and the three readers
    2  inside the chip: processor, firmware, credential store
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import SafeIdAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "the-secret-never-crosses"

_HOST = 0
_WAY_IN = 1
_CHIP = 2


def layer_map(anatomy: SafeIdAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"processor", "firmware", "securestore"}:
            layers[region.id] = _CHIP
        elif region.kind in {"link", "fingerprint", "smartcard", "nfc"}:
            layers[region.id] = _WAY_IN
        else:
            layers[region.id] = _HOST
    return layers


def build_tour(anatomy: SafeIdAnatomy) -> Tour:
    """The SafeID tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="two-sides-of-one-boundary",
            title="Two sides of one boundary",
            script=L(
                novice=(
                    "This is a map of where a fingerprint is allowed to be "
                    "inside a Dell business laptop. The left half is the "
                    "main computer: the sign-in screen, Windows, its memory "
                    "and its drive. The right half is something most "
                    "laptops do not have, a separate security chip called "
                    "ControlVault, with a processor, software and storage "
                    "of its own. The fingerprint reader and two kinds of "
                    "card reader are drawn at the far right, attached to "
                    "that chip. The thin strip down the middle is the only "
                    "connection between the halves. Dell sells this under "
                    "the name SafeID. Nothing has been enrolled yet, and "
                    "the counter this tour is about, credential bytes on "
                    "the host, reads zero."
                ),
                standard=(
                    "Dell SafeID with ControlVault, drawn around one "
                    "boundary. Left: the host, meaning the sign-in screen, "
                    "the operating system, host memory and the host drive. "
                    "Right: ControlVault, a dedicated security chip with "
                    "its own processor, firmware and storage, and the "
                    "fingerprint, smart-card and NFC readers that connect "
                    "to it. Between them: one USB link. The user has signed "
                    "in with a password and nothing biometric exists yet. "
                    "Credential bytes on the host: 0."
                ),
                expert=(
                    "Host left, ControlVault SoC and its readers right, one "
                    "USB link between. Nothing enrolled. Host credential "
                    "bytes 0."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_HOST,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="the-reader-is-wired-to-the-chip",
            title="The reader is wired to the chip",
            script=L(
                novice=(
                    "Enrolment. The user touches the reader several times. "
                    "Follow the lit blocks. The reader is on the right, and "
                    "the pictures it takes go into the chip's processor "
                    "next to it. They do not travel through Windows first, "
                    "because the reader is not connected to Windows. All "
                    "that crosses the strip towards the main computer is "
                    "'touch again' and 'that one worked'. So Windows can "
                    "show its progress animation without ever seeing the "
                    "finger. The picture is about 90 kilobytes in this "
                    "twin, a made-up but reasonable size, and every byte of "
                    "it is on the chip's side."
                ),
                standard=(
                    "Enrolment. Cisco Talos lists the fingerprint reader as "
                    "a peripheral of the ControlVault board, so each "
                    "capture goes from the sensor to the secure processor "
                    "with no stop on the host. The ledger shows a raw image "
                    "of 92,160 bytes (illustrative) in the secure "
                    "processor. What crosses the link towards the host is "
                    "status only. Credential bytes on the host: 0."
                ),
                expert=(
                    "Sensor hangs off the SoC. Raw capture lands on-chip; "
                    "host sees status only."
                ),
            ),
            camera=frame("host-os", "usb-link", "secure-processor", "fingerprint-reader"),
            region_ids=["host-os", "usb-link", "secure-processor", "fingerprint-reader"],
            layer_reveal=_WAY_IN,
            trace_cursor=2,
            duration_ms=24_000,
        ),
        TourStep(
            id="a-template-in-and-a-handle-out",
            title="A template in, a handle out",
            script=L(
                novice=(
                    "The chip turns the pictures into a template, a compact "
                    "description of the fingerprint that is good for "
                    "comparing. It saves the template in its own storage "
                    "and deletes the pictures. Then it gives Windows a "
                    "handle. Think of a cloakroom ticket: a number that "
                    "lets you ask for a coat, which is not the coat. "
                    "Windows writes the ticket down for next time. So the "
                    "main computer now holds four bytes that point at a "
                    "fingerprint, and the chip holds the fingerprint."
                ),
                standard=(
                    "The firmware builds a template and stores it as an "
                    "object in the chip's credential store, which Dell "
                    "calls a secure bank for passwords, biometric templates "
                    "and security codes. The host receives an object "
                    "handle; Talos notes handles are random numbers. The "
                    "ledger: a 1,024-byte template in the store and a "
                    "4-byte reference on the host drive, both sizes "
                    "illustrative. One template enrolled."
                ),
                expert=(
                    "Template object in the vault store; random handle to "
                    "the host. Host holds a reference."
                ),
            ),
            camera=frame("host-drive", "usb-link", "secure-processor", "secure-store"),
            region_ids=["host-drive", "usb-link", "secure-processor", "secure-store"],
            layer_reveal=_WAY_IN,
            trace_cursor=3,
            duration_ms=24_000,
        ),
        TourStep(
            id="the-key-lives-in-the-tpm",
            title="The key lives in the TPM",
            script=L(
                novice=(
                    "A fingerprint does not sign anyone in by itself. What "
                    "signs you in is a secret key, and the fingerprint only "
                    "decides whether the key may be used. Windows has that "
                    "key made and kept by a second security chip, the TPM, "
                    "lit at the bottom of the map. The TPM will use the key "
                    "when asked properly and never hands it over. Dell "
                    "calls this its other SafeID option, and it is "
                    "standard on Dell's business computers. On this laptop "
                    "the two work as a pair: one chip guards the key, the "
                    "other guards the finger that unlocks it."
                ),
                standard=(
                    "Windows Hello provisions a key pair at enrolment. "
                    "Microsoft documents that it is bound to the Trusted "
                    "Platform Module and that the private key cannot be "
                    "exported; a gesture later releases it for use. The "
                    "discrete TPM is Dell's other SafeID option, standard "
                    "on its commercial PCs, and in Dell's words relies on "
                    "the operating system to process the handshake. Here "
                    "the TPM holds the key and ControlVault holds the "
                    "template that gates it."
                ),
                expert=(
                    "Hello key pair bound to the dTPM, non-exportable. "
                    "ControlVault's match gates its use."
                ),
            ),
            camera=frame("sign-in", "host-os", "tpm"),
            region_ids=["sign-in", "host-os", "tpm"],
            layer_reveal=_WAY_IN,
            trace_cursor=4,
            duration_ms=24_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The user is about to touch the fingerprint reader to sign "
                        "in. The fresh touch has to be compared with the stored "
                        "description of their fingerprint, the template. Where do "
                        "you think the template will be at the moment the two are "
                        "compared?"
                    ),
                    standard=(
                        "The user touches the reader to sign in, and the fresh "
                        "capture has to be compared with the enrolled template. "
                        "Where is the template at the moment of the match?"
                    ),
                    expert=(
                        "Sign-in match: where is the enrolled template when "
                        "compared?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "In the PC's main memory. The chip hands the template to "
                            "Windows, and Windows does the comparing"
                        ),
                        standard=(
                            "In host memory: the chip releases it to Windows for the "
                            "comparison"
                        ),
                        expert=(
                            "Host RAM; OS matches"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "In the TPM chip. It already holds the sign-in key, so it "
                            "does the comparing as well"
                        ),
                        standard=(
                            "In the TPM, which holds the key and does the matching too"
                        ),
                        expert=(
                            "TPM matches"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "In the security chip's own credential store. The chip's "
                            "processor reads it and does the comparing there"
                        ),
                        standard=(
                            "In the chip's credential store: the secure processor "
                            "reads it and compares on the chip"
                        ),
                        expert=(
                            "ControlVault store; on-chip match"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The chip does the whole job itself. Its processor works "
                        "out the features of the fresh touch, reads the stored "
                        "template from the chip's own store, and compares the two. "
                        "All four parts that light up are on the chip's side of "
                        "the link, and nothing crosses the link during this step. "
                        "In a design where Windows does the comparing, the "
                        "template would have to be in the PC's memory at this "
                        "moment: 2,048 bytes of it, by the twin's count. Here the "
                        "count is 0."
                    ),
                    standard=(
                        "The template stays on the chip. "
                        "The secure processor extracts features from the fresh "
                        "capture, reads the enrolled template from the credential "
                        "store and compares them under the ControlVault firmware. "
                        "Four regions are lit and all four are right of the link; "
                        "the step's crossing list is empty. A reader matched by "
                        "the operating system needs the template in host memory at "
                        "this moment, 2,048 bytes by the same counting function. "
                        "Here it gives 0."
                    ),
                    expert=(
                        "Template stays in the vault: "
                        "on-chip extract and compare; link idle, no crossings. "
                        "Host credential bytes 0 against 2,048 for a host-matched "
                        "reader."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The secret never crosses",
            script=L(
                novice=(
                    "The next morning the user touches the reader to sign "
                    "in. Windows has sent its ticket across the strip with "
                    "a question: does this finger match? Now look at what "
                    "is lit. The reader, the chip's processor, the chip's "
                    "software and the chip's storage. All four are on the "
                    "right. The processor takes the new picture, fetches "
                    "yesterday's template from the store, and compares "
                    "them. The strip in the middle is dark, because nothing "
                    "is crossing it. On an ordinary laptop Windows makes "
                    "this comparison, so the template has to be unlocked "
                    "and placed in the main computer's memory, where a "
                    "malicious program could read it. Here the main "
                    "computer is only waiting for an answer. Credential "
                    "bytes on the host read zero at the one moment they "
                    "would usually have to be there."
                ),
                standard=(
                    "The match. The secure processor extracts features "
                    "from the fresh capture, reads the enrolled template "
                    "from the credential store and compares them under the "
                    "ControlVault firmware. Talos calls it a pseudo "
                    "matching-in-sensor design, adopted to avoid storing "
                    "templates on the host. Four regions are lit and all "
                    "four are right of the link; the link is dark and the "
                    "step's crossing list is empty. A reader matched by the "
                    "operating system needs the template in host memory at "
                    "this moment, and the same counting function gives "
                    "2,048 bytes for that design. Here it gives 0."
                ),
                expert=(
                    "On-chip extract and compare; link idle, no crossings. "
                    "Host credential bytes 0 against 2,048 for a "
                    "host-matched reader."
                ),
            ),
            camera=frame("usb-link", "secure-processor", "cv-firmware", "secure-store",
                         "fingerprint-reader"),
            region_ids=["fingerprint-reader", "secure-processor", "cv-firmware",
                        "secure-store"],
            layer_reveal=_CHIP,
            trace_cursor=6,
            duration_ms=34_000,
        ),
        TourStep(
            id="only-an-answer-comes-back",
            title="Only an answer comes back",
            script=L(
                novice=(
                    "The chip sends its verdict across the strip: yes, and "
                    "which ticket matched. Eight bytes. The picture of the "
                    "finger has already been deleted inside the chip. The "
                    "main computer now knows who is at the keyboard and has "
                    "seen none of the evidence. Hold on to one thought for "
                    "later. The main computer believes this answer because "
                    "it trusts the chip, so the arrangement is exactly as "
                    "honest as the chip's own software."
                ),
                standard=(
                    "The firmware returns the outcome of the identify "
                    "command: which offered handle matched. The capture is "
                    "gone and the template is back at rest. The host gains "
                    "an 8-byte result, a reference like the handle, and the "
                    "running total of credential bytes sent towards the "
                    "host is still 0. The host accepts the answer because "
                    "it trusts the firmware; whether the result is signed "
                    "is not stated in the sources read for this twin."
                ),
                expert=(
                    "Matched handle returned. No credential crossed. Trust "
                    "in the answer is trust in the firmware."
                ),
            ),
            camera=frame("host-os", "host-memory", "usb-link", "secure-processor"),
            region_ids=["host-os", "host-memory", "usb-link", "secure-processor"],
            layer_reveal=_CHIP,
            trace_cursor=7,
            duration_ms=24_000,
        ),
        # DCI-290: the other half of the match. Figures are biometrics.py's:
        # Microsoft's small-area limit (FAR under 0.002 %), the twin's assumed
        # reader class and tries, and the four-digit PIN at the same tries.
        TourStep(
            id="yes-to-the-wrong-finger",
            title="Yes to the wrong finger",
            script=L(
                novice=(
                    "The chip keeps the template safe. How often it says yes "
                    "to the wrong finger is a different question, and it is "
                    "a policy choice. No fingerprint reader is perfect. "
                    "Microsoft's rules for a small reader like this one "
                    "allow at most 2 wrong yeses in 100,000 comparisons. "
                    "Every finger a person enrols and every extra try "
                    "Windows allows is another comparison a stranger gets. "
                    "With two fingers and five tries, a stranger's chance is "
                    "about 1 in 5,000. With all ten fingers and five tries "
                    "it is about 1 in 1,000, which is twice as easy as "
                    "guessing a four-digit PIN in five goes. The twin "
                    "assumes the small reader and the five tries, because "
                    "no page read for this twin states them. "
                    "The Fingers and tries page lets you change them."
                ),
                standard=(
                    "The chip keeps the template safe. How often it says yes "
                    "to the wrong finger is a policy choice. Microsoft's "
                    "Windows Hello requirements cap a small-area sensor's "
                    "false accept rate below 0.002 % per comparison, and an "
                    "impostor is compared against every enrolled finger on "
                    "every try. Two fingers and five tries: about 1 in "
                    "5,000. Ten fingers and five tries: about 1 in 1,000, "
                    "twice the odds of a random four-digit PIN with the same "
                    "five tries (1 in 2,000). The sensor class and the tries "
                    "are the twin's assumptions; the limits are "
                    "certification ceilings, not measurements of a Dell "
                    "reader. The Fingers and tries page varies them."
                ),
                expert=(
                    "Policy, not vault: small-area FAR < 0.002 %, m fingers "
                    "x k tries. 2 x 5 about 1 in 5,000; 10 x 5 about 1 in "
                    "1,000 against 1 in 2,000 for a 4-digit PIN. Class and k "
                    "assumed."
                ),
            ),
            camera=frame("host-os", "usb-link", "secure-processor", "cv-firmware"),
            region_ids=["secure-processor", "cv-firmware", "host-os"],
            layer_reveal=_CHIP,
            trace_cursor=7,
            duration_ms=28_000,
        ),
        TourStep(
            id="malware-reads-everything-it-can",
            title="Malware reads everything it can",
            script=L(
                novice=(
                    "The user is signed in, and now things go wrong. A "
                    "malicious program takes complete control of the main "
                    "computer and reads all of it: every byte of memory and "
                    "every file on the drive. The whole left side is lit. "
                    "It finds no picture of a finger, no template and no "
                    "secret key, because none of them was ever on that "
                    "side. It finds the four-byte ticket, which is useless "
                    "to it. And it finds one thing that is not useless: the "
                    "session token, the temporary pass Windows received "
                    "after sign-in. Until that expires the thief can use "
                    "it. So the break-in is serious and it is temporary. "
                    "Nothing was taken that the user has for life."
                ),
                standard=(
                    "Malware with full host privileges reads 32 GB of "
                    "memory and a 512 GB drive, illustrative sizes and the "
                    "longest stage in the trace. The engine computes what "
                    "it finds as the credential bytes inside host regions: "
                    "0. It does find the object handle and a 2,048-byte "
                    "session token, which it can use while the token is "
                    "valid. SafeID narrows the loss to things that can be "
                    "revoked. It does not remove the loss."
                ),
                expert=(
                    "Host owned, 544 GB read. Credential bytes found 0. "
                    "Live session token exposed."
                ),
            ),
            camera=frame("sign-in", "host-os", "host-memory", "host-drive", "usb-link"),
            region_ids=["sign-in", "host-os", "host-memory", "host-drive"],
            layer_reveal=_CHIP,
            trace_cursor=9,
            duration_ms=30_000,
        ),
        TourStep(
            id="what-the-wall-does-not-promise",
            title="What the wall does not promise",
            script=L(
                novice=(
                    "The malicious program can still send the chip "
                    "commands, as any program can. On this laptop the "
                    "chip's software is up to date and nothing comes of "
                    "it. In 2025 that was not true of every Dell laptop. "
                    "Researchers at Cisco Talos found five flaws in "
                    "ControlVault's software and named them ReVault. With "
                    "them, an ordinary program could take over the chip "
                    "itself, read its keys, and install altered software "
                    "that stayed even after Windows was reinstalled. "
                    "Someone who opened the case could do the same without "
                    "signing in, and could make the reader accept any "
                    "finger. Dell released fixed versions. The counter in "
                    "this tour would have read zero through all of that, "
                    "because it counts what is on the main computer and "
                    "cannot see inside the chip. A separate chip is a "
                    "small computer, and it needs its updates."
                ),
                standard=(
                    "The honest limit. Cisco Talos's ReVault disclosure of "
                    "August 2025 covered five vulnerabilities in "
                    "ControlVault3 and ControlVault3 Plus: four in the "
                    "firmware and one in the Windows interface. A user "
                    "without administrator rights could run code inside "
                    "the chip over this link, read its key material and "
                    "install firmware that survives a Windows reinstall; "
                    "with the case open, an attacker needed no login, and "
                    "altered firmware could accept any fingerprint. Dell's "
                    "advisory DSA-2025-053 gives the fixed packages, "
                    "5.15.10.14 and 6.2.26.36 or later, and the trace "
                    "assumes them. The host counter reads 0 in every one "
                    "of those cases. It measures where the secret is, not "
                    "whether the chip is telling the truth."
                ),
                expert=(
                    "ReVault: 4 firmware CVEs plus 1 Windows API. Unpriv "
                    "SoC code exec, key leak, implant, any-finger accept. "
                    "Fixed per DSA-2025-053. Host counter cannot see it."
                ),
            ),
            camera=frame("host-os", "usb-link", "cv-firmware", "secure-processor"),
            region_ids=["host-os", "usb-link", "cv-firmware", "secure-processor"],
            layer_reveal=_CHIP,
            trace_cursor=10,
            duration_ms=34_000,
        ),
        TourStep(
            id="what-was-taken-and-what-was-not",
            title="What was taken, and what was not",
            script=L(
                novice=(
                    "The whole map again, and the bill. The main computer "
                    "has to be wiped and rebuilt, and the stolen session "
                    "token has to be cancelled, which is routine. The "
                    "template is still in the security chip and the secret "
                    "key is still in the TPM, so the user does not have to "
                    "enrol again and does not need a new finger. A staff "
                    "badge read by the card slot or the tap reader would "
                    "have been behind the same wall. Credential bytes on "
                    "the host read zero at every step. Three things to "
                    "remember: keep the chip's software updated, switch on "
                    "the case-opened alarm, and treat being signed in as "
                    "something a thief can borrow."
                ),
                standard=(
                    "The account. Revoke the session token and rebuild the "
                    "host. The template is still in the credential store "
                    "and the Hello private key still in the TPM, so "
                    "nothing has to be re-enrolled. The smart-card and NFC "
                    "readers share the same boundary. Credential bytes on "
                    "the host: 0 on all twelve steps, with 0 credential "
                    "bytes ever sent towards the host. The maintenance "
                    "that keeps it true is Talos's list: current "
                    "ControlVault firmware, chassis intrusion detection, "
                    "and ControlVault disabled where no reader is used."
                ),
                expert=(
                    "Revoke token, reimage. Template and key intact "
                    "off-host. 0 host credential bytes, 12 of 12 steps. "
                    "Keep the SoC patched."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_HOST,
            trace_cursor=11,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="safeid-tour",
        title="One fingerprint, enrolled and used",
        intro=L(
            novice=(
                "A guided walk through what happens to a fingerprint inside "
                "this laptop, from the first touch to a break-in, narrated "
                "beat by beat. Sit back and watch, or pause and click "
                "anything to look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through one enrolment, one sign-in and one "
                "compromised host. Watch it play, or pause and explore; "
                "Resume tour brings the camera back."
            ),
            expert="Narrated enrol, match, compromise. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: SafeIdAnatomy) -> TourResponse:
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
