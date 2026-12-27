"""Pure engine for the Dell SafeID with ControlVault twin.

``simulate()`` returns the deterministic trace of one enrolment, one sign-in,
a compromised host and the honest limits of the design. Same purity rule as
every twin in this repo: no FastAPI, no IO, no timers, no randomness. The
frontend owns the playback clock.

The trace is a ledger of *holdings*: every piece of data it mentions (the
fingerprint image, the template, the chip's device keys, the Windows Hello
private key, the object handle, the match result, the session token) is a
record with a size, a class and the one region it sits in at that step. The
counters are computed from that ledger and from the anatomy's zones, never
typed in:

* ``credential_bytes_on_host``: credential-class bytes in a host-zone region.
  The hero counter. It exists to be 0.
* ``credential_bytes_crossed_to_host``: running total of credential-class
  bytes in messages sent across the link towards the host. Also 0.
* ``session_bytes_on_host``: the session token minted after sign-in. Not 0,
  and SafeID does not claim otherwise.

``credential_bytes_on_host`` is a function of placements, so a different
design gives a different number: ``design_rows()`` runs the same count for a
host-matched fingerprint reader, where Microsoft documents the template as an
encrypted file on the host drive, and gets a non-zero answer.

What is sourced: the two SafeID options and their FIPS levels (Dell); the
board, the USB link, the readers and the handle-based identify flow (Cisco
Talos); the Windows Hello key in the TPM and the session token (Microsoft);
the ReVault CVEs and fixed versions (Talos, Dell DSA-2025-053). What is
illustrative: every byte count, the host's 32 GB and 512 GB, and every
timing. Template size and the chip's storage capacity are not published.
"""

from __future__ import annotations

from .anatomy import ANATOMY
from .leveling import L
from .models import Crossing, DesignRow, Holding, SignInState

# --- illustrative sizes (none of these is published) -----------------------

#: One raw capture from the fingerprint sensor.
IMAGE_BYTES = 92_160
#: One enrolled fingerprint template.
TEMPLATE_BYTES = 1_024
#: The chip's own device keys (Talos: an AES key and an HMAC key in
#: one-time-programmable memory; the sizes are the twin's).
DEVICE_KEY_BYTES = 64
#: The Windows Hello private key, held by the TPM.
HELLO_KEY_BYTES = 256
#: An object handle (Talos: a random number, not an address).
HANDLE_BYTES = 4
#: A session handle and a match result.
SESSION_HANDLE_BYTES = 8
RESULT_BYTES = 8
#: The token Windows obtains at sign-in (a Kerberos ticket or a primary
#: refresh token, per Microsoft).
SESSION_TOKEN_BYTES = 2_048

#: The laptop in the trace (an illustrative configuration).
HOST_MEMORY_GB = 32.0
HOST_DRIVE_GB = 512.0

#: Dell's fixed package versions (DSA-2025-053).
FIXED_CV3 = "5.15.10.14"
FIXED_CV3_PLUS = "6.2.26.36"

#: The five ReVault CVEs (Cisco Talos; Dell DSA-2025-053).
REVAULT_FIRMWARE_CVES = (
    "CVE-2025-24311",
    "CVE-2025-25050",
    "CVE-2025-25215",
    "CVE-2025-24922",
)
REVAULT_WINDOWS_API_CVE = "CVE-2025-24919"

# --- where things are, from the map ----------------------------------------

#: Region id -> zone, read off the anatomy. The counters below use nothing
#: else to decide which side of the boundary a holding is on.
ZONES: dict[str, str] = {r.id: r.zone for r in ANATOMY.regions}

#: Everything software with full host privileges can read.
HOST_READABLE: frozenset[str] = frozenset(
    rid for rid, zone in ZONES.items() if zone == "host"
)


def bytes_in(holdings: list[Holding], zone: str, klass: str) -> int:
    """Bytes of one class of holding inside one zone of the map."""
    return sum(
        h.size_bytes for h in holdings
        if h.klass == klass and ZONES[h.region_id] == zone
    )


def credential_bytes_on_host(holdings: list[Holding]) -> int:
    """The hero counter: credential bytes host software could read."""
    return bytes_in(holdings, "host", "credential")


def credential_bytes_readable_from(holdings: list[Holding], regions: frozenset[str]) -> int:
    """What a reader of ``regions`` finds, in credential bytes."""
    return sum(
        h.size_bytes for h in holdings
        if h.klass == "credential" and h.region_id in regions
    )


# --- the holdings ----------------------------------------------------------


def _device_keys() -> Holding:
    return Holding(id="device-keys", label="ControlVault device keys",
                   region_id="secure-store", size_bytes=DEVICE_KEY_BYTES,
                   klass="credential")


def _image(region: str) -> Holding:
    return Holding(id="fingerprint-image", label="Fingerprint image (raw capture)",
                   region_id=region, size_bytes=IMAGE_BYTES, klass="credential")


def _template(region: str = "secure-store") -> Holding:
    return Holding(id="template", label="Fingerprint template",
                   region_id=region, size_bytes=TEMPLATE_BYTES, klass="credential")


def _hello_key() -> Holding:
    return Holding(id="hello-private-key", label="Windows Hello private key",
                   region_id="tpm", size_bytes=HELLO_KEY_BYTES, klass="credential")


def _handle() -> Holding:
    return Holding(id="object-handle", label="Object handle for the template",
                   region_id="host-drive", size_bytes=HANDLE_BYTES, klass="reference")


def _session_handle() -> Holding:
    return Holding(id="session-handle", label="ControlVault session handle",
                   region_id="host-memory", size_bytes=SESSION_HANDLE_BYTES,
                   klass="reference")


def _result() -> Holding:
    return Holding(id="match-result", label="Match result",
                   region_id="host-memory", size_bytes=RESULT_BYTES, klass="reference")


