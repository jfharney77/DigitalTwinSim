"""The narrated tour of the Dell thin-client stack — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: ten beats
that move a camera across the map of the desk, the link and the datacentre,
peel it from the things you could point at to the services and then to
where things are stored, pin the session trace at the moments that carry
the story, and narrate each one. The frontend player owns the clock; nothing
here knows about time, IO or the web (AST-checked in ``tests/test_tour.py``,
the same rule as ``engine.py``).

The signature beat is ``nothing-on-the-endpoint``: the user saves a file,
the datacentre's counters move, and the device's does not. Every claim the
scripts make is one the engine, the anatomy or ``tests/test_engine.py``
already makes; each beat's ``trace_cursor`` is the step whose description
says the same thing. The exception is ``touch-limit-sets-the-watts``, a
side look at the box whose claim is :mod:`app.thermal`'s; it stays on the
boot step.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``StackAnatomy`` is unchanged:

    0  what you could point at: the monitor, the keyboard and mouse, the
       link, the desktop
    1  the software and services: ThinOS, Wyse Management Suite, the
       identity provider, the broker, the gateway
    2  where things are kept and run: the N150 and its memory, the flash,
       Secure Boot, the host servers, the profile and file storage
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourPhoto,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import StackAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "nothing-on-the-endpoint"

_SURFACE = 0
_SERVICES = 1
_STORES = 2

_LAYER_OF_KIND = {
    "display": _SURFACE, "input": _SURFACE, "link": _SURFACE, "desktop": _SURFACE,
    "os": _SERVICES, "wms": _SERVICES, "identity": _SERVICES,
    "broker": _SERVICES, "gateway": _SERVICES, "cloud": _SERVICES,
}


def layer_map(anatomy: StackAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    return {r.id: _LAYER_OF_KIND.get(r.kind, _STORES) for r in anatomy.regions}


#: What each tour photo shows, as region ids: a step may show a photo only
#: while it lights at least one of them (checked in ``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, tuple[str, ...]] = {
    "wyse-5070": ("secure-boot", "flash", "soc", "thinos"),
}


def _photos() -> list[TourPhoto]:
    """Licensed photographs, locked in ``photos.lock.json``; the strings are
    literals copied from ``scripts/fetch_images.py --show`` (docs/IMAGE_PIPELINE.md)."""
    return [
        TourPhoto(
            id="wyse-5070",
            url="/photos/wyse-5070-1600.webp",
            caption="A Dell Wyse 5070, an earlier Dell thin client from the same family, not the Pro Micro Thin Client this twin models. The box on the desk is this small because the desktop runs somewhere else.",
            credit="-stk · CC BY-SA 4.0 · Wikimedia Commons",
        ),
    ]


def build_tour(anatomy: StackAnatomy) -> Tour:
    """The thin-client tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="desk-and-far-side",
            title="A desk, a link, and somewhere else",
            script=L(
                novice=(
                    "This is a map of a thin-client desk and everything it "
                    "depends on. A thin client is a small computer whose "
                    "only job is to show a desktop that is running on a "
                    "bigger computer elsewhere. On the left is the desk: a "
                    "monitor, a keyboard and mouse, and Dell's Pro Micro "
                    "Thin Client. The tall strip in the middle is the "
                    "network. On the right is a datacentre or a cloud, "
                    "where the desktop really runs and where files are "
                    "kept. The box is switched off. Watch one counter "
                    "through this tour: how much of the user's data is "
                    "stored on the box. It starts at zero."
                ),
                standard=(
                    "A thin-client desk and what it depends on. Left of the "
                    "narrow strip is the desk: monitor, keyboard and mouse, "
                    "and a Dell Pro Micro Thin Client running ThinOS 10. "
                    "The strip is the network link. Right of it are the "
                    "control plane across the top and, below, the place "
                    "the desktop actually runs. The device is off, holding "
                    "an operating system image and a policy. The counter "
                    "to watch is user data on device, which starts at zero."
                ),
                expert=(
                    "Endpoint left, link, control plane and desktop estate "
                    "right. Device off. userDataOnDeviceMb = 0."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_SURFACE,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="verified-boot",
            photo_id="wyse-5070",
            title="Checked before it runs",
            script=L(
                novice=(
                    "We look inside the box. It has a small processor, a "
                    "little memory, and a small storage chip holding its "
                    "operating system, ThinOS. When the power button is "
                    "pressed, built-in software called the firmware checks "
                    "that the copy of ThinOS carries Dell's digital "
                    "signature, a seal that shows it has not been altered. "
                    "This check is called Secure Boot, and a copy that "
                    "fails it does not start. Only then does ThinOS load. "
                    "Nothing has used the network yet."
                ),
                standard=(
                    "Inside the device: an Intel N150 with 8 GB of memory, "
                    "a small flash module, and UEFI Secure Boot. On power "
                    "on the firmware verifies the signature on the ThinOS "
                    "10 image and runs it only if the check passes. Dell "
                    "says only images it has validated are applied, and "
                    "that ThinOS has no command shell or public API. The "
                    "link is still dark."
                ),
                expert=(
                    "Secure Boot verifies the signed ThinOS image, then "
                    "boots it from flash. No link traffic."
                ),
            ),
            camera=frame("thinos", "soc", "flash", "secure-boot"),
            region_ids=["secure-boot", "flash", "soc", "thinos"],
            layer_reveal=_SERVICES,
            trace_cursor=1,
            duration_ms=24_000,
        ),
        TourStep(
            id="touch-limit-sets-the-watts",
            title="No fan, so the case decides",
            script=L(
                novice=(
                    "The box has no fan. The heat from its processor has "
                    "to leave through the walls of the box itself. We do "
                    "not know from Dell what the case is made of, so we "
                    "modelled three possible cases. In all three, the "
                    "outside gets too warm to touch comfortably well "
                    "before the chip inside is in any danger. Put the box "
                    "behind a warm monitor and it can shed even less. "
                    "These are estimates from a model, not measurements "
                    "of the product."
                ),
                standard=(
                    "No fan: every watt leaves through the case. Dell's "
                    "pages that were read name no shell or vents, so the "
                    "desk page models three guesses at the box. In each "
                    "one the touch limit is reached at fewer watts than "
                    "Intel's junction limit. With an aluminium top, flat "
                    "in a 25 °C room, about 7.7 W; behind a monitor, "
                    "about 3.6 W. Every figure is an estimate from that "
                    "model."
                ),
                expert=(
                    "Passive: touch limit binds before T_j in all three "
                    "modelled shells. Al top 7.7 W flat, 3.6 W behind a "
                    "monitor at 25 °C (estimates)."
                ),
            ),
            camera=frame("thinos", "soc", "flash", "secure-boot"),
            region_ids=["soc"],
            layer_reveal=_SERVICES,
            trace_cursor=1,
            duration_ms=26_000,
        ),
        TourStep(
            id="check-in-to-wms",
            title="Asking the manager",
            script=L(
                novice=(
                    "The first thing ThinOS does with the network is "
                    "report to its manager, a console called Wyse "
                    "Management Suite, or WMS. An administrator uses WMS "
                    "to put devices into groups and give each group one "
                    "set of rules. The box asks whether its rules or its "
                    "software have changed. Today they have not. If there "
                    "were a new version of ThinOS or a security fix, it "
                    "would arrive now. WMS sets the box up and then steps "
                    "aside. It never carries anybody's desktop."
                ),
                standard=(
                    "ThinOS checks in to Wyse Management Suite (WMS), the "
                    "console that manages thin clients by group. The "
                    "device finds it through DHCP or DNS, identifies "
                    "itself, and compares its policy, packages and "
                    "firmware with what its group is assigned. Today "
                    "nothing has changed; an update would land here. WMS "
                    "is lit on this beat and no other: no session traffic "
                    "passes through it."
                ),
                expert=(
                    "WMS check-in: policy, packages, firmware current. "
                    "Control plane only."
                ),
            ),
            camera=frame("thinos", "link", "wms"),
            region_ids=["thinos", "link", "wms"],
            layer_reveal=_SERVICES,
            trace_cursor=2,
            duration_ms=24_000,
        ),
        TourStep(
            id="broker-names-the-desktop",
            title="Who are you, and which desktop is yours",
            script=L(
                novice=(
                    "The person signs in with a password and a security "
                    "key. ThinOS does not check these itself and does not "
                    "keep them. It sends them, encrypted, to the "
                    "organisation's identity service. Then a second "
                    "service, the connection broker, looks up which "
                    "desktop belongs to this person and sends back its "
                    "address. Think of the broker as a reception desk that "
                    "knows which room is yours. ThinOS can talk to brokers "
                    "from Citrix, Omnissa and Microsoft."
                ),
                standard=(
                    "Sign-in. The password and second factor go over an "
                    "encrypted connection to the identity provider, and "
                    "the connection broker named in the WMS policy returns "
                    "the address of the user's virtual desktop. ThinOS "
                    "carries clients for Citrix, Omnissa Horizon, Azure "
                    "Virtual Desktop and Windows 365. The broker makes the "
                    "introduction and steps back; nothing is stored on the "
                    "device."
                ),
                expert=(
                    "IdP verifies; the broker resolves the entitlement and "
                    "returns the desktop address."
                ),
            ),
            camera=frame("thinos", "link", "identity", "broker", "keyboard-mouse"),
            region_ids=["thinos", "keyboard-mouse", "link", "identity", "broker"],
            layer_reveal=_SERVICES,
            trace_cursor=3,
            duration_ms=24_000,
        ),
        TourStep(
            id="pixels-down-keys-up",
            title="Pixels down, keystrokes up",
            script=L(
                novice=(
                    "The desktop appears. It is a Windows session running "
                    "on a server on the right of the map. What reaches the "
                    "desk is only a picture of its screen, sent like a "
                    "video. When the person types, each key press travels "
                    "right, the program on the server adds a letter, and a "
                    "picture of the change travels back left, in about 28 "
                    "thousandths of a second here. A few thousand bits a "
                    "second go up and over a million come down. The "
                    "document being typed exists only on the far side."
                ),
                standard=(
                    "The display protocol is up and the user is typing. "
                    "Input goes up the link at about 12 kbit/s; the "
                    "gateway sends changed pixels down at about 1.2 "
                    "Mbit/s; the round trip is about 28 ms, all "
                    "illustrative. The device decodes and shows each "
                    "frame and holds one in memory, 8.3 MB for a 1920 x "
                    "1080 screen, which is volatile. The 1,800 keystrokes "
                    "typed so far are in the desktop session, in the "
                    "datacentre."
                ),
                expert=(
                    "Input ~12 kbit/s up, deltas ~1.2 Mbit/s down, ~28 ms "
                    "RTT (illustr.). State is datacentre-side."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["keyboard-mouse", "monitor", "thinos", "link", "gateway", "desktop"],
            layer_reveal=_SERVICES,
            trace_cursor=5,
            duration_ms=28_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The user has typed a document and is about to press "
                        "save. The thin client on the desk does have a small "
                        "amount of flash storage inside it. Where do you "
                        "expect the saved file to be written, and what will "
                        "the counter for user data kept on the device read "
                        "afterwards?"
                    ),
                    standard=(
                        "The user is about to save the document. The thin "
                        "client has a flash module. Where is the file written, "
                        "and what does user data on device read afterwards?"
                    ),
                    expert=(
                        "On save: where does the file land, and what does user "
                        "data on device read?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "The file is written to the thin client's flash "
                            "storage first, so the save is quick, and is then "
                            "copied up to the data centre. The counter shows "
                            "the size of the file."
                        ),
                        standard=(
                            "The file is written to the device's flash first "
                            "and then synchronised to the datacentre, so user "
                            "data on device reads about the size of the file."
                        ),
                        expert=(
                            "Flash first, then synced up; non-zero on device."
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "The program the user is working in runs in the "
                            "data centre, so it writes the file to the storage "
                            "beside the desktop, in the datacentre, and user "
                            "data on device reads 0."
                        ),
                        standard=(
                            "The application writes the file to the storage "
                            "beside the desktop, in the datacentre, and user "
                            "data on device reads 0."
                        ),
                        expert=(
                            "To the storage beside the desktop; user data on "
                            "device reads 0."
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "The file is kept in the thin client's memory for "
                            "as long as the session lasts, and it is written "
                            "to the data centre only when the user signs out."
                        ),
                        standard=(
                            "The file is held in the device's memory for the "
                            "session and written to the datacentre at "
                            "sign-out."
                        ),
                        expert=(
                            "Held in device RAM until sign-out."
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The save command travels up the link as input, like "
                        "any other key press. The application runs in the "
                        "datacentre, so it is the one that writes the file, "
                        "and it writes it to the storage beside the desktop. "
                        "Files saved reads 1, so work has clearly been done "
                        "and kept. User data on device reads 0, because every "
                        "one of those writes went to the far side of the link. "
                        "The device's flash storage is in view on the map and "
                        "does not light up."
                    ),
                    standard=(
                        "The command goes up the link as input, and the "
                        "application, which runs in the datacentre, writes the "
                        "file to the storage beside the desktop. Files saved "
                        "reads 1 and user data on device reads 0, because the "
                        "ledger routed every one of those writes to the far "
                        "side. The device's flash is in frame and is not lit."
                    ),
                    expert=(
                        "Save goes up as input; the application runs in the "
                        "datacentre and writes there. Files saved 1, user data "
                        "on device 0; flash not lit."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Nothing lives on the endpoint",
            script=L(
                novice=(
                    "The person presses save. On an ordinary computer the "
                    "file would now be written to the disk inside the "
                    "machine on the desk. Here the save command is two "
                    "more key presses sent across the network. The "
                    "program that receives them runs in the datacentre, "
                    "so the file is written there, on the storage beside "
                    "the desktop. Now read the counters. Files saved: "
                    "one. Data written in the datacentre: more than four "
                    "megabytes. User data on the box on the desk: zero. "
                    "The work is real and it is kept, and none of it is "
                    "here. The box's own storage chip, in the corner of "
                    "the picture, has not been touched."
                ),
                standard=(
                    "The user saves. The command goes up the link as "
                    "input, and the application, which runs in the "
                    "datacentre, writes the file to the storage beside "
                    "the desktop. Files saved reads one and session data "
                    "reads 4.3 MB, so work has demonstrably been done and "
                    "kept. User data on device reads zero. The engine's "
                    "ledger routed every write to the far side; the "
                    "device's flash is in frame and is not lit. Dell "
                    "states that ThinOS is designed to exclude local "
                    "files and user data."
                ),
                expert=(
                    "Save lands on the profile store: filesSaved 1, "
                    "sessionDataMb 4.3, userDataOnDeviceMb 0."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["keyboard-mouse", "link", "gateway", "desktop", "profile-store"],
            layer_reveal=_STORES,
            trace_cursor=6,
            duration_ms=36_000,
        ),
        TourStep(
            id="the-link-drops",
            title="The honest cost",
            script=L(
                novice=(
                    "The network stops. This is the real price of a thin "
                    "client. The screen freezes on the last picture, key "
                    "presses go nowhere, and for forty seconds in this "
                    "example the person cannot work, because the desk has "
                    "no programs or files of its own. But look right. The "
                    "desktop is still running on its server, with the "
                    "document open and 900 unsaved key presses in place. "
                    "The work is paused. It is not lost. When the network "
                    "returns, the same desktop comes back exactly as it "
                    "was."
                ),
                standard=(
                    "The link drops, and the tour stays here longest "
                    "because this is the cost. Pixels and input fall to "
                    "zero, the monitor holds the last frame, and work is "
                    "paused for 40 seconds (illustrative) with no local "
                    "fallback. On the far side the session is marked "
                    "disconnected and keeps running on the hosts, the 900 "
                    "unsaved keystrokes held in the open document. "
                    "Nothing is lost, and the broker reattaches the same "
                    "session when the link returns."
                ),
                expert=(
                    "Link down 40 s (illustr.): paused, no fallback. "
                    "Session disconnected, alive, 900 unsaved held."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["monitor", "thinos", "desktop", "hosts"],
            layer_reveal=_STORES,
            trace_cursor=8,
            duration_ms=30_000,
        ),
        TourStep(
            id="the-plug-is-pulled",
            title="Power cut, mid-sentence",
            script=L(
                novice=(
                    "Later, someone trips over the power cable. The box "
                    "goes dark at once, with 900 key presses still "
                    "unsaved. On an ordinary computer that writing would "
                    "be gone. Here the box loses only the picture it was "
                    "holding in its memory. The desktop on the server "
                    "does not notice a difference between a dead box and "
                    "a dead network. It is marked disconnected and kept, "
                    "document open. The person can sign in at any other "
                    "thin client and carry on from the same word."
                ),
                standard=(
                    "A hard power loss with 900 keystrokes unsaved. The "
                    "device's memory clears, taking the 8.3 MB frame, "
                    "which was all it held of the user's work. Its flash "
                    "had nothing to lose. In the datacentre the session "
                    "goes to disconnected and stays on the hosts with the "
                    "document open; the saved file and the session data "
                    "are untouched. The broker will hand that session to "
                    "the user at any other device."
                ),
                expert=(
                    "Power loss: the frame is gone; the session persists "
                    "disconnected with 900 unsaved."
                ),
            ),
            camera=frame("gateway", "desktop", "hosts", "profile-store", "link"),
            region_ids=["desktop", "hosts", "profile-store"],
            layer_reveal=_STORES,
            trace_cursor=10,
            duration_ms=26_000,
        ),
        TourStep(
            id="what-is-left",
            title="What the device holds afterwards",
            script=L(
                novice=(
                    "Step back and look at the whole map once more. The "
                    "box on the desk holds a copy of ThinOS and the same "
                    "small set of rules from the management console, "
                    "exactly what it held at the start. A stolen box "
                    "gives a thief no documents. A broken one is swapped "
                    "for another. Everything that mattered is on the "
                    "right: one saved file and a desktop still holding "
                    "the unsaved writing. The price was the forty seconds "
                    "when the network was down, and a small delay on "
                    "every key press."
                ),
                standard=(
                    "The whole map again. The device's flash holds the "
                    "ThinOS image and 240 KB of WMS policy, as at step "
                    "zero, and user data on device read zero on every "
                    "step. The session's product is all on the right: one "
                    "file, 4.5 MB of session data, a disconnected desktop "
                    "with 900 unsaved keystrokes. The bill was latency on "
                    "every keystroke and 40 seconds paused. The Dell Pro "
                    "Max Plus twin in this repo makes the opposite "
                    "choice: everything stays on the device."
                ),
                expert=(
                    "Device = step 0: image + 240 KB config, 0 user data. "
                    "Datacentre holds everything. Cost: latency, 40 s."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["flash", "desktop", "profile-store"],
            layer_reveal=_SURFACE,
            trace_cursor=11,
            duration_ms=28_000,
        ),
    ]

    return Tour(
        id="thin-client-tour",
        title="A session on a device that keeps nothing",
        intro=L(
            novice=(
                "A guided walk through one working session on a thin "
                "client, narrated beat by beat. Sit back and watch, or "
                "pause and click anything to look closer; the tour waits "
                "for you."
            ),
            standard=(
                "A narrated walk through one thin-client session. Watch it "
                "play, or pause and explore; Resume tour brings the camera "
                "back."
            ),
            expert="Narrated session trace. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=_photos(),
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: StackAnatomy) -> TourResponse:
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
