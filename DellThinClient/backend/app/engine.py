"""Pure session engine for the Dell thin-client twin.

``simulate()`` returns the deterministic trace of one session's life on a
Dell Pro Micro Thin Client running ThinOS 10: powered off, Secure Boot,
check-in to Wyse Management Suite, sign-in through a connection broker, the
display protocol connecting, work (typing, a save, more typing), a link
drop, the reconnect, a power cut, and what is left afterwards. Same purity
rule as every twin in this repo: no FastAPI, no IO, no timers, no randomness
— the frontend owns the playback clock.

The one idea is ``user_data_on_device_mb``: zero on every step. It is not a
constant. Each step declares what it writes, as ``(kind, megabytes)`` pairs,
and :func:`data_ledger` routes each write to where that kind of data is
kept. Documents, application recovery files and the user's profile route to
the datacentre; the picture on screen routes to volatile memory; and a kind
the ledger has no route for lands on the device's own storage, which is what
an ordinary PC does with everything. ``tests/test_engine.py`` checks both
halves: the session really writes megabytes (they are counted on the far
side), and a write with no route really would show up on the device.

The honest cost is the link. A session needs it for every key press, so the
``drop`` step holds the unique longest dwell and is the only step that adds
to ``work_paused_seconds``. Nothing is lost there: the keystrokes typed
before the drop are held in the desktop session, which is in the datacentre.
Rates, sizes and timings are illustrative.
"""

from __future__ import annotations

from .calls import NOT_OFFLOADED, OFFLOADED, call_steps
from .drops import WORKED, classify
from .latency import TRACE_RTT_MS
from .leveling import L
from .models import SessionState

#: Where each kind of write is kept. The values are ledger columns.
ROUTES: dict[str, str] = {
    "document": "datacentre",   # a saved file: on the profile / file store
    "recovery": "datacentre",   # the application's autosave of unsaved work
    "profile": "datacentre",    # settings loaded and updated at sign-in
    "frame": "volatile",        # the picture on screen, in the device's RAM
    "camera-frame": "volatile",  # a raw frame on its way to the encoder
}

#: The recorded session, and the two ways a video call can run (app/calls.py).
DEFAULT_SCENARIO = "session"
SCENARIO_IDS = (DEFAULT_SCENARIO, OFFLOADED, NOT_OFFLOADED)

#: Trace fields only a call step sets; absent from the wire otherwise.
CALL_FIELDS = (
    "camera_uplink_mbps", "media_down_mbps", "link_mbps", "media_path",
    "endpoint_cpu_pct", "desktop_cpu_cores",
)

#: A write of a kind the ledger has no route for is kept where an ordinary
#: PC keeps everything: on the device's own storage.
DEFAULT_ROUTE = "device"

#: Policy and certificates the device holds on flash, from Wyse Management
#: Suite. Configuration, not user data. Illustrative size.
DEVICE_CONFIG_KB = 240.0

#: One uncompressed 1920 x 1080 frame at 4 bytes per pixel, in megabytes.
FRAME_MB = round(1920 * 1080 * 4 / 1_000_000, 1)

#: Phases in which a desktop session exists in the datacentre.
SESSION_PHASES = ("connect", "work", "drop", "resume", "powerloss", "empty")

ENDPOINT_REGIONS = ("monitor", "keyboard-mouse", "thinos", "soc", "flash", "secure-boot")
DATACENTRE_SESSION = ["desktop", "hosts"]


def data_ledger(writes: list[tuple[str, float]]) -> dict[str, float]:
    """Route each ``(kind, megabytes)`` write to where it is kept.

    Returns megabytes per destination: ``datacentre``, ``volatile`` and
    ``device``. Unknown kinds fall to ``DEFAULT_ROUTE``.
    """
    totals = {"datacentre": 0.0, "volatile": 0.0, "device": 0.0}
    for kind, megabytes in writes:
        totals[ROUTES.get(kind, DEFAULT_ROUTE)] += megabytes
    return totals