def _token() -> Holding:
    return Holding(id="session-token", label="Windows session token",
                   region_id="host-memory", size_bytes=SESSION_TOKEN_BYTES,
                   klass="session")


def design_rows() -> list[DesignRow]:
    """The same enrolled finger under three designs, counted the same way.

    Each row places the template where that design keeps it and, where the
    host does the matching, a working copy in host memory at the moment of
    the match. The count is ``credential_bytes_on_host`` over that placement.
    """
    rows = [
        (
            "controlvault",
            "ControlVault (this trace)",
            "secure-store", "secure-processor",
            [_device_keys(), _template("secure-store"), _handle()],
            "Template stored and matched inside the chip (Cisco Talos's "
            "description of the identify command); the host holds a handle.",
        ),
        (
            "host-matched",
            "Reader matched by the operating system",
            "host-drive", "host-os",
            [_template("host-drive"), _template("host-memory")],
            "Microsoft documents the default: an encrypted template database "
            "file per sensor on the system drive. The working copy in host "
            "memory at match time is the twin's reading of what matching in "
            "the OS requires. Encryption raises the cost of reading it; the "
            "count is of where the bytes are.",
        ),
        (
            "controlvault-unpatched",
            "ControlVault, firmware before Dell's ReVault fixes",
            "secure-store", "secure-processor",
            [_device_keys(), _template("secure-store"), _handle()],
            "The template is in the same place, so the count is the same. "
            "What Talos showed on such firmware is code running inside the "
            "chip, which this counter does not measure.",
        ),
    ]
    return [
        DesignRow(
            id=rid, label=label, template_region=template_region,
            matcher_region=matcher_region,
            credential_bytes_on_host=credential_bytes_on_host(holdings),
            basis=basis,
        )
        for rid, label, template_region, matcher_region, holdings, basis in rows
    ]


# --- the trace ---------------------------------------------------------------

_HOST_ALL = ["sign-in", "host-os", "host-memory", "host-drive"]


