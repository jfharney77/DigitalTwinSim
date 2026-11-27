"""Pure verification engine for the Dell SafeBIOS twin.

``simulate()`` returns the deterministic trace of two off-host BIOS checks
with a firmware alteration between them. Same purity rule as every other
twin in this repo: no FastAPI, no IO, no timers, no randomness. The frontend
owns the playback clock; each ``VerifyState`` is plain data. ``cycle_cost``
marks the long stage, the wait between the alteration and the next scheduled
check, so the UI dwells on it.

The numbers in the trace are computed from a small model, not typed in:

* The BIOS image is a handful of named blocks of bytes. ``measure`` takes a
  real SHA-512 over them (``hashlib`` is arithmetic, not IO).
* The reference is the measurement of the released image. In the model, as in
  the product, the device never holds it.
* ``off_host_check`` is the comparison. It is the only function that returns
  a verdict.
* ``self_report`` runs the image's own status block. An image whose status
  block has been patched reports whatever the patch wants, which is healthy.
* The hero counter, ``verdicts_decided_on_host``, counts verdicts whose
  decider is a region on the device. It exists to be zero.

This is the repo's second adversarial twin, after DellCyberDetect. The
invariant that matters holds because something is being fooled: at the
``selfreport`` step the alteration is demonstrably present and the machine's
own report is green.

What is sourced and what is not: Dell documents that the Trusted Device agent
measures the BIOS, that the known-good measurements are in Dell's cloud, that
verification runs every 24 hours by default, that a failed check triggers an
image capture from memory, and where results are written. The attack (an
implant that also patches the status code), the image model, every byte
count and every timing here are this twin's illustration. Dell does not
publish how the agent reads the image, and a real implant able to intercept
that read is outside what this model shows.
"""

from __future__ import annotations

import hashlib

from .leveling import L
from .models import VerifyState

#: The modelled BIOS image: named blocks and their sizes in bytes. The names
#: and sizes are illustrative; a real image is tens of megabytes.
BLOCKS: tuple[tuple[str, int], ...] = (
    ("boot-block", 64),
    ("dxe-core", 256),
    ("setup", 128),
    ("status-reporter", 32),
    ("update-handler", 64),
)

#: Bytes the modelled attack rewrites: an implant in the core, and a patch to
#: the block that reports the firmware's own health.
IMPLANT_BYTES = 48
REPORTER_PATCH_BYTES = 6

#: Dell's documented default interval between BIOS verifications.
CHECK_INTERVAL_MINUTES = 24 * 60
#: Dell's support article: a security assessment runs this long after
#: Windows starts.
FIRST_CHECK_MINUTES = 15

#: Return codes Dell documents for BIOS verification (versions through 6.0).
CODE_PASS = 0
CODE_FAIL = 1
CODE_NETWORK_ERROR = 13

#: Region ids on the device. ``tests/test_engine.py`` checks this against the
#: map's geometry: these are exactly the regions left of the device's edge.
DEVICE_SIDE = frozenset(
    {
        "windows", "dtd-agent", "event-log", "image-capture",
        "bios-image", "self-check", "me-firmware",
    }
)
#: The region that decides.
DECIDER = "verifier"


def released_image() -> dict[str, bytes]:
    """The image as Dell released it: deterministic bytes per block."""
    image: dict[str, bytes] = {}
    for index, (name, size) in enumerate(BLOCKS):
        image[name] = bytes(
            (index * 37 + offset * 11 + len(name)) % 256 for offset in range(size)
        )
    return image


def _flip(block: bytes, count: int) -> bytes:
    """Rewrite the first ``count`` bytes so that each one really differs."""
    return bytes(b ^ 0xFF for b in block[:count]) + block[count:]


def tampered_image() -> dict[str, bytes]:
    """The released image with an implant written into the core and the
    status block patched so that it no longer tells the truth."""
    image = released_image()
    image["dxe-core"] = _flip(image["dxe-core"], IMPLANT_BYTES)
    image["status-reporter"] = _flip(image["status-reporter"], REPORTER_PATCH_BYTES)
    return image


def measure(image: dict[str, bytes]) -> str:
    """A SHA-512 over the image's blocks, in their fixed order."""
    digest = hashlib.sha512()
    for name, _ in BLOCKS:
        digest.update(image[name])
    return digest.hexdigest()


#: The known-good measurement. Held off the device.
REFERENCE = measure(released_image())