def _steps() -> list[dict]:
    """The session as a list of moments, before the ledger is run over it."""
    return [
        dict(
            phase="off",
            label="Powered off — an operating system, a policy, nothing of yours",
            description=L(
                novice=(
                    "The small box on the desk is switched off. Before "
                    "anything happens, look at what is stored inside it. "
                    "There is a copy of ThinOS, the deliberately limited "
                    "operating system Dell makes for these devices. There "
                    "is a small set of instructions from the organisation's "
                    "management console, saying things like which service "
                    "to contact for a desktop. That is all. There are no "
                    "documents, no photos, no browser history and no saved "
                    "passwords, because Dell designed ThinOS without a "
                    "place for a person to keep files. The counter for user "
                    "data on the device reads zero now. The claim this "
                    "session tests is that it still reads zero at the end, "
                    "after real work has been done."
                ),
                plain=(
                    "The thin client is off. Its flash storage holds two "
                    "things: the ThinOS 10 image, and the policy and "
                    "certificates it was given by Wyse Management Suite "
                    "(WMS), the management console. Neither is the user's "
                    "data. Dell says ThinOS is designed to exclude local "
                    "files and user data, so there is nowhere on it for a "
                    "document to be saved. User data on the device reads "
                    "zero, and the session that follows tests whether it "
                    "stays there."
                ),
                standard=(
                    "The Dell Pro Micro Thin Client is powered off. Its "
                    "flash module holds the ThinOS 10 image and the policy "
                    "and certificates Wyse Management Suite (WMS) delivered "
                    "when the device was registered: which broker to "
                    "contact, which settings to apply. That is "
                    "configuration, about 240 KB of it in this twin "
                    "(illustrative), and it is not the user's. Dell states "
                    "that ThinOS firmware is designed to exclude local "
                    "files and user data. So the hero counter, user data "
                    "on device, starts at zero. What follows is a session "
                    "that does real work, and the claim under test is that "
                    "the counter never moves."
                ),
                technical=(
                    "Device off. Flash holds the ThinOS 10 image plus WMS "
                    "policy and certificates (~240 KB, illustrative): "
                    "configuration only. Dell's design claim: no local "
                    "files or user data. userDataOnDeviceMb = 0; the trace "
                    "tests that it stays 0 while work is done."
                ),
                expert=(
                    "Off. Flash: OS image + WMS policy (~240 KB, illustr.). "
                    "userDataOnDeviceMb = 0."
                ),
            ),
            active_regions=["flash"],
            powered=False, link=False, status="none",
            writes=[], typed=0, save=False,
            pixels=0.0, input=0.0, rtt=0.0, paused=0, cost=1,
        ),
        dict(
            phase="boot",
            label="Secure Boot — the image is checked before it runs",
            description=L(
                novice=(
                    "Someone presses the power button. Before the box runs "
                    "its operating system, a piece of built-in software "
                    "called the firmware checks it. Dell signs each "
                    "official copy of ThinOS with a secret key, a bit like "
                    "a wax seal on a letter, and the firmware refuses to "
                    "start a copy whose seal is missing or broken. This "
                    "check is called Secure Boot. It matters because "
                    "everything else in the story depends on the box being "
                    "what it claims to be. Once the check passes, ThinOS "
                    "starts. It takes only a few seconds, because there is "
                    "very little of it. Nothing has touched the network "
                    "yet, and nothing of the user's exists anywhere on the "
                    "box."
                ),
                plain=(
                    "Power on. The firmware runs Secure Boot: it checks the "
                    "ThinOS image's digital signature and only starts an "
                    "image that passes. Dell says only images it has "
                    "validated, by checksum and signature, are applied. "
                    "ThinOS then loads from flash into memory. Nothing has "
                    "used the network yet, and the device holds no user "
                    "data."
                ),
                standard=(
                    "Power on. The UEFI firmware runs Secure Boot: it "
                    "verifies the signature on the ThinOS 10 image and "
                    "starts it only if the check passes, so a modified "
                    "image does not run. Dell says it applies only images "
                    "validated by checksum, digital signature and "
                    "encryption keys, and cites Secure Boot and AES "
                    "encryption among the protections against tampering. "
                    "ThinOS loads from flash into memory on the N150. "
                    "There is no command shell to drop into and no public "
                    "API to call (Dell). Nothing has crossed the link yet. "
                    "How the image is arranged on flash is not published, "
                    "and this twin does not guess at it."
                ),
                technical=(
                    "UEFI Secure Boot verifies the ThinOS 10 image "
                    "signature, then boots it from flash. Dell: images "
                    "validated by checksum, signature and encryption keys; "
                    "no shell, no public API. No network use yet. On-flash "
                    "layout unpublished."
                ),
                expert=(
                    "Secure Boot verifies the signed ThinOS image; boots. "
                    "No link traffic yet."
                ),
            ),
            active_regions=["secure-boot", "flash", "soc", "thinos"],
            powered=True, link=False, status="none",
            writes=[], typed=0, save=False,
            pixels=0.0, input=0.0, rtt=0.0, paused=0, cost=2,
        ),
        dict(
            phase="checkin",
            label="Check-in — Wyse Management Suite confirms the policy",
            description=L(
                novice=(
                    "The first thing ThinOS does with the network is "
                    "report to its manager. An organisation with thousands "
                    "of these boxes does not set each one up by hand. It "
                    "uses a console called Wyse Management Suite, or WMS, "
                    "where an administrator puts devices into groups and "
                    "writes one set of rules per group. The box finds WMS "
                    "automatically, says which device it is, and asks "
                    "whether its rules or its software have changed since "
                    "last time. Today nothing has, so the answer is short. "
                    "If there had been a new version of ThinOS or a "
                    "security fix, this is the moment it would be sent "
                    "down. Notice what WMS is not doing: it is not showing "
                    "anyone a desktop, and it never will. It sets the box "
                    "up and then gets out of the way."
                ),
                plain=(
                    "ThinOS checks in to Wyse Management Suite (WMS), the "
                    "console that manages thin clients in groups. The "
                    "device finds WMS through DHCP or DNS settings on the "
                    "network, identifies itself, and asks whether its "
                    "group's policy, packages or firmware have changed. "
                    "Today they have not, so the policy on flash is "
                    "confirmed as current. A firmware update or security "
                    "fix would arrive here. WMS configures the device and "
                    "then plays no part in the session: no pixels or "
                    "keystrokes go through it."
                ),
                standard=(
                    "ThinOS checks in to Wyse Management Suite (WMS). It "
                    "locates the server from DHCP option tags or DNS "
                    "records, identifies itself over an encrypted "
                    "connection, and compares what it holds with what its "
                    "device group is assigned: policy settings, "
                    "application packages such as the broker clients, and "
                    "the ThinOS firmware version. Today everything matches, "
                    "so the 240 KB of configuration on flash is confirmed "
                    "and unchanged. Had the administrator scheduled a "
                    "firmware update or a security fix, it would be "
                    "downloaded and validated now. This is the first time "
                    "the link is lit, and the only time WMS is: it is the "
                    "control plane, and no session traffic passes through "
                    "it."
                ),
                technical=(
                    "WMS check-in: discovery by DHCP option tags or DNS "
                    "records, encrypted, device compares policy, packages "
                    "and firmware against its group. No change today; "
                    "device config stays at 240 KB. Updates would land "
                    "here. WMS is control plane only, absent from every "
                    "session step."
                ),
                expert=(
                    "WMS check-in; group policy, packages and firmware "
                    "current. Control plane only."
                ),
            ),
            active_regions=["thinos", "soc", "link", "wms"],
            powered=True, link=True, status="none",
            writes=[], typed=0, save=False,
            pixels=0.0, input=0.0, rtt=0.0, paused=0, cost=2,
        ),
        dict(
            phase="signin",
            label="Sign-in — the broker names your desktop",
            description=L(
                novice=(
                    "The screen shows a sign-in box, and the person types "
                    "their name and password and touches a security key. "
                    "ThinOS does not check these itself and does not keep "
                    "them. It passes them, encrypted, across the network "
                    "to the organisation's identity service, which is the "
                    "system that knows every member of staff. When that "
                    "service is satisfied, a second service called the "
                    "connection broker takes over. The broker is like a "
                    "hotel reception desk: it knows which rooms exist and "
                    "which one is yours. It replies with the address of "
                    "this person's desktop. The policy from the last step "
                    "is how the box knew which broker to ask. There is "
                    "still no desktop on the screen, and still nothing of "
                    "the person's on the box."
                ),
                plain=(
                    "The user signs in with a password and a second "
                    "factor. ThinOS sends the credentials, encrypted, to "
                    "the identity provider, which verifies them, and then "
                    "to the connection broker named in the WMS policy. The "
                    "broker is the service that knows which virtual "
                    "desktops exist and who may use each; it answers with "
                    "the address of this user's desktop. The credentials "
                    "are checked on the far side and are not stored on the "
                    "device."
                ),
                standard=(
                    "The user signs in. ThinOS presents the broker's "
                    "sign-in, collects the password and a second factor "
                    "(Dell lists FIDO2 and SAML among the supported "
                    "methods), and sends them over an encrypted connection "
                    "to the identity provider. With the user verified, the "
                    "connection broker named in the WMS policy looks up "
                    "their entitlement and returns the address of their "
                    "virtual desktop. ThinOS carries clients for Citrix, "
                    "Omnissa Horizon, Azure Virtual Desktop and Windows "
                    "365, among others; this trace is the same for any of "
                    "them. The broker's job here is the introduction. Once "
                    "the session is running it steps back, and returns "
                    "only when a session has to be found again."
                ),
                technical=(
                    "Authentication: password + second factor (FIDO2 / "
                    "SAML supported, per Dell) to the IdP over TLS; the "
                    "broker named in WMS policy resolves the entitlement "
                    "and returns the desktop's address. Broker-agnostic "
                    "trace (Citrix, Horizon, AVD, Windows 365). No "
                    "credential persisted on the device."
                ),
                expert=(
                    "IdP verifies; broker resolves entitlement, returns "
                    "the desktop address. Nothing persisted."
                ),
            ),
            active_regions=["thinos", "keyboard-mouse", "monitor", "link", "identity", "broker"],
            powered=True, link=True, status="none",
            writes=[], typed=0, save=False,
            pixels=0.0, input=0.0, rtt=0.0, paused=0, cost=3,
        ),
        dict(
            phase="connect",
            label="Connect — the first frame comes down the link",
            description=L(
                novice=(
                    "Now the desktop appears, and it is worth being exact "
                    "about what that means. A Windows desktop has started "
                    "on a server in the datacentre. That server is where "
                    "the person's programs run and where their settings "
                    "are loaded from storage. What travels to the desk is "
                    "only a picture of that desktop's screen, compressed "
                    "like a video and sent many times a second. The small "
                    "box decodes each picture and shows it. One full "
                    "screen takes about eight megabytes of the box's "
                    "memory while it is on show. That memory forgets "
                    "everything the moment the power goes, and ThinOS does "
                    "not copy the picture anywhere more permanent. On the "
                    "far side, the datacentre has written about a megabyte "
                    "and a half to load this person's settings. The count "
                    "of user data on the box is still zero."
                ),
                plain=(
                    "The display protocol connects. A Windows session "
                    "starts on a host server in the datacentre and loads "
                    "the user's profile from storage there (about 1.5 MB "
                    "written, illustrative). The gateway sends the first "
                    "full frame down the link as compressed video, around "
                    "6 Mbit/s for a moment. ThinOS decodes it on the N150 "
                    "and holds the current frame in memory, about 8 MB for "
                    "a 1920 x 1080 screen. That memory is volatile and the "
                    "frame is not written to flash. Session data in the "
                    "datacentre is now above zero; user data on the device "
                    "is not."
                ),
                standard=(
                    "The display protocol connects: Citrix HDX, Omnissa "
                    "Blast or Microsoft RDP, depending on the broker. A "
                    "Windows session starts on a host server and loads the "
                    "user's profile from the datacentre's storage, which "
                    "writes about 1.5 MB there (illustrative). The gateway "
                    "relays the first full frame down the link as encoded "
                    "video, a burst of around 6 Mbit/s. ThinOS decodes it "
                    "on the N150 and holds the current frame in memory: "
                    "1920 x 1080 pixels at four bytes each is 8.3 MB. That "
                    "is the most the device ever holds of the user's work, "
                    "it is volatile, and the ledger counts it separately "
                    "from stored data for that reason. From here the "
                    "desktop is the computer, and it is on the right of "
                    "the map."
                ),
                technical=(
                    "Protocol session up (HDX / Blast / RDP) via the "
                    "gateway. Desktop session starts on the hosts; profile "
                    "load writes ~1.5 MB datacentre-side. First full frame "
                    "~6 Mbit/s down. Device holds one decoded 1080p frame "
                    "in RAM: 1920 x 1080 x 4 B = 8.3 MB, volatile, not "
                    "persisted. Numbers illustrative."
                ),
                expert=(
                    "Protocol up; profile loads datacentre-side (~1.5 MB). "
                    "Device: one 8.3 MB frame in RAM, volatile."
                ),
            ),
            active_regions=["thinos", "soc", "monitor", "link", "gateway", "desktop", "hosts", "profile-store"],
            powered=True, link=True, status="active",
            writes=[("profile", 1.5), ("frame", FRAME_MB)], typed=0, save=False,
            pixels=6.0, input=2.0, rtt=TRACE_RTT_MS, paused=0, cost=2,
        ),
        dict(
            phase="work",
            label="Typing — keystrokes up, pixels down",
            description=L(
                novice=(
                    "The person opens a document and starts typing. Follow "
                    "one key press. The keyboard tells the box that a key "
                    "went down. The box sends that fact, and only that "
                    "fact, across the network. In the datacentre the word "
                    "processor receives the key press and adds a letter to "
                    "the document, which is held in the server's memory. "
                    "The desktop's screen changes, and a picture of the "
                    "change travels back to the desk. The whole round trip "
                    "takes about 28 thousandths of a second here, quick "
                    "enough to feel instant. Look at how lopsided the "
                    "traffic is: a few thousand bits a second of key "
                    "presses go up, and over a million bits a second of "
                    "picture come down. After 1,800 key presses the "
                    "document exists only on the far side, where the "
                    "program has also tucked away a recovery copy."
                ),
                plain=(
                    "The user types 1,800 keystrokes into a document. Each "
                    "key press goes up the link as input, the application "
                    "in the datacentre applies it, and the changed part of "
                    "the screen comes back as pixels. The round trip is "
                    "about 28 ms here (illustrative). The traffic is "
                    "lopsided: roughly 12 kbit/s of input up against 1.2 "
                    "Mbit/s of pixels down. The unsaved document is held "
                    "in the desktop session's memory, and the "
                    "application's recovery file (about 0.4 MB) is written "
                    "to datacentre storage. Nothing is written on the "
                    "device."
                ),
                standard=(
                    "The user types: 1,800 keystrokes into a document. "
                    "Each one leaves the keyboard, goes up the link as an "
                    "input event, is applied by the application inside the "
                    "desktop session, and comes back as the changed region "
                    "of the screen. The round trip, key press to changed "
                    "pixel, is about 28 ms here, and that latency is the "
                    "link's first cost: every keystroke pays it. The two "
                    "directions are far from equal, about 12 kbit/s of "
                    "input up against 1.2 Mbit/s of pixels down. The "
                    "unsaved text lives in the session's memory in the "
                    "datacentre, and the application's recovery file, "
                    "about 0.4 MB, is written to storage there too. The "
                    "ledger routes both away from the device. All figures "
                    "are illustrative."
                ),
                technical=(
                    "1,800 keystrokes. Input ~12 kbit/s up, frame deltas "
                    "~1.2 Mbit/s down, ~28 ms round trip (illustrative). "
                    "Unsaved text held in session memory datacentre-side; "
                    "application recovery file ~0.4 MB written to the "
                    "profile store. Device writes: none."
                ),
                expert=(
                    "1,800 keys up at ~12 kbit/s, deltas down at ~1.2 "
                    "Mbit/s, ~28 ms RTT. State is datacentre-side."
                ),
            ),
            active_regions=["keyboard-mouse", "monitor", "soc", "thinos", "link", "gateway", "desktop", "hosts"],
            powered=True, link=True, status="active",
            writes=[("recovery", 0.4), ("frame", FRAME_MB)], typed=1800, save=False,
            pixels=1.2, input=12.0, rtt=TRACE_RTT_MS, paused=0, cost=2,
        ),
        dict(
            phase="work",
            label="Save — the file lands in the datacentre",
            description=L(
                novice=(
                    "The person presses save. On an ordinary computer this "
                    "is the moment a file is written to the disk inside "
                    "the machine in front of you. Here, the save command "
                    "is just two more key presses sent across the network. "
                    "The word processor that receives them is running in "
                    "the datacentre, so the disk it writes to is in the "
                    "datacentre as well. A file of about 2.4 megabytes "
                    "appears on the storage beside the desktop. Now read "
                    "the counters together, because this step is the "
                    "point of the whole session. Files saved: one. Data "
                    "written in the datacentre: over four megabytes. User "
                    "data on the box on the desk: still zero. Real work "
                    "has been done and kept, and none of it is here."
                ),
                plain=(
                    "The user saves. The save command goes up the link as "
                    "input like any other keystroke; the application in "
                    "the datacentre writes the file, about 2.4 MB, to the "
                    "profile and file storage beside the desktop. Files "
                    "saved becomes 1, and session data in the datacentre "
                    "passes 4 MB. User data on the device stays at zero. "
                    "The work exists and is kept, and none of it is on "
                    "the desk."
                ),
                standard=(
                    "The user saves the document. The command travels up "
                    "the link as two more input events; the application, "
                    "which runs in the datacentre, writes the file to the "
                    "storage beside the desktop, about 2.4 MB "
                    "(illustrative). This is the step that makes the hero "
                    "counter mean something. Files saved reads 1 and "
                    "session data in the datacentre reads 4.3 MB, so the "
                    "session has demonstrably done work and kept it; user "
                    "data on device reads 0, because the ledger routed "
                    "every one of those writes to the far side. The file "
                    "is now where the organisation backs data up and "
                    "controls access to it, and the unsaved count returns "
                    "to zero."
                ),
                technical=(
                    "Save: input events up; the application writes the "
                    "document (~2.4 MB, illustrative) to the profile "
                    "store. filesSaved = 1, sessionDataMb = 4.3, "
                    "unsavedKeystrokesHeld = 0, userDataOnDeviceMb = 0."
                ),
                expert=(
                    "Save lands datacentre-side: filesSaved 1, "
                    "sessionDataMb 4.3, device 0."
                ),
            ),
            active_regions=["keyboard-mouse", "monitor", "soc", "thinos", "link", "gateway", "desktop", "hosts", "profile-store"],
            powered=True, link=True, status="active",
            writes=[("document", 2.4), ("frame", FRAME_MB)], typed=0, save=True,
            pixels=1.5, input=4.0, rtt=TRACE_RTT_MS, paused=0, cost=2,
        ),
        dict(
            phase="work",
            label="Typing on — 900 keystrokes not yet saved",
            description=L(
                novice=(
                    "The person keeps writing and adds another 900 key "
                    "presses without saving. This sets up the two "
                    "accidents that come next. On an ordinary computer, "
                    "unsaved work is the most fragile thing there is: it "
                    "exists only in the memory of the machine on your "
                    "desk, and anything that happens to that machine "
                    "takes it away. Here the unsaved paragraph is in the "
                    "memory of a server in the datacentre, inside the "
                    "desktop that is running there. The box on the desk "
                    "has a picture of the paragraph and nothing more. "
                    "Keep the number 900 in mind and watch what happens "
                    "to it."
                ),
                plain=(
                    "The user types another 900 keystrokes and does not "
                    "save. Those keystrokes are held in the open document "
                    "inside the desktop session, in the datacentre's "
                    "memory, with a small recovery file (about 0.2 MB) "
                    "written to storage there. The device holds only the "
                    "current frame. The next two steps put that unsaved "
                    "work at risk in the two ways a desk can fail."
                ),
                standard=(
                    "The user types on, another 900 keystrokes, without "
                    "saving. The unsaved text is held in the open document "
                    "inside the desktop session, which is to say in a host "
                    "server's memory, and the application adds about 0.2 "
                    "MB to its recovery file on datacentre storage. On a "
                    "PC, unsaved work is the state most exposed to "
                    "whatever happens to the machine on the desk. Here "
                    "the desk holds a picture of it. The next steps test "
                    "that difference twice: first the link fails, then "
                    "the device loses power."
                ),
                technical=(
                    "900 more keystrokes, unsaved: held in session memory "
                    "on the hosts; recovery file +0.2 MB datacentre-side. "
                    "Device holds the current frame only. Sets up the drop "
                    "and the power loss."
                ),
                expert=(
                    "900 unsaved keystrokes, held datacentre-side. Device: "
                    "a frame."
                ),
            ),
            active_regions=["keyboard-mouse", "monitor", "soc", "thinos", "link", "gateway", "desktop", "hosts"],
            powered=True, link=True, status="active",
            writes=[("recovery", 0.2), ("frame", FRAME_MB)], typed=900, save=False,
            pixels=1.2, input=12.0, rtt=TRACE_RTT_MS, paused=0, cost=2,
        ),
        dict(
            phase="drop",
            label="Link drop — the work pauses, nothing is lost",
            description=L(
                novice=(
                    "The network stops working. Perhaps a cable was "
                    "knocked out, or the office connection failed. This is "
                    "the honest cost of a thin client, so the twin stays "
                    "on this step longer than any other. The screen "
                    "freezes on the last picture it received. Key presses "
                    "go nowhere. For forty seconds, in this example, the "
                    "person cannot work at all, and there is nothing on "
                    "the desk they could use instead, because the desk "
                    "has no programs and no files of its own. That is the "
                    "price. Now look at what has not happened. The "
                    "desktop in the datacentre is still running. The "
                    "document is still open in it, with all 900 unsaved "
                    "key presses in place. The service that manages "
                    "desktops has simply marked this one as disconnected "
                    "and is keeping it. The work is paused. It is not "
                    "lost."
                ),
                plain=(
                    "The link drops. This is the product's real cost, and "
                    "the step the twin dwells on longest. No pixels "
                    "arrive and no input leaves, so the screen freezes on "
                    "the last frame and the user cannot work: 40 seconds "
                    "paused in this trace (illustrative). There is no "
                    "local fallback, because the device has no "
                    "applications or files of its own. But the desktop "
                    "session keeps running on the hosts, marked "
                    "disconnected, with the document open and the 900 "
                    "unsaved keystrokes intact. Nothing in the datacentre "
                    "has changed, and nothing is lost."
                ),
                standard=(
                    "The link drops. Pixels down and input up both fall "
                    "to zero, the monitor holds the last frame ThinOS "
                    "decoded, and the user cannot work. This trace counts "
                    "40 seconds of it (illustrative), and it is the only "
                    "step that adds to work paused. That is the honest "
                    "cost of the architecture: every keystroke needs the "
                    "network, and the desk has no local applications or "
                    "files to fall back on. The other half is just as "
                    "true. The desktop session is still running on the "
                    "host servers; the broker has marked it disconnected "
                    "and kept it. The open document still holds the 900 "
                    "unsaved keystrokes. Session data, files saved and "
                    "the unsaved count are exactly what they were one "
                    "step ago. The work is paused, and none of it is "
                    "lost. How long a disconnected session is kept is a "
                    "broker setting."
                ),
                technical=(
                    "Link down: 0 Mbit/s both ways, last frame frozen in "
                    "RAM, 40 s of work paused (illustrative), no local "
                    "fallback. Session state disconnected, still on the "
                    "hosts; 900 unsaved keystrokes held; sessionDataMb and "
                    "filesSaved unchanged. Retention of disconnected "
                    "sessions is broker policy."
                ),
                expert=(
                    "Link down 40 s (illustr.): work paused, session "
                    "disconnected but alive, 900 unsaved held."
                ),
            ),
            active_regions=["monitor", "soc", "thinos", "desktop", "hosts"],
            powered=True, link=False, status="disconnected",
            writes=[("frame", FRAME_MB)], typed=0, save=False,
            pixels=0.0, input=0.0, rtt=0.0, paused=40, cost=6,
        ),
        dict(
            phase="resume",
            label="Link back — the same session, as it was left",
            description=L(
                novice=(
                    "The network comes back. ThinOS notices and asks the "
                    "broker, the reception desk from earlier, for this "
                    "person's desktop again. The broker has kept a note "
                    "that their desktop is still running and sends the "
                    "box straight back to it. A fresh full picture comes "
                    "down, and the screen shows the document exactly as "
                    "it was, with the cursor where the person left it and "
                    "all 900 unsaved key presses still there. Nothing had "
                    "to be recovered, because nothing was ever in danger: "
                    "the document never left the datacentre. The person "
                    "lost forty seconds and nothing else."
                ),
                plain=(
                    "The link returns. ThinOS reconnects through the "
                    "broker, which still has the session recorded as "
                    "disconnected and routes the device back to it. A "
                    "full frame comes down (about 5 Mbit/s for a moment) "
                    "and the document appears as it was left, 900 unsaved "
                    "keystrokes included. Nothing was recovered because "
                    "nothing left the datacentre. The cost was the 40 "
                    "seconds."
                ),
                standard=(
                    "The link returns and ThinOS reconnects. The broker, "
                    "back in the picture for the first time since "
                    "sign-in, finds the user's disconnected session and "
                    "routes the device to it; the gateway sends a full "
                    "frame, around 5 Mbit/s for a moment. The document is "
                    "on screen as it was left, the 900 unsaved keystrokes "
                    "in place. No recovery step ran and none was needed, "
                    "because the state never depended on the link: it was "
                    "in the datacentre the whole time. The session is "
                    "active again, work paused stays at 40 seconds, and "
                    "user data on device is still zero."
                ),
                technical=(
                    "Reconnect via the broker to the disconnected "
                    "session; gateway repaints (~5 Mbit/s burst). Session "
                    "active; 900 unsaved keystrokes present; no recovery "
                    "path exercised. workPausedSeconds = 40."
                ),
                expert=(
                    "Broker reattaches the session; full repaint; 900 "
                    "unsaved intact."
                ),
            ),
            active_regions=["thinos", "soc", "monitor", "link", "broker", "gateway", "desktop", "hosts"],
            powered=True, link=True, status="active",
            writes=[("frame", FRAME_MB)], typed=0, save=False,
            pixels=5.0, input=2.0, rtt=TRACE_RTT_MS, paused=0, cost=2,
        ),
        dict(
            phase="powerloss",
            label="Power cut — the plug is pulled before the next save",
            description=L(
                novice=(
                    "Now the worse accident. Someone trips over the power "
                    "cable and the box goes dark instantly, with no "
                    "chance to shut down properly and with 900 key "
                    "presses still unsaved. On an ordinary computer that "
                    "paragraph would be gone. Here, the only thing the "
                    "box loses is the picture it was holding in its "
                    "memory, about eight megabytes that vanish with the "
                    "power. The desktop in the datacentre does not know "
                    "or care that a box on a desk lost power. From its "
                    "side this looks the same as the network dropping: "
                    "the session is marked disconnected and kept, with "
                    "the document open. The person could walk to any "
                    "other thin client in the building, sign in, and "
                    "carry on typing from the same word."
                ),
                plain=(
                    "The plug is pulled with 900 keystrokes unsaved. The "
                    "device goes dark and its memory clears, so the 8.3 "
                    "MB frame it was holding is gone. That frame was all "
                    "it had. In the datacentre the session is marked "
                    "disconnected, just as in the link drop, and the "
                    "document stays open with the unsaved text in it. "
                    "The user can sign in from any other thin client and "
                    "be reconnected to the same session."
                ),
                standard=(
                    "The plug is pulled, with no shutdown and with 900 "
                    "keystrokes unsaved. The device's memory clears, and "
                    "with it the one thing the device held of the user's "
                    "work, the 8.3 MB frame; frames in RAM reads zero. "
                    "Nothing was on flash to lose. From the datacentre's "
                    "side a dead endpoint is indistinguishable from a "
                    "dead link: the session goes to disconnected and "
                    "stays on the hosts, the document open, the unsaved "
                    "count still 900, the saved file and the 4.5 MB of "
                    "session data untouched. The broker will hand that "
                    "session to the same user at any other device. A "
                    "failed thin client is replaced, not recovered."
                ),
                technical=(
                    "Hard power loss. Device RAM cleared: framesInRamMb "
                    "8.3 to 0. Flash unchanged. Session disconnected, "
                    "resident on the hosts; 900 unsaved keystrokes held; "
                    "sessionDataMb 4.5 and filesSaved 1 unchanged. "
                    "Reattach from any endpoint through the broker."
                ),
                expert=(
                    "Power loss: the frame is gone, the session persists "
                    "disconnected, 900 unsaved held."
                ),
            ),
            active_regions=["desktop", "hosts", "profile-store"],
            powered=False, link=False, status="disconnected",
            writes=[], typed=0, save=False,
            pixels=0.0, input=0.0, rtt=0.0, paused=0, cost=3,
        ),
        dict(
            phase="empty",
            label="Afterwards — the device holds what it held at the start",
            description=L(
                novice=(
                    "Look inside the dark box one more time. It holds a "
                    "copy of ThinOS and the same small set of instructions "
                    "from the management console, exactly what it held "
                    "before the session began. A person signed in on it, "
                    "wrote a document, saved a file and was interrupted "
                    "twice, and the box has no trace of any of it. If it "
                    "were stolen tonight, the thief would get no "
                    "documents and no passwords. If it broke, a "
                    "replacement could be plugged in and would be ready "
                    "as soon as the management console had set it up. "
                    "Everything that mattered is on the other side of "
                    "the network: one saved file, four and a half "
                    "megabytes of data, and a desktop still holding 900 "
                    "unsaved key presses. The price was paid earlier, in "
                    "the forty seconds when the network was down and "
                    "there was nothing to do but wait."
                ),
                plain=(
                    "Afterwards. The device's flash holds the ThinOS "
                    "image and the same 240 KB of WMS policy it started "
                    "with, and no user data. The session's results are "
                    "all in the datacentre: one saved file, 4.5 MB of "
                    "session data, and a disconnected desktop still "
                    "holding 900 unsaved keystrokes. A stolen or failed "
                    "device costs the organisation the hardware and "
                    "nothing else. The cost of this design was the 40 "
                    "seconds of work paused when the link dropped."
                ),
                standard=(
                    "Afterwards. The device's flash holds the ThinOS 10 "
                    "image and 240 KB of WMS policy and certificates, "
                    "byte for byte what it held at step zero, and user "
                    "data on device has read zero on every step between. "
                    "The session's whole product is on the right of the "
                    "map: one saved file, 4.5 MB of session data, and a "
                    "disconnected desktop on the hosts still holding 900 "
                    "unsaved keystrokes for whichever device the user "
                    "signs in at next. A stolen endpoint gives up no "
                    "user data, and a failed one is swapped for another "
                    "that WMS configures the same way. The bill for that "
                    "was itemised earlier: latency on every keystroke, "
                    "and 40 seconds of work paused when the link went "
                    "away. This is the inverse of the Dell Pro Max Plus "
                    "twin in this repo, where the point is that "
                    "everything stays on the device."
                ),
                technical=(
                    "End state. Device flash: ThinOS image + 240 KB WMS "
                    "config, identical to step 0; userDataOnDeviceMb = 0 "
                    "on every step. Datacentre: filesSaved 1, "
                    "sessionDataMb 4.5, session disconnected with 900 "
                    "unsaved keystrokes. Cost paid: per-keystroke "
                    "latency and 40 s paused."
                ),
                expert=(
                    "Device = step 0 (image + 240 KB config, 0 user "
                    "data). Datacentre holds everything. Cost: 40 s "
                    "paused."
                ),
            ),
            active_regions=["flash", "desktop", "hosts", "profile-store"],
            powered=False, link=False, status="disconnected",
            writes=[], typed=0, save=False,
            pixels=0.0, input=0.0, rtt=0.0, paused=0, cost=2,
        ),
    ]