def _steps() -> list[dict]:
    """The trace as a list of moments, before the counters are run."""
    keys = _device_keys()
    return [
        dict(
            phase="idle",
            label="Signed in with a password, no fingerprint enrolled",
            description=L(
                novice=(
                    "A new Dell laptop, switched on, with its owner signed in "
                    "the old way, by typing. Nobody has registered a "
                    "fingerprint yet. Look at the two sides of the map. On "
                    "the left is the main computer: Windows, its memory and "
                    "its drive. On the right is ControlVault, a separate "
                    "small security chip, and it is not empty. It was made "
                    "with secret keys of its own, which it uses to protect "
                    "whatever is later stored in it. The main computer, "
                    "because someone is signed in, holds a session token: a "
                    "temporary pass that proves the sign-in already happened. "
                    "Keep an eye on that token. It matters at the end. The "
                    "counter to watch, credential bytes on the host, reads "
                    "zero."
                ),
                plain=(
                    "The laptop is on and its user has signed in with a "
                    "password. No fingerprint is enrolled. ControlVault "
                    "already holds its own device keys, which were put there "
                    "when the chip was made. The host holds a session token "
                    "from the password sign-in, in memory. A session token "
                    "is not counted as a credential here: it is temporary "
                    "and it is on the host by design. Credential bytes on "
                    "the host: zero."
                ),
                standard=(
                    "The laptop is running and the user has signed in with a "
                    "password, which is how a first enrolment begins. "
                    "Nothing biometric exists yet. ControlVault holds its "
                    "device keys, which Cisco Talos describes as an AES key "
                    "and an HMAC key in one-time-programmable memory; the "
                    "64 bytes shown is the twin's illustrative size. Host "
                    "memory holds the session token Windows obtained at "
                    "sign-in, a Kerberos ticket or a primary refresh token "
                    "in Microsoft's terms. The ledger classes it as a "
                    "session, not a credential: it expires, and it lives on "
                    "the host by design. Credential bytes on the host: 0."
                ),
                technical=(
                    "Host up, password session. No templates. Vault holds "
                    "device keys (OTP AES + HMAC per Talos; 64 B "
                    "illustrative). Host memory holds a session token "
                    "(TGT/PRT), class session. credentialBytesOnHost = 0, "
                    "sessionBytesOnHost = 2,048 (illustrative)."
                ),
                expert=(
                    "Password session, nothing enrolled. OTP keys in vault. "
                    "TGT/PRT in host RAM. Host credential bytes 0."
                ),
            ),
            active_regions=["sign-in", "host-os"],
            holdings=[keys, _token()],
            crossings=[],
            enrolled=0, result="none", signed_in=True, compromised=False,
            malware_gb=0.0, duration=1_000, cost=1,
        ),
        dict(
            phase="enrol",
            label="Enrolment starts — the host opens a session across the link",
            description=L(
                novice=(
                    "The user opens Windows settings and chooses to add a "
                    "fingerprint. Windows cannot do this job itself on this "
                    "laptop, because the fingerprint reader is not connected "
                    "to it. So it sends a message across the thin strip in "
                    "the middle of the map, the link, asking the security "
                    "chip to begin. The chip answers with a session handle, "
                    "which is a ticket number for this conversation and "
                    "nothing more. That is the pattern for everything that "
                    "follows: the main computer asks, the chip does the "
                    "work, and only small answers come back. Two messages "
                    "have crossed the link so far, and neither contained "
                    "anything secret."
                ),
                plain=(
                    "The user starts fingerprint enrolment in Windows "
                    "settings. The Windows biometric service passes the "
                    "request to the ControlVault driver, which sends a "
                    "command over the USB link to open a session with the "
                    "chip. The chip returns a session handle. Two messages "
                    "have crossed the link: a command to the chip and a "
                    "handle back. No credential has crossed."
                ),
                standard=(
                    "The user starts enrolment in Windows settings. The "
                    "request goes down the stack Cisco Talos describes: the "
                    "Windows Biometric Service, a ControlVault library that "
                    "offers more than 160 cv_ commands, and a USB driver "
                    "that serialises each command and sends it to the chip. "
                    "The first is an open, and the firmware answers with a "
                    "session handle. The link carries a command one way and "
                    "a reference the other. The ledger classes every "
                    "crossing, and the running total of credential bytes "
                    "sent towards the host is 0. Message sizes are "
                    "illustrative."
                ),
                technical=(
                    "WinBio service -> bcmbipdll.dll (cv_ command set) -> "
                    "cvusbdrv.sys -> USB -> firmware command dispatcher. "
                    "cv_open returns a session handle. Crossings: one "
                    "command to vault, one reference to host. "
                    "credentialBytesCrossedToHost = 0."
                ),
                expert=(
                    "cv_open over USB; session handle back. Crossings: "
                    "command out, reference in. No credential bytes."
                ),
            ),
            active_regions=["sign-in", "host-os", "host-memory", "usb-link",
                            "secure-processor", "cv-firmware"],
            holdings=[keys, _token(), _session_handle()],
            crossings=[
                Crossing(direction="to-vault", label="Open a session, begin enrolment",
                         size_bytes=64, klass="command"),
                Crossing(direction="to-host", label="Session handle",
                         size_bytes=SESSION_HANDLE_BYTES, klass="reference"),
            ],
            enrolled=0, result="none", signed_in=True, compromised=False,
            malware_gb=0.0, duration=800, cost=1,
        ),
        dict(
            phase="enrol",
            label="Finger on the sensor — the image goes to the chip, not the host",
            description=L(
                novice=(
                    "The user touches the fingerprint reader, lifts, and "
                    "touches again, several times, so that the whole "
                    "fingertip is seen. Each touch produces a picture of the "
                    "ridges. Here is the important part. The reader is on "
                    "the right-hand side of the map, wired to the security "
                    "chip. The pictures travel from the reader into the "
                    "chip's processor and stop there. They do not pass "
                    "through Windows on the way, because there is no wire "
                    "that would take them there. All Windows is told is "
                    "'touch again' and 'that one was good', which is how it "
                    "can draw the progress animation without ever seeing a "
                    "finger. The picture is about 90 kilobytes in this twin, "
                    "a made-up but plausible size, and all of it is on the "
                    "chip's side."
                ),
                plain=(
                    "The user touches the sensor several times. Each capture "
                    "goes from the fingerprint reader to ControlVault's "
                    "processor, because the reader is connected to the "
                    "ControlVault board and not to the host. The host "
                    "receives only progress messages, enough to show the "
                    "enrolment animation. The raw image, about 92 KB here "
                    "(illustrative), is a credential in the ledger and it "
                    "sits in the chip. Credential bytes on the host: zero."
                ),
                standard=(
                    "The user touches the sensor repeatedly. Cisco Talos "
                    "lists the fingerprint reader among the peripherals "
                    "connected to the ControlVault board, so each capture "
                    "arrives at the secure processor without visiting the "
                    "host. The ledger shows a raw image of 92,160 bytes "
                    "(illustrative; sensor resolution is not published) in "
                    "the secure processor, classed as a credential, since a "
                    "raw biometric sample is the most sensitive form of the "
                    "data. What crosses the link towards the host is status: "
                    "touch again, capture accepted. This is the stage a "
                    "person actually waits for, half a minute of touching, "
                    "though it is not the longest stage in the trace."
                ),
                technical=(
                    "Sensor is a USH peripheral: capture path is reader -> "
                    "secure processor, no host hop. Holding: raw image "
                    "92,160 B (illustrative), class credential, region "
                    "secure-processor. To host: status only. "
                    "credentialBytesOnHost = 0."
                ),
                expert=(
                    "Captures land on the SoC; host sees status. Raw image "
                    "in vault, 0 credential bytes on host."
                ),
            ),
            active_regions=["fingerprint-reader", "secure-processor", "cv-firmware",
                            "usb-link", "host-os", "sign-in"],
            holdings=[keys, _token(), _session_handle(), _image("secure-processor")],
            crossings=[
                Crossing(direction="to-host", label="Progress: touch again, capture accepted",
                         size_bytes=8, klass="reference"),
            ],
            enrolled=0, result="none", signed_in=True, compromised=False,
            malware_gb=0.0, duration=25_000, cost=5,
        ),
        dict(
            phase="store",
            label="Template built and stored inside; the host gets a handle",
            description=L(
                novice=(
                    "The chip now turns the pictures into a template: a "
                    "compact description of the fingerprint's features that "
                    "is good for comparing and useless for anything else. It "
                    "saves the template in its own storage and throws the "
                    "pictures away. Then it tells Windows one thing, a "
                    "handle. A handle is like a cloakroom ticket. It lets "
                    "you ask for something by number, and holding the ticket "
                    "does not mean you are holding the coat. Windows writes "
                    "the handle down so it can refer to this finger at the "
                    "next sign-in. So after enrolment the main computer "
                    "holds four bytes that point at a fingerprint, and the "
                    "chip holds the fingerprint. One template enrolled. "
                    "Credential bytes on the host: still zero."
                ),
                plain=(
                    "ControlVault's processor converts the captures into a "
                    "template and stores it as an object in the chip's "
                    "storage. The images are discarded. The chip returns an "
                    "object handle to the host, and the host keeps it for "
                    "later. The handle is a reference: it identifies the "
                    "stored template to the chip and contains nothing of the "
                    "fingerprint. Templates enrolled: one. Credential bytes "
                    "on the host: zero."
                ),
                standard=(
                    "The firmware builds a template from the captures and "
                    "stores it as an object in ControlVault's own storage, "
                    "which Dell calls a secure bank for passwords, biometric "
                    "templates and security codes. The raw images are "
                    "dropped from the ledger. Across the link comes an "
                    "object handle, which Talos notes is a random number and "
                    "not an address. The host keeps it; the twin draws it on "
                    "the drive, since it must survive a restart. The ledger "
                    "now has a 1,024-byte template (illustrative; template "
                    "size is not published) in the credential store and a "
                    "4-byte reference on the host. A reference is useless "
                    "without the chip that issued it."
                ),
                technical=(
                    "On-chip template extraction; object created in the "
                    "credential store; raw captures dropped. To host: "
                    "random object handle (Talos). Ledger: template 1,024 B "
                    "(illustrative) in secure-store, handle 4 B on "
                    "host-drive, class reference. templatesEnrolled = 1, "
                    "credentialBytesOnHost = 0."
                ),
                expert=(
                    "Template object in vault store; random handle to host. "
                    "1 enrolled; host holds a reference only."
                ),
            ),
            active_regions=["secure-processor", "cv-firmware", "secure-store",
                            "usb-link", "host-os", "host-drive"],
            holdings=[keys, _token(), _session_handle(), _template(), _handle()],
            crossings=[
                Crossing(direction="to-host", label="Object handle for the new template",
                         size_bytes=HANDLE_BYTES, klass="reference"),
            ],
            enrolled=1, result="none", signed_in=True, compromised=False,
            malware_gb=0.0, duration=1_200, cost=2,
        ),
        dict(
            phase="store",
            label="Windows Hello makes its sign-in key in the TPM",
            description=L(
                novice=(
                    "A fingerprint by itself does not sign anyone in to "
                    "anything. What Windows really signs in with is a "
                    "secret key, a long number that can prove who you are to "
                    "the company's servers. The fingerprint's job is only to "
                    "decide whether that key may be used. So Windows now "
                    "creates the key, and it does not keep it either. It has "
                    "a second security chip make it and hold it: the TPM, "
                    "short for Trusted Platform Module, drawn at the bottom "
                    "of the map. The TPM will use the key when asked "
                    "properly and will never hand it over. Dell sells both "
                    "ideas under the SafeID name, and this laptop has both. "
                    "The TPM guards the key. ControlVault guards the "
                    "fingerprint that unlocks it."
                ),
                plain=(
                    "Windows Hello needs more than a fingerprint. It creates "
                    "a public and private key pair, and the fingerprint will "
                    "later release the private key for use. Microsoft "
                    "documents that the key pair is bound to the TPM when "
                    "one is present and that the private key cannot be "
                    "exported. The TPM is Dell's other SafeID option and is "
                    "standard on Dell commercial PCs. The ledger gains a "
                    "private key, held in the TPM. Nothing crossed the "
                    "ControlVault link in this step."
                ),
                standard=(
                    "Enrolling a finger for Windows Hello also provisions a "
                    "key. Microsoft's documentation: a public and private "
                    "key pair is generated, bound to the Trusted Platform "
                    "Module (TPM) if one is available, and the private key "
                    "cannot be exported; a PIN or a biometric gesture later "
                    "releases it for use. This is where Dell's two SafeID "
                    "options meet. The discrete TPM, standard on Dell "
                    "commercial PCs and FIPS 140-3 Level 1 certified by "
                    "Dell's account, holds the key, with the operating "
                    "system driving the exchange. ControlVault holds the "
                    "template that decides whether the key may be used. The "
                    "ledger adds a 256-byte private key (illustrative) in "
                    "the TPM. That the two combine this way on a "
                    "ControlVault laptop is the twin's reading of the two "
                    "vendors' documents, not a Dell statement."
                ),
                technical=(
                    "Hello provisioning: key pair generated and bound to "
                    "the TPM, private key non-exportable (Microsoft). "
                    "Ledger: 256 B private key (illustrative) in zone tpm. "
                    "No USH traffic. dTPM = Dell's other SafeID option "
                    "(FIPS 140-3 L1 per Dell). Pairing with ControlVault is "
                    "the twin's reading."
                ),
                expert=(
                    "Hello key pair in TPM, non-exportable. Template gates "
                    "it. No link traffic."
                ),
            ),
            active_regions=["sign-in", "host-os", "tpm"],
            holdings=[keys, _token(), _session_handle(), _template(), _handle(),
                      _hello_key()],
            crossings=[],
            enrolled=1, result="none", signed_in=True, compromised=False,
            malware_gb=0.0, duration=3_000, cost=2,
        ),
        dict(
            phase="capture",
            label="Next morning — a cold start, and a finger on the sensor",
            description=L(
                novice=(
                    "The laptop was shut down overnight. That wiped its "
                    "memory, so yesterday's session token is gone and nobody "
                    "is signed in. The user presses a finger to the reader. "
                    "Windows looks up the handle it wrote down yesterday and "
                    "sends it across the link with a question: does the "
                    "finger on your reader match the one this ticket refers "
                    "to? Notice which way things are moving. The handle goes "
                    "to the chip. The picture of the finger goes from the "
                    "reader to the chip. Nothing has come back yet. At this "
                    "moment the main computer does not know who is touching "
                    "it, and it has no means of finding out for itself."
                ),
                plain=(
                    "After a cold start host memory is empty: no session "
                    "token, no one signed in. The user touches the sensor. "
                    "The host reads its stored object handle and sends an "
                    "identify command to ControlVault with the handle in it. "
                    "The fresh capture is at the reader, on the chip's side. "
                    "Nothing has been sent back to the host yet. Credential "
                    "bytes on the host: zero."
                ),
                standard=(
                    "A cold start has cleared host memory, so the session "
                    "token is gone from the ledger and the user is signed "
                    "out. At the lock screen the user touches the sensor. "
                    "Talos describes what the host does next: it sends a "
                    "list of object handles to the firmware's fingerprint "
                    "identify command and asks whether any stored template "
                    "matches the finger on the reader. Here the list has "
                    "one entry. The fresh image is a new credential holding, "
                    "at the reader. Both movements are towards the chip. The "
                    "host has asked a question it has no way to answer "
                    "itself."
                ),
                technical=(
                    "Cold boot: host RAM clear, no token. Lock screen -> "
                    "cv_fingerprint_identify with a handle list of one "
                    "(Talos). Fresh capture at the reader, class credential, "
                    "zone vault. Crossing: one command to vault. "
                    "signedIn = false."
                ),
                expert=(
                    "Cold boot, no token. Handle list to identify; capture "
                    "at sensor. Nothing returned yet."
                ),
            ),
            active_regions=["sign-in", "host-os", "host-drive", "usb-link",
                            "fingerprint-reader", "cv-firmware"],
            holdings=[keys, _template(), _handle(), _hello_key(),
                      _image("fingerprint-reader")],
            crossings=[
                Crossing(direction="to-vault", label="Identify: does the finger match this handle?",
                         size_bytes=64 + HANDLE_BYTES, klass="command"),
            ],
            enrolled=1, result="none", signed_in=False, compromised=False,
            malware_gb=0.0, duration=1_500, cost=1,
        ),
        dict(
            phase="match",
            label="Matched inside the chip, against a template that never leaves",
            description=L(
                novice=(
                    "This is the step the whole design exists for. Inside "
                    "the security chip, the processor takes the new picture "
                    "of the finger, works out its features, fetches "
                    "yesterday's template from the chip's own storage, and "
                    "compares the two. Everything involved is on the right "
                    "side of the map: the reader, the processor, the chip's "
                    "software and the store. The link in the middle is "
                    "quiet. Nothing crosses it while the comparison is being "
                    "made. On an ordinary laptop this comparison is done by "
                    "Windows, which means the template has to be unlocked "
                    "and placed in the main computer's memory, where a "
                    "malicious program could look at it. Here the main "
                    "computer is simply waiting. Credential bytes on the "
                    "host: zero, at the one moment they would normally have "
                    "to be there."
                ),
                plain=(
                    "ControlVault's processor extracts features from the "
                    "fresh capture, reads the stored template from the "
                    "chip's storage and compares them. The reader, the "
                    "processor, the firmware and the store are all on the "
                    "chip's side of the link, and no message crosses the "
                    "link during the match. On a reader matched by the "
                    "operating system, the template would be in host memory "
                    "at this moment. Here it is not. Credential bytes on "
                    "the host: zero."
                ),
                standard=(
                    "The match. The secure processor extracts features from "
                    "the fresh capture, reads the enrolled template out of "
                    "the credential store, and compares them, all under the "
                    "ControlVault firmware. Talos calls this a pseudo "
                    "matching-in-sensor design, adopted to avoid storing "
                    "fingerprint templates on the host; Dell's datasheet "
                    "says usage of keys and templates is isolated from the "
                    "host. Four regions are lit and all four are to the "
                    "right of the link. The crossing list for this step is "
                    "empty. This is the moment at which a host-matched "
                    "design must have the template in host memory, and the "
                    "contrast table beside the map counts that case with "
                    "the same function: 2,048 bytes against 0. Compare the "
                    "DellProMaxPlus twin, whose model weights cross a "
                    "boundary once and never come back. Here the secret "
                    "does not cross at all."
                ),
                technical=(
                    "On-chip feature extraction and compare against the "
                    "stored object; firmware-mediated. Lit: reader, SoC, "
                    "firmware, store; all zone vault. Crossings: none. "
                    "credentialBytesOnHost = 0; the host-matched "
                    "counterfactual gives 2,048 B under the same function "
                    "(drive copy plus working copy in RAM)."
                ),
                expert=(
                    "Extract and compare on the SoC. No link traffic. Host "
                    "credential bytes 0; host-matched counterfactual 2,048."
                ),
            ),
            active_regions=["fingerprint-reader", "secure-processor", "cv-firmware",
                            "secure-store"],
            holdings=[keys, _template(), _handle(), _hello_key(),
                      _image("secure-processor")],
            crossings=[],
            enrolled=1, result="none", signed_in=False, compromised=False,
            malware_gb=0.0, duration=400, cost=3,
        ),
        dict(
            phase="assert",
            label="The host receives an answer, and nothing else",
            description=L(
                novice=(
                    "The chip sends its verdict across the link: the finger "
                    "matched the one your ticket refers to. That is all. "
                    "Eight bytes in this twin, and they say yes and which "
                    "ticket. The picture of the finger has been thrown away "
                    "inside the chip. The template has gone back to sleep in "
                    "the chip's storage. The main computer now knows who is "
                    "at the keyboard without having seen any part of the "
                    "evidence. There is a catch worth noticing, and the "
                    "trace returns to it. The main computer believes the "
                    "answer because it trusts the chip. The whole "
                    "arrangement is exactly as honest as the chip's software "
                    "is."
                ),
                plain=(
                    "ControlVault returns the result of the identify "
                    "command: the offered handle matched. The fresh image is "
                    "discarded inside the chip. The host now holds a match "
                    "result in memory, which the ledger classes as a "
                    "reference. One message crossed towards the host and it "
                    "carried no credential. The host accepts the answer "
                    "because it trusts the firmware that produced it."
                ),
                standard=(
                    "The firmware returns the outcome of the identify "
                    "command: which of the offered handles matched. The "
                    "fresh capture leaves the ledger and the template stays "
                    "in the store. The host gains an 8-byte result "
                    "(illustrative), a reference like the handle. Running "
                    "total of credential bytes sent towards the host: still "
                    "0. Whether the result is signed by the chip is not "
                    "stated in the sources read for this twin, and the twin "
                    "does not claim it. What Talos demonstrated is the other "
                    "side of that trust: firmware altered to answer yes to "
                    "any finger was believed by Windows. The host counter "
                    "says where the secret is. It says nothing about whether "
                    "the answer is true."
                ),
                technical=(
                    "Identify returns the matched handle. Capture dropped; "
                    "template remains in store. Ledger: 8 B result in host "
                    "RAM, class reference. credentialBytesCrossedToHost = 0. "
                    "Result authentication unpublished; Talos showed a "
                    "patched identify routine accepted by Windows Hello."
                ),
                expert=(
                    "Matched handle back; 8 B reference. No credential "
                    "crossed. Host trusts firmware's answer."
                ),
            ),
            active_regions=["secure-processor", "cv-firmware", "usb-link", "host-os",
                            "host-memory"],
            holdings=[keys, _template(), _handle(), _hello_key(), _result()],
            crossings=[
                Crossing(direction="to-host", label="Result: the offered handle matched",
                         size_bytes=RESULT_BYTES, klass="reference"),
            ],
            enrolled=1, result="match", signed_in=False, compromised=False,
            malware_gb=0.0, duration=50, cost=1,
        ),
        dict(
            phase="assert",
            label="The TPM-held key signs, and a session token lands on the host",
            description=L(
                novice=(
                    "With a yes in hand, Windows asks the TPM to use the "
                    "secret key from yesterday. The TPM signs a challenge "
                    "with it, the company's servers check the signature, and "
                    "the user is in. The key never left the TPM. Now watch "
                    "the left side of the map. To save the user from "
                    "repeating all this for every file and website, the "
                    "servers hand Windows a session token, a temporary pass "
                    "that says this sign-in already happened. Windows keeps "
                    "it in ordinary memory, because Windows has to be able "
                    "to show it. That is the first thing of real value to "
                    "appear on the main computer, and it is there on "
                    "purpose. It is not a fingerprint and it is not a key. "
                    "It expires. But while it lasts it works, for whoever "
                    "holds it."
                ),
                plain=(
                    "The match result lets Windows Hello use the private "
                    "key. The TPM signs the sign-in request without "
                    "releasing the key, and the identity provider answers "
                    "with a session token, which Windows keeps in host "
                    "memory. The user is signed in. The ledger now shows a "
                    "2 KB session token on the host. It is not a credential "
                    "in the sense SafeID means, but it is valuable until it "
                    "expires. Credential bytes on the host: zero. Session "
                    "bytes on the host: 2,048."
                ),
                standard=(
                    "The result releases the Windows Hello key. In "
                    "Microsoft's account, the gesture triggers Windows to "
                    "use the private key to sign data sent to the identity "
                    "provider, and what comes back is a token for single "
                    "sign-on: a Kerberos ticket or a primary refresh token. "
                    "The TPM does the signing and the key stays in it. The "
                    "ledger gains a session token of 2,048 bytes "
                    "(illustrative) in host memory, class session. Two "
                    "counters now disagree, usefully. Credential bytes on "
                    "the host is 0: no template, no private key. Session "
                    "bytes on the host is not, and nothing in SafeID is "
                    "meant to change that. An operating system that is "
                    "signed in has to hold proof of it."
                ),
                technical=(
                    "Result gates the Hello key; TPM signs, key stays "
                    "sealed; IdP returns TGT/PRT (Microsoft). Ledger: "
                    "2,048 B token (illustrative) in host RAM, class "
                    "session. signedIn = true. credentialBytesOnHost = 0, "
                    "sessionBytesOnHost = 2,048."
                ),
                expert=(
                    "TPM signs; TGT/PRT to host RAM. Credential bytes 0, "
                    "session bytes 2,048."
                ),
            ),
            active_regions=["sign-in", "host-os", "tpm", "host-memory"],
            holdings=[keys, _template(), _handle(), _hello_key(), _token()],
            crossings=[],
            enrolled=1, result="match", signed_in=True, compromised=False,
            malware_gb=0.0, duration=900, cost=2,
        ),
        dict(
            phase="compromise",
            label="Malware with full host privileges reads memory and the drive",
            description=L(
                novice=(
                    "Now the bad day. The user opens the wrong attachment "
                    "and a malicious program takes complete control of the "
                    "main computer. It can read every byte of memory and "
                    "every file on the drive, and it does: 32 gigabytes of "
                    "one and 512 of the other, which takes it about twenty "
                    "minutes in this twin and is the longest stage of the "
                    "whole trace. The left side of the map is outlined to "
                    "show it is no longer trustworthy. What does the program "
                    "find? No fingerprint picture, because none was ever "
                    "there. No template. No secret key. It finds the handle, "
                    "four bytes, a cloakroom ticket for a cloakroom it "
                    "cannot enter. And it finds the session token, which is "
                    "a real loss: until that pass expires the thief can use "
                    "it. So the honest summary is this. The break-in is "
                    "serious, and it is also temporary. Nothing was taken "
                    "that the user will have for life."
                ),
                plain=(
                    "Malware gains full privileges on the host and reads all "
                    "of host memory and the host drive: 544 GB in total "
                    "(illustrative), the longest stage in the trace. The "
                    "search finds no fingerprint image, no template and no "
                    "private key, because none of them is in a region the "
                    "host can read. It finds the object handle, which is a "
                    "reference, and the session token, which it can use "
                    "until it expires. Credential bytes found: zero. Session "
                    "bytes found: 2,048."
                ),
                standard=(
                    "The compromised-host step. Malware runs with full host "
                    "privileges and reads everything the host can read: "
                    "32 GB of memory and a 512 GB drive (an illustrative "
                    "laptop), about twenty minutes of reading and the "
                    "longest stage here. The engine computes what it finds "
                    "as the credential bytes inside the regions the map "
                    "marks as host: 0. The template and the device keys are "
                    "across the link; the Hello private key is in the TPM. "
                    "What it does find is the object handle, a reference, "
                    "and 2,048 bytes of session token, which Microsoft "
                    "describes as bound to the device but which malware on "
                    "that device can use while it is valid. So SafeID "
                    "narrows the loss; it does not cancel it. The session "
                    "can be revoked and the host rebuilt. The fingerprint, "
                    "which could never be reissued, was not there to take. "
                    "The DellThinClient twin makes the same argument about "
                    "user data, and DellFortZero is about what the stolen "
                    "session can then reach."
                ),
                technical=(
                    "Full host compromise; reads 32 GB RAM + 512 GB drive "
                    "(illustrative), unique max cycleCost. "
                    "credentialBytesFound = credential bytes in host-zone "
                    "regions = 0. Found: 4 B handle (reference), 2,048 B "
                    "TGT/PRT (session, usable while valid). Template and "
                    "OTP keys in vault, Hello key in TPM."
                ),
                expert=(
                    "Host owned; 544 GB read. Credential bytes found 0. "
                    "Handle and live session token exposed."
                ),
            ),
            active_regions=list(_HOST_ALL),
            holdings=[keys, _template(), _handle(), _hello_key(), _token()],
            crossings=[],
            enrolled=1, result="match", signed_in=True, compromised=True,
            malware_gb=HOST_MEMORY_GB + HOST_DRIVE_GB, duration=1_200_000, cost=8,
        ),
        dict(
            phase="limits",
            label="What the boundary does not promise — the ReVault flaws",
            description=L(
                novice=(
                    "Having found nothing on its own side, the malicious "
                    "program turns to the link. It is allowed to send the "
                    "chip commands; any program on the computer is. On this "
                    "laptop the chip's software is up to date and the "
                    "commands get ordinary answers. It was not always so. In "
                    "2025 researchers at Cisco Talos found five flaws, which "
                    "they named ReVault, in ControlVault's software. Using "
                    "them, an ordinary program with no special rights could "
                    "send specially shaped commands and take over the chip "
                    "itself: read its secret keys, and replace its software "
                    "with a version that stays even if Windows is "
                    "reinstalled. Someone with a screwdriver could do the "
                    "same by plugging into the chip's board directly, "
                    "without signing in, and could make the reader accept "
                    "any finger. Dell released fixes, starting in March "
                    "2025, and published its advisory that June. The lesson "
                    "is not that the wall is useless. It is that the wall is "
                    "a small computer, and a computer needs its updates."
                ),
                plain=(
                    "The malware can still send commands across the link, "
                    "as any program on the host can. On patched firmware "
                    "they are handled normally. Before the fixes they were "
                    "an attack path. Cisco Talos disclosed five "
                    "vulnerabilities in 2025, named ReVault: four in the "
                    "ControlVault3 firmware and one in its Windows "
                    "interface. A user without administrator rights could "
                    "run code inside the chip, read its keys and install "
                    "altered firmware that survives a Windows reinstall. "
                    "With physical access to the board's USB connection an "
                    "attacker needed no login, and altered firmware could "
                    "accept any fingerprint. Dell's advisory DSA-2025-053 "
                    "lists the fixed versions. The host counter would read "
                    "zero in all of these cases, because the failure is "
                    "inside the chip."
                ),
                standard=(
                    "Counting bytes on the host says where the secret is. "
                    "It does not say the chip can be trusted, and in 2025 "
                    "it turned out that, unpatched, it could not. Cisco "
                    "Talos reported five vulnerabilities, named ReVault, in "
                    "ControlVault3 and ControlVault3 Plus: four in the "
                    "firmware (CVE-2025-24311, CVE-2025-25050, "
                    "CVE-2025-25215, CVE-2025-24922) and an unsafe "
                    "deserialization in the Windows interface "
                    "(CVE-2025-24919). Talos showed two attacks. From "
                    "Windows, a user with no administrator rights could send "
                    "crafted commands over this link, run code inside the "
                    "chip, read out its key material and install altered "
                    "firmware that persists across a Windows reinstall. With "
                    "the laptop open, an attacker could connect to the "
                    "board's USB directly and need no login at all, and "
                    "altered firmware can be made to accept any fingerprint. "
                    "In every one of those cases the host counter would "
                    "still read 0. Dell's advisory DSA-2025-053, first "
                    "published 13 June 2025 and rated critical, covers about "
                    "100 Dell Pro, Latitude and Precision models and gives "
                    "the fixed packages: ControlVault3 5.15.10.14 and "
                    "ControlVault3 Plus 6.2.26.36, or later. The trace "
                    "assumes them. Dell's datasheet calls the FIPS 140-3 "
                    "Level 3 chip tamper-proof. That is Dell's word. A "
                    "certification is evidence about a design, not a promise "
                    "about every line of firmware; the DellIDRAC twin makes "
                    "the same point about another always-on processor, and "
                    "the sibling DellSafeBIOS twin covers firmware below "
                    "the operating system."
                ),
                technical=(
                    "Host malware can issue cv_ commands; patched firmware "
                    "handles them. ReVault (Talos, 2025): firmware "
                    "CVE-2025-24311 (OOB read), -25050 (OOB write), -25215 "
                    "(arbitrary free), -24922 (stack overflow); Windows API "
                    "CVE-2025-24919 (deserialization). Demonstrated: "
                    "non-admin code execution on the SoC, OTP key "
                    "extraction, persistent firmware implant, pivot back to "
                    "SYSTEM; physical USB access to the USH with no login; "
                    "identify patched to accept any finger. "
                    "credentialBytesOnHost stays 0 in each. Fixed: CV3 "
                    "5.15.10.14, CV3 Plus 6.2.26.36 (DSA-2025-053, first "
                    "published 2025-06-13)."
                ),
                expert=(
                    "ReVault: 4 firmware CVEs + 1 Windows API. Non-admin "
                    "SoC code exec, key leak, implant; physical USB path. "
                    "Host counter blind to it. Fixed per DSA-2025-053."
                ),
            ),
            active_regions=["host-os", "usb-link", "cv-firmware", "secure-processor"],
            holdings=[keys, _template(), _handle(), _hello_key(), _token()],
            crossings=[
                Crossing(direction="to-vault", label="Commands from the compromised host",
                         size_bytes=64, klass="command"),
                Crossing(direction="to-host", label="Ordinary results (patched firmware)",
                         size_bytes=8, klass="reference"),
            ],
            enrolled=1, result="match", signed_in=True, compromised=True,
            malware_gb=HOST_MEMORY_GB + HOST_DRIVE_GB, duration=60_000, cost=4,
        ),
        dict(
            phase="aftermath",
            label="What was taken, and what was not",
            description=L(
                novice=(
                    "The incident, added up. The malicious program is still "
                    "on the main computer, which will have to be wiped and "
                    "set up again. The session token it stole must be "
                    "cancelled by the company, and that is a routine job. "
                    "And that is the end of the damage. The user does not "
                    "need a new finger, which is fortunate. The template is "
                    "still inside the security chip, the secret key is still "
                    "inside the TPM, and the same would be true of a staff "
                    "badge read by the chip's smart-card slot or its "
                    "tap-to-read sensor, which sit behind the same wall. "
                    "Credential bytes on the host read zero at every step "
                    "from start to finish. What the owner of this laptop "
                    "should take away is short: keep the chip's software "
                    "updated, turn on the case-opened alarm, and remember "
                    "that being signed in is itself something a thief can "
                    "borrow."
                ),
                plain=(
                    "Adding up. The host is still compromised and has to be "
                    "rebuilt. The session token must be revoked. The "
                    "template is still in ControlVault and the private key "
                    "is still in the TPM, so neither has to be replaced. The "
                    "smart-card and NFC readers sit behind the same "
                    "boundary as the fingerprint reader. Credential bytes on "
                    "the host were zero on every step. What remains for the "
                    "administrator is to keep ControlVault firmware at or "
                    "above Dell's fixed versions and to follow Talos's "
                    "advice: enable chassis intrusion detection and disable "
                    "ControlVault where its readers are not used."
                ),
                standard=(
                    "The account at the end. The host remains compromised "
                    "in the trace and must be rebuilt; the session token "
                    "must be revoked at the identity provider. Neither "
                    "credential has to be replaced: the template is in the "
                    "credential store and the Hello private key is in the "
                    "TPM, where they were. The smart-card and NFC readers, "
                    "unused here, hang off the same chip and are lit to "
                    "make the point that the boundary is the same for all "
                    "three. Credential bytes on the host: 0 on all twelve "
                    "steps, and 0 credential bytes ever sent towards the "
                    "host. What is left is maintenance, in Talos's words "
                    "and Dell's: keep ControlVault firmware current, enable "
                    "chassis intrusion detection where the model has it, "
                    "consider Windows Enhanced Sign-in Security, and disable "
                    "the ControlVault services and device where no reader "
                    "is in use. The DellPERC13 twin is the same shape of "
                    "argument in storage: a small processor with its own "
                    "memory keeps a promise the host cannot keep for itself."
                ),
                technical=(
                    "End state: host compromised, token to revoke, host to "
                    "reimage. Template in vault store, Hello key in TPM: no "
                    "re-enrolment forced by the compromise. Smart-card and "
                    "NFC readers share the boundary. credentialBytesOnHost "
                    "= 0 and credentialBytesCrossedToHost = 0 across all 12 "
                    "steps. Maintenance per Talos/Dell: firmware at or "
                    "above fixed versions, chassis intrusion, ESS, disable "
                    "CV where unused."
                ),
                expert=(
                    "Revoke token, reimage host. Template and key intact "
                    "off-host. 0 credential bytes on host, 12 of 12 steps. "
                    "Patch the SoC."
                ),
            ),
            active_regions=["secure-store", "fingerprint-reader", "smartcard-reader",
                            "nfc-reader", "tpm", "host-memory"],
            holdings=[keys, _template(), _handle(), _hello_key(), _token()],
            crossings=[],
            enrolled=1, result="match", signed_in=True, compromised=True,
            malware_gb=HOST_MEMORY_GB + HOST_DRIVE_GB, duration=1_000, cost=1,
        ),
    ]