def differing_bytes(image: dict[str, bytes]) -> int:
    """Ground truth: how many bytes differ from the released image."""
    good = released_image()
    return sum(
        1
        for name, _ in BLOCKS
        for a, b in zip(image[name], good[name])
        if a != b
    )


def self_report(image: dict[str, bytes]) -> str:
    """What the firmware says about itself.

    The answer is produced by code inside the image. If that code is
    untouched it tells the truth. If it has been patched it says healthy,
    because that is what whoever patched it wants said."""
    if image["status-reporter"] == released_image()["status-reporter"]:
        return "healthy" if differing_bytes(image) == 0 else "unhealthy"
    return "healthy"


def off_host_check(
    measured: str, reference: str, online: bool = True
) -> tuple[str, int]:
    """The comparison, as run off the device: (verdict, return code).

    No connection means no verdict. It never means a pass."""
    if not online:
        return "none", CODE_NETWORK_ERROR
    if measured == reference:
        return "pass", CODE_PASS
    return "fail", CODE_FAIL


def verdicts_decided_on_host(deciders: list[str]) -> int:
    """The hero counter: verdicts decided by a region on the device."""
    return sum(1 for decider in deciders if decider in DEVICE_SIDE)


def _short(digest: str) -> str:
    return digest[:12]


def simulate() -> list[VerifyState]:
    """Two checks and the alteration between them, as pure data."""
    states: list[VerifyState] = []
    # The running facts the states are computed from.
    image = released_image()
    measured = ""
    verdict, code = "none", None
    verdict_at: int | None = None
    deciders: list[str] = []
    sent = 0
    captured = 0
    alerts = 0
    tampered_at: int | None = None
    detected_at: int | None = None

    def emit(*, phase, label, description, active, elapsed, cycle_cost=1):
        undetected = 0
        if tampered_at is not None:
            end = detected_at if detected_at is not None else elapsed
            undetected = end - tampered_at
        states.append(
            VerifyState(
                step=len(states),
                phase=phase,
                label=label,
                description=description,
                active_regions=active,
                tampered_bytes=differing_bytes(image),
                local_self_report=self_report(image),
                measured_digest=_short(measured),
                reference_digest=_short(REFERENCE),
                off_host_verdict=verdict,
                verdict_decided_by=deciders[-1] if deciders else None,
                result_code=code,
                verdict_age_minutes=0 if verdict_at is None else elapsed - verdict_at,
                measurements_sent=sent,
                verdicts_issued=len(deciders),
                verdicts_decided_on_host=verdicts_decided_on_host(deciders),
                images_captured=captured,
                console_alerts=alerts,
                undetected_tamper_minutes=undetected,
                elapsed_minutes=elapsed,
                cycle_cost=cycle_cost,
            )
        )

    emit(
        phase="idle",
        label="A managed PC, nothing checked yet",
        description=L(
            novice=(
                "This is one business laptop, drawn as a diagram. The left "
                "half is the laptop. Its top two rows are Windows and the "
                "programs running in it. Its bottom row is the firmware: "
                "the startup program stored on a chip, which runs before "
                "Windows and underneath it. The right half is not in the "
                "laptop at all. It is Dell's records, Dell's checking "
                "service, and the screen where the company's IT staff watch "
                "their machines. The tall strip in the middle is the edge of "
                "the laptop. One program is lit: Trusted Device, a free Dell "
                "program the IT staff installed. It has not checked "
                "anything yet, so every counter reads zero."
            ),
            plain=(
                "One Dell commercial laptop, with the Trusted Device "
                "application installed and running as a Windows service. "
                "The device is the left half of the map: the operating "
                "system and the agent on top, the firmware (the BIOS image, "
                "its own checks, the management-engine firmware) underneath. "
                "The right half is off the device: the known-good "
                "measurements Dell keeps, the comparison Dell's cloud runs, "
                "and the company's fleet console. Nothing has been measured "
                "and no verdict exists."
            ),
            standard=(
                "One Dell commercial PC with the Trusted Device agent "
                "installed. The map is the decision, not the hardware. On "
                "the left is the device, split by the line the product's "
                "vocabulary is built on: the operating-system layer above, "
                "and below the OS the BIOS image, the firmware's own checks "
                "and the Intel ME firmware. On the right, past the strip "
                "that marks the device's edge, are the known-good "
                "measurements in Dell's cloud, the comparison that uses "
                "them, and the customer's fleet console. No measurement has "
                "been taken. The firmware's own report reads healthy, and "
                "at this point that happens to be true: zero bytes of the "
                "modelled image differ from what Dell released."
            ),
            technical=(
                "Dell commercial PC, DTD agent running as a service. Map: "
                "device (OS layer over firmware layer), device edge, "
                "off-host reference, verifier, console. No measurement, no "
                "verdict. tamperedBytes 0; localSelfReport healthy, and "
                "correct."
            ),
            expert="Agent installed, nothing measured. Image clean, self-report healthy, no verdict.",
        ),
        active=["windows", "dtd-agent"],
        elapsed=0,
    )

    measured = measure(image)
    emit(
        phase="measure",
        label="The agent measures the BIOS image",
        description=L(
            novice=(
                "About a quarter of an hour after Windows starts, Trusted "
                "Device does its first job. It reads the startup program "
                "off its chip and works out a fingerprint of it. A "
                "fingerprint here means a long number calculated from every "
                "byte of the program, in such a way that changing even one "
                "byte gives a completely different number. The counter "
                "shows the first twelve digits. Notice that the program "
                "taking the fingerprint is running on the laptop, in "
                "Windows, on top of the very thing it is fingerprinting. "
                "That matters later. It also fingerprints a second piece of "
                "low-level software, the management engine."
            ),
            plain=(
                "Dell says a security assessment runs 15 minutes after "
                "Windows starts. The agent reads the BIOS image and hashes "
                "it: it computes a fixed-length digest that changes "
                "completely if any byte of the image changes. On supported "
                "platforms since version 7.2 the hash is SHA-512. The trace "
                "shows the first twelve hex digits. The agent measures the "
                "Intel ME firmware the same way. The measuring is done on "
                "the device, by software running in Windows."
            ),
            standard=(
                "Fifteen minutes after Windows starts (the delay Dell's "
                "support article gives for a security assessment), the "
                "agent measures the BIOS image: it reads the image and "
                "computes a cryptographic hash over it. Dell says Trusted "
                "Device has used SHA-512 on supported platforms since "
                "version 7.2 and markets it as quantum-resistant. In this "
                "twin the digest is a real SHA-512 over a small modelled "
                "image, and the counter shows its first twelve hex digits. "
                "The Intel ME firmware is measured alongside. Be clear "
                "about where this happens. The measurement is taken on the "
                "host, by an agent in the operating system, above the "
                "firmware it is reading. Off-host describes where the "
                "reference is kept and where the comparison runs."
            ),
            technical=(
                "t+15 min (Dell: assessment 15 min after Windows start). "
                "Agent reads and hashes the BIOS image; SHA-512 on "
                "supported platforms since DTD 7.2. measuredDigest is a "
                "real SHA-512 of the modelled image, truncated. ME firmware "
                "measured too. Measurement is in-OS, on-host."
            ),
            expert="Agent hashes the BIOS image (SHA-512) and ME firmware, in-OS.",
        ),
        active=["dtd-agent", "bios-image", "me-firmware"],
        elapsed=FIRST_CHECK_MINUTES,
    )

    sent += 1
    emit(
        phase="send",
        label="The measurement leaves the device",
        description=L(
            novice=(
                "The fingerprint is sent to Dell over the internet. It "
                "crosses the tall strip in the middle of the map, which is "
                "the edge of the laptop. The connection is encrypted, and "
                "the program is fussy about who it talks to: it will only "
                "accept the exact security certificate it was built to "
                "expect from Dell. That stops someone in between from "
                "pretending to be Dell and answering 'pass'. It also means "
                "a company whose network inspects encrypted traffic has to "
                "make an exception for this program. The startup program "
                "itself is not sent, only its fingerprint. If the laptop has "
                "no connection, the check simply cannot finish."
            ),
            plain=(
                "The agent sends the measurement to Dell's cloud over HTTPS "
                "on port 443. It uses certificate pinning, meaning it only "
                "trusts a certificate built into the application, so an "
                "intercepting proxy cannot stand in for Dell. Networks that "
                "inspect TLS traffic have to exempt the agent. What crosses "
                "the device's edge is the measurement. With no connection "
                "Dell documents a network error, code 13, and no verdict."
            ),
            standard=(
                "The measurement crosses the device's edge. The agent "
                "connects to Dell's cloud over HTTPS on port 443, to hosts "
                "listed in Dell's guide, and pins the server certificate: "
                "it accepts only a certificate it already carries. The "
                "pinning is why TLS-inspecting proxies and traffic shapers "
                "must exempt the agent, a real deployment cost Dell "
                "documents. The measurementsSent counter goes to 1 and no "
                "verdict exists yet. The order is the point of the design: "
                "the device contributes a measurement and then waits. If "
                "the connection fails, Dell's documented result is a "
                "network error (code 13), which is the absence of a verdict "
                "and not a pass."
            ),
            technical=(
                "Measurement sent over HTTPS 443, certificate pinned (TLS "
                "inspection must exempt the agent). measurementsSent 1, "
                "verdictsIssued 0. Offline yields code 13 and no verdict."
            ),
            expert="Digest sent over pinned HTTPS 443. No verdict yet; offline would be code 13.",
        ),
        active=["dtd-agent", "device-edge"],
        elapsed=FIRST_CHECK_MINUTES + 1,
    )

    verdict, code = off_host_check(measured, REFERENCE)
    deciders.append(DECIDER)
    verdict_at = FIRST_CHECK_MINUTES + 2
    emit(
        phase="compare",
        label="Dell's cloud compares it with the known-good measurement",
        description=L(
            novice=(
                "Now the right-hand side of the map lights up, and nothing "
                "on the laptop does. Dell wrote this startup program, so "
                "Dell knows what its fingerprint should be, and keeps that "
                "number on its own servers. Dell's service puts the two "
                "numbers side by side: the one the laptop just sent, and "
                "the one on record. They are the same, digit for digit. "
                "That is a pass. The important thing is where this "
                "happened. The laptop supplied a number. It did not see the "
                "correct answer, and it did not make the decision. The "
                "counter for decisions made on the laptop reads zero."
            ),
            plain=(
                "Dell's cloud holds a known-good measurement for each BIOS "
                "it has released. The service compares the measurement the "
                "device sent with the one on record. They match, so the "
                "verdict is a pass. Only regions off the device are lit: "
                "the reference and the comparison. The device never holds "
                "the reference and takes no part in the decision. Verdicts "
                "issued: 1. Verdicts decided on the host: 0."
            ),
            standard=(
                "The comparison runs in Dell's cloud. Dell builds every "
                "BIOS release, so it can hold a known-good measurement for "
                "each, and the service checks the device's measurement "
                "against it. The first twelve digits shown in the two "
                "counters are identical, the full digests are equal, and "
                "the verdict is a pass. Only off-host regions are lit. "
                "This is what Dell means by off-host: its brief describes "
                "'doing the validation outside the device (off-host) "
                "instead of relying only on local copies'. A reference "
                "stored on the "
                "machine could be rewritten by whoever rewrote the "
                "firmware; this one cannot be reached from the device. "
                "verdictsIssued is 1, and verdictsDecidedOnHost, counted "
                "from where each verdict was decided, is 0."
            ),
            technical=(
                "Off-host: measured digest == stored known-good digest, "
                "verdict pass (code 0). Only reference and verifier lit. "
                "verdictsIssued 1, verdictDecidedBy verifier, "
                "verdictsDecidedOnHost 0."
            ),
            expert="Cloud compares digest with known-good: equal, pass. Decided off-host.",
        ),
        active=["known-good", "verifier"],
        elapsed=FIRST_CHECK_MINUTES + 2,
    )

    emit(
        phase="verdict",
        label="A pass comes back and is written down",
        description=L(
            novice=(
                "The answer travels back across the edge of the laptop. "
                "Trusted Device writes it down in several places: in the "
                "Windows settings store called the registry, in the Windows "
                "event log, which is a running diary of what has happened on "
                "the machine, and on its own dashboard. The company's "
                "management tools read it from there, so this laptop shows "
                "as healthy on the IT staff's screen. Nobody is alerted, "
                "because nothing is wrong. By default the same check will "
                "run again in 24 hours. Keep that figure in mind. Until "
                "then, this pass is the last thing anyone knows."
            ),
            plain=(
                "The verdict returns to the device and the agent records "
                "it. Dell's guide lists the registry, the Windows event "
                "log, the application's logs and its dashboard; older "
                "versions also set a command-line return code, 0 for a "
                "pass. Fleet tools read the result from the device. No "
                "alert is raised for a pass. By default the next "
                "verification is 24 hours away."
            ),
            standard=(
                "The pass comes back across the device's edge and the "
                "agent writes it where Dell's guide says results go: the "
                "registry, the Windows event log, the Trusted Device logs "
                "and dashboard. For versions through 6.0 Dell also "
                "documents command-line return codes, 0 for a passed image "
                "and 1 for a failed one, and the trace carries that code. "
                "Intune or a SIEM picks the result up from the device. A "
                "pass raises no alert, so consoleAlerts stays 0. The check "
                "took about three minutes in this illustrative timeline "
                "and will not run again for 24 hours, Dell's default "
                "interval. From here on the pass is a statement about the "
                "past, and the verdict-age counter starts to climb."
            ),
            technical=(
                "Verdict pass returned and recorded: registry, event log, "
                "DTD logs and dashboard; resultCode 0 (Dell's documented "
                "code through v6.0). consoleAlerts 0. Next check in 24 h "
                "(default). The verdict now ages."
            ),
            expert="Pass recorded (registry, event log), code 0. No alert. Next check in 24 h.",
        ),
        active=["verifier", "device-edge", "dtd-agent", "event-log"],
        elapsed=FIRST_CHECK_MINUTES + 3,
    )

    image = tampered_image()
    tampered_at = 400
    emit(
        phase="tamper",
        label="The firmware is altered",
        description=L(
            novice=(
                "Some hours later, an attacker changes the startup program. "
                "How they got in is not the subject here; assume they found "
                "a way. They write two things onto the chip. One is their "
                "own hidden code, placed where it will run every time the "
                "laptop starts, before Windows and beneath any antivirus. "
                "The other is a small change to the part of the startup "
                "program that reports on its own health, so that it will "
                "always say everything is fine. In this simulation that is "
                "54 changed bytes out of 544, and the counter shows them. "
                "(The sizes are made up to keep the model small; a real "
                "startup program is millions of bytes.) Nothing on the "
                "screen changes. Only the bottom-left block is lit."
            ),
            plain=(
                "At about hour seven, the modelled attacker rewrites part "
                "of the BIOS image. How the attacker gained the ability to "
                "write to flash is outside this trace; Dell's on-device "
                "protections exist to prevent it, and the trace assumes "
                "they were got past. Two changes are made: an implant in "
                "the core of the image, and a patch to the code that "
                "reports the firmware's health. The ground-truth counter "
                "shows 54 bytes now differ from Dell's release (an "
                "illustrative model). Nothing on the device announces it."
            ),
            standard=(
                "About seven hours in, the modelled attacker alters the "
                "BIOS image. The trace does not say how write access to "
                "the flash was obtained. Signed updates, verified boot and "
                "flash-write protections exist to stop exactly this, and "
                "they usually do; the twin starts from the case where they "
                "did not, because that is the case off-host verification "
                "is for. The alteration has two parts: an implant written "
                "into the image's core, and a patch to the block that "
                "produces the firmware's own status. tamperedBytes, the "
                "ground truth computed by comparing the modelled image "
                "with the released one, goes from 0 to 54. Every other "
                "counter is unchanged, and the verdict on record is still "
                "the pass from this morning. The attack, the block layout "
                "and the byte counts are this twin's illustration, not a "
                "documented incident."
            ),
            technical=(
                "t+400 min: modelled attacker writes an implant (48 bytes, "
                "core) and patches the status block (6 bytes). "
                "tamperedBytes 0 to 54, computed against the released "
                "image. How flash write access was gained is out of scope. "
                "Recorded verdict still pass. Attack and sizes "
                "illustrative."
            ),
            expert="Image altered: implant plus patched status block, 54 bytes. Recorded verdict still pass.",
        ),
        active=["bios-image"],
        elapsed=tampered_at,
    )

    emit(
        phase="selfreport",
        label="The machine reports itself healthy",
        description=L(
            novice=(
                "This is the step the whole simulation is built around, "
                "and the playback stays on it longer than any other. Look "
                "at the counters. One says 54 bytes of the startup program "
                "have been changed. That is the truth, and nobody in the "
                "story can see it. The next says the laptop's own health "
                "report reads 'healthy'. Of course it does: the report is "
                "written by the startup program, and the attacker changed "
                "the part that writes it. Asking altered software whether "
                "it has been altered is like asking a forged banknote "
                "whether it is genuine. The third says the last check by "
                "Dell was a pass. That is true as well, but it is from this "
                "morning, before the change. So for the rest of the day "
                "every sign available says the laptop is fine, and every "
                "sign is wrong. The person using it notices nothing. This "
                "lasts until the next daily check, most of a day away."
            ),
            plain=(
                "The longest stage in the trace. The firmware's own status "
                "reads healthy, because the code that produces the status "
                "was patched along with everything else. The last off-host "
                "verdict on record is a pass, and it is hours old. Both "
                "signs are green and both are wrong: 54 bytes of the image "
                "differ from Dell's release. Nothing on the device can "
                "settle the question, since anything on the device runs on "
                "top of the altered firmware. The gap stays open until the "
                "next scheduled verification, up to 24 hours after the "
                "last one by default."
            ),
            standard=(
                "The stage the twin dwells on. Three counters describe it. "
                "tamperedBytes is 54: the alteration is present. "
                "localSelfReport is healthy: the modelled image's own "
                "status code was run, and since it is part of what was "
                "patched it answers as the attacker wants. offHostVerdict "
                "is pass, and its age is climbing: it describes the image "
                "as it was this morning. So the two green signs are a "
                "report written by the thing under suspicion and a correct "
                "answer to an earlier question. This is why a self-check "
                "cannot be the last word, and it is the same shape as the "
                "blind step in the DellCyberDetect twin, where metadata "
                "alerts read zero while data was being encrypted. The cost "
                "is also here to see. Off-host verification is a "
                "point-in-time check on a schedule, 24 hours by default, "
                "so an alteration made just after a check can sit unseen "
                "for most of a day. Whether a given version also checks at "
                "each startup varies; the trace uses the documented "
                "interval as the worst case."
            ),
            technical=(
                "Blind stage, max cycleCost. tamperedBytes 54; "
                "localSelfReport healthy (the patched status block "
                "answers); offHostVerdict pass but stale. Both green "
                "signals are wrong. Exposure is bounded by the check "
                "interval, 24 h default; the trace models that worst case."
            ),
            expert="Blind window: 54 bytes altered, self-report healthy, stale pass. Bounded by the 24 h schedule.",
        ),
        active=["bios-image", "self-check", "windows"],
        elapsed=tampered_at + 10,
        cycle_cost=6,
    )

    measured = measure(image)
    sent += 1
    emit(
        phase="remeasure",
        label="The next scheduled check measures again",
        description=L(
            novice=(
                "Twenty-four hours after the first check, Trusted Device "
                "runs its routine again, exactly as before. It reads the "
                "startup program, works out the fingerprint, and sends it "
                "to Dell. Look at the twelve digits in the counter. They "
                "are nothing like this morning's. Fifty-four changed bytes "
                "out of 544 have produced a completely different number, "
                "which is what a fingerprint is for. But the laptop does "
                "not know that this is bad news. It has never been given "
                "the correct number to compare with, so to the laptop this "
                "is just a number. It has been about seventeen and a half "
                "hours since the change was made."
            ),
            plain=(
                "The 24-hour interval comes round and the agent measures "
                "the BIOS image again and sends the result. The digest is "
                "entirely different from the first one: a hash changes "
                "completely when any input byte changes. The device cannot "
                "tell whether that is good or bad, because it does not hold "
                "the reference. Measurements sent: 2. The alteration has "
                "been in place about 17.5 hours (illustrative)."
            ),
            standard=(
                "The default 24-hour interval elapses and the agent runs "
                "the same routine: hash the image, send the measurement "
                "over the pinned connection. measuredDigest no longer "
                "matches referenceDigest in a single one of the twelve "
                "digits shown, which is how a cryptographic hash behaves "
                "when 54 of 544 bytes change. On the device this means "
                "nothing yet. The agent holds no reference, so it has no "
                "way to form an opinion, and that ignorance is deliberate. "
                "The recorded verdict is still the stale pass. This step "
                "is also where the model is kindest to the defender: the "
                "agent read the altered image as it is. Dell does not "
                "publish how the agent reads the image, and an implant "
                "able to feed the agent the original bytes is beyond what "
                "this trace shows."
            ),
            technical=(
                "t+24 h after the first check: agent re-hashes and sends. "
                "measuredDigest differs from referenceDigest. No on-device "
                "opinion is possible; the device holds no reference. "
                "measurementsSent 2, recorded verdict still stale pass. "
                "Assumes an honest read of the image; the read path is "
                "unpublished."
            ),
            expert="Scheduled re-check: new digest sent, differs from reference. Device cannot judge it.",
        ),
        active=["dtd-agent", "bios-image", "device-edge"],
        elapsed=FIRST_CHECK_MINUTES + CHECK_INTERVAL_MINUTES,
    )

    verdict, code = off_host_check(measured, REFERENCE)
    deciders.append(DECIDER)
    detected_at = FIRST_CHECK_MINUTES + CHECK_INTERVAL_MINUTES + 2
    verdict_at = detected_at
    emit(
        phase="mismatch",
        label="The comparison fails, off the device",
        description=L(
            novice=(
                "Dell's service compares the new fingerprint with the one "
                "on record. They do not match, so the answer is fail. Now "
                "read the counters side by side. The laptop's own health "
                "report still says 'healthy'. Dell's verdict says 'fail'. "
                "The two disagree, and the one to believe is the one that "
                "came from outside, because it was made with a record the "
                "attacker could not reach, by a service the attacker does "
                "not control. That is the whole idea: the thing being "
                "judged does not get to be the judge. Two verdicts have now "
                "been given in this story, and the laptop decided neither "
                "of them. The answer goes back to the laptop and is "
                "written into its log."
            ),
            plain=(
                "The cloud compares the new measurement with the "
                "known-good one. They differ, so the verdict is a fail. "
                "On the same step the firmware's own report still reads "
                "healthy. The two disagree, and the off-host one is right. "
                "It was decided with a reference the attacker could not "
                "alter, in a place the attacker's code does not run. The "
                "fail returns to the device and is recorded. Verdicts "
                "issued: 2, both decided off the host."
            ),
            standard=(
                "Dell's cloud compares the new measurement with the "
                "known-good one, finds them different, and issues a fail. "
                "This step holds both halves of the argument at once. "
                "localSelfReport is still healthy, because the code that "
                "writes it is part of what changed. offHostVerdict is "
                "fail, because it was reached by comparing against a "
                "reference the device has never held, in a service outside "
                "the device. The firmware could not vouch for itself, and "
                "it was not asked to. verdictsIssued is 2 and "
                "verdictsDecidedOnHost is 0: both verdicts were decided by "
                "the verifier, which the map places on the far side of the "
                "device's edge. The fail comes back and is written to the "
                "registry and the event log; the documented return code "
                "for a failed image is 1. The undetected-tamper counter "
                "stops at about 17.6 hours (illustrative). On a server "
                "the same question is answered by a separate chip inside "
                "the box, as the DellPowerEdgeR770 and DellIDRAC twins "
                "show. A laptop has no management controller of that "
                "kind, so here the outside party is a service."
            ),
            technical=(
                "Off-host: measured != reference, verdict fail (code 1). "
                "Same step: localSelfReport healthy, tamperedBytes 54. "
                "verdictsIssued 2, both decided by the verifier; "
                "verdictsDecidedOnHost 0. Fail recorded on the device. "
                "undetectedTamperMinutes frozen at 1,057 (illustrative)."
            ),
            expert="Cloud: digest != known-good, fail. Self-report still healthy. Both verdicts off-host.",
        ),
        active=["known-good", "verifier", "device-edge", "event-log"],
        elapsed=detected_at,
    )

    captured += 1
    emit(
        phase="capture",
        label="The altered image is saved for forensics",
        description=L(
            novice=(
                "A fail on its own would leave the IT staff with a "
                "question: what exactly was changed? So Trusted Device does "
                "one more thing. Because the check failed, it makes a copy "
                "of the altered startup program and saves it as a file in "
                "a folder on the laptop. The file is signed, so that later "
                "nobody can swap it for something else without that "
                "showing, and it is kept for 200 days. A security analyst "
                "can take that file and compare it with Dell's original to "
                "see precisely what the attacker put there. The usual "
                "response to bad firmware is to overwrite it with a good "
                "copy, which fixes the laptop and destroys the evidence. "
                "This keeps the evidence first."
            ),
            plain=(
                "Because off-host verification failed, the agent captures "
                "the image. Dell's guide says it copies the corrupt or "
                "tampered image from memory to a signed file ending .bv in "
                "a folder under ProgramData, kept for 200 days, which an "
                "administrator can export. Dell's point is that simply "
                "restoring a known-good BIOS removes the thing an "
                "investigator needs. Images captured: 1. The firmware "
                "itself is still altered; capture is evidence, not repair."
            ),
            standard=(
                "A failed off-host verification triggers Image Capture. "
                "Per Dell's guide the agent copies the corrupt or tampered "
                "image from memory into a file named for the time of "
                "capture with the extension .bv, signs it, and keeps it "
                "under ProgramData for 200 days; an administrator can "
                "export the latest image or all of them. Dell's brief "
                "says this lets analysts in a security operations centre "
                "(SOC) 'inspect what changed and why'. imagesCaptured "
                "goes to 1. Dell documents a second source too: after the "
                "BIOS's own recovery has run, the bad image is found on "
                "the EFI partition and saved as .rcv. Two honest notes. "
                "The capture is taken by the same agent on the same "
                "compromised host, so it is evidence to be weighed, not "
                "proof. And tamperedBytes is still 54: nothing in this "
                "trace repairs the firmware."
            ),
            technical=(
                "Failed verification triggers Image Capture: image copied "
                "from memory to a signed .bv file under ProgramData, "
                "retained 200 days, exportable (Dell guide). "
                "imagesCaptured 1. Capture is taken on the compromised "
                "host. tamperedBytes still 54; no repair in this trace."
            ),
            expert="Fail triggers capture: signed .bv from memory, kept 200 days. Firmware still altered.",
        ),
        active=["bios-image", "dtd-agent", "image-capture"],
        elapsed=detected_at + 1,
    )

    alerts += 1
    emit(
        phase="notify",
        label="The fleet console is told",
        description=L(
            novice=(
                "The last step gets the news to a person. The fail is in "
                "the laptop's event log, and the company's management "
                "tools collect it from there. On the IT staff's screen "
                "this laptop is now marked as failing, among the thousands "
                "that passed. What happens next is their decision: cut the "
                "laptop off from the network, collect the saved copy for "
                "analysis, restore a clean startup program. None of that "
                "is shown here. Look at the final counters. The laptop "
                "still says it is healthy. Dell says it is not. One copy of "
                "the altered program has been kept. One alert has been "
                "raised. And at no point did the laptop get to decide "
                "whether the laptop could be trusted."
            ),
            plain=(
                "The fail reaches the fleet console. Dell names several "
                "routes: Microsoft Intune, where Trusted Device results "
                "feed device compliance; CrowdStrike Falcon and Carbon "
                "Black, which take its telemetry; and SIEM products such "
                "as Splunk reading the Windows events. Console alerts: 1. "
                "Isolation, analysis of the captured image and BIOS "
                "recovery are the administrator's next steps and are not "
                "modelled. Final state: firmware still altered, self-report "
                "still healthy, off-host verdict fail, zero verdicts "
                "decided on the host."
            ),
            standard=(
                "The result leaves the device a second time, to the "
                "customer's own tooling. Dell documents Microsoft Intune, "
                "where Trusted Device results can drive device compliance, "
                "CrowdStrike Falcon and Carbon Black, which consume its "
                "telemetry, and SIEM products such as Splunk that read the "
                "Windows events. consoleAlerts goes to 1, about four "
                "minutes after the measurement in this illustrative "
                "timeline. What follows is a human decision the trace does "
                "not model: isolate the machine, export the captured "
                "image, recover the BIOS. Used as the device signal in a "
                "zero-trust policy, the DellFortZero twin's device pillar, "
                "the fail is what stops this laptop being granted access. "
                "The final counters hold the argument. tamperedBytes 54. "
                "localSelfReport healthy. offHostVerdict fail. "
                "verdictsDecidedOnHost 0 on every step. The sibling twin "
                "DellSafeID makes a related move for credentials, keeping "
                "them on a separate chip; here the separate thing is not "
                "in the machine at all."
            ),
            technical=(
                "Fail propagates to the console: Intune compliance, "
                "CrowdStrike Falcon or Carbon Black telemetry, or a SIEM "
                "reading Windows events. consoleAlerts 1. Isolation, "
                "analysis and BIOS recovery are not modelled. Final: "
                "tamperedBytes 54, localSelfReport healthy, offHostVerdict "
                "fail, verdictsDecidedOnHost 0."
            ),
            expert="Console alerted via Intune, EDR or SIEM. Final: altered, self-report healthy, off-host fail, 0 on-host verdicts.",
        ),
        active=["event-log", "dtd-agent", "device-edge", "fleet-console"],
        elapsed=detected_at + 2,
    )

    return states