def scenario_steps(scenario: str) -> list[dict]:
    """The moments of one scenario. A call shares the recorded session up to
    and including ``connect``. Unknown ids raise ``KeyError``."""
    if scenario not in SCENARIO_IDS:
        raise KeyError(scenario)
    steps = _steps()
    if scenario == DEFAULT_SCENARIO:
        return steps
    upto = next(i for i, s in enumerate(steps) if s["phase"] == "connect") + 1
    return steps[:upto] + call_steps(scenario, FRAME_MB)


def simulate(scenario: str = DEFAULT_SCENARIO) -> list[SessionState]:
    """The session as pure data, with the data ledger run over it."""
    states: list[SessionState] = []
    on_device = 0.0
    in_datacentre = 0.0
    files = 0
    unsaved = 0
    paused = 0
    for i, s in enumerate(scenario_steps(scenario)):
        ledger = data_ledger(s["writes"])
        on_device += ledger["device"]
        in_datacentre += ledger["datacentre"]
        unsaved += s["typed"]
        if s["save"]:
            files += 1
            unsaved = 0
        paused += s["paused"]
        states.append(
            SessionState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=s["active_regions"],
                device_powered=s["powered"],
                link_up=s["link"],
                session_status=s["status"],
                user_data_on_device_mb=round(on_device, 3),
                session_data_mb=round(in_datacentre, 3),
                files_saved=files,
                unsaved_keystrokes_held=unsaved,
                device_config_kb=DEVICE_CONFIG_KB,
                # Volatile memory holds this step's frame and nothing older.
                frames_in_ram_mb=round(ledger["volatile"], 3),
                pixels_down_mbps=s["pixels"],
                input_up_kbps=s["input"],
                round_trip_ms=s["rtt"],
                work_paused_seconds=paused,
                cycle_cost=s["cost"],
                # The drop step alone is classified, by the seconds it adds.
                drop_band=classify(s["paused"], WORKED) if s["phase"] == "drop" else None,
                **{name: s[name] for name in CALL_FIELDS if name in s},
            )
        )
    return states