def simulate() -> list[SignInState]:
    """The trace as pure data, with every counter computed from the ledger."""
    states: list[SignInState] = []
    elapsed = 0
    crossed = 0
    for i, s in enumerate(_steps()):
        elapsed += s["duration"]
        holdings: list[Holding] = s["holdings"]
        crossed += sum(
            c.size_bytes for c in s["crossings"]
            if c.direction == "to-host" and c.klass == "credential"
        )
        found = (
            credential_bytes_readable_from(holdings, HOST_READABLE)
            if s["compromised"] else 0
        )
        states.append(
            SignInState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=s["active_regions"],
                holdings=holdings,
                crossings=s["crossings"],
                credential_bytes_on_host=credential_bytes_on_host(holdings),
                credential_bytes_crossed_to_host=crossed,
                credential_bytes_in_vault=bytes_in(holdings, "vault", "credential"),
                credential_bytes_in_tpm=bytes_in(holdings, "tpm", "credential"),
                reference_bytes_on_host=bytes_in(holdings, "host", "reference"),
                session_bytes_on_host=bytes_in(holdings, "host", "session"),
                templates_enrolled=s["enrolled"],
                handles_on_host=sum(1 for h in holdings if h.id == "object-handle"),
                match_result=s["result"],
                signed_in=s["signed_in"],
                host_compromised=s["compromised"],
                malware_read_gb=s["malware_gb"],
                credential_bytes_found=found,
                elapsed_ms=elapsed,
                cycle_cost=s["cost"],
            )
        )
    return states
