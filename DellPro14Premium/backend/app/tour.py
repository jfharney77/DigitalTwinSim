"""The narrated tour of the Dell Pro 14 Premium (PA14260) — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: ten beats
that move a camera across the management map, peel it from what is outside
the laptop to the host band and then to the always-on band beneath it, pin
the repair trace at the moments that carry the story, and narrate each one.
The frontend player owns the clock; nothing here knows about time, IO or
the web (AST-checked in ``tests/test_tour.py``, the same rule as
``engine.py``).

The signature beat is ``reached-below-the-os``: the technician is looking
at the laptop's real screen through the management engine while Windows is
not running. Every claim the scripts make is one the engine, the anatomy or
``tests/test_engine.py`` already makes; each beat's ``trace_cursor`` is the
step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model:

    0  outside the laptop, and the two shared pieces: the radio, the screen
    1  the host band: cores, memory, SSD, Windows, the 5G modem
    2  the always-on band: management engine, flash, EC, adapter, battery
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
from .models import LaptopAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "reached-below-the-os"

_EDGE = 0
_HOST = 1
_STANDBY = 2

_LAYER = {"outside": _EDGE, "shared": _EDGE, "host": _HOST, "standby": _STANDBY}


def layer_map(anatomy: LaptopAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its zone so a new region lands
    somewhere sensible without an edit here."""
    return {region.id: _LAYER[region.zone] for region in anatomy.regions}


def build_tour(anatomy: LaptopAnatomy) -> Tour:
    """The Pro 14 Premium tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    host_band = frame("wifi", "wwan", "cores", "memory", "windows", "ssd")
    laptop = frame("wifi", "panel")

    steps = [
        TourStep(
            id="two-ways-in",
            title="A laptop with two ways in",
            script=L(
                novice=(
                    "This is a company laptop, the Dell Pro 14 Premium, "
                    "drawn as a map of who can reach it. On the left is "
                    "the company: a technician's screen and a server. In "
                    "the middle is an ordinary home Wi-Fi router. On the "
                    "right is the laptop itself, on a kitchen table "
                    "somewhere, plugged into its charger. The laptop is "
                    "drawn as two bands. The top band is the computer its "
                    "owner uses. The bottom band is a second, tiny "
                    "computer that most people never learn is there. This "
                    "tour is about what that second computer is for, on "
                    "the morning the first one breaks."
                ),
                standard=(
                    "The Dell Pro 14 Premium (PA14260), Dell's flagship "
                    "commercial 14-inch for 2026, drawn as a management "
                    "map. Left: the IT console and the management server. "
                    "Middle: a remote worker's home router. Right: the "
                    "laptop, as two bands. The host band on top is the "
                    "processor, memory, SSD and Windows. The always-on "
                    "band below is the management engine and what powers "
                    "it. Two pieces of hardware span both bands, the "
                    "Wi-Fi card and the screen. The laptop is on AC, on "
                    "an ordinary working morning."
                ),
                expert=(
                    "PA14260 as a management map: console, server, home "
                    "router; host band over always-on band; radio and "
                    "panel span both. On AC."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_EDGE,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="in-band-ends-in-windows",
            title="The usual route ends inside Windows",
            script=L(
                novice=(
                    "Here is the top band, the everyday computer. Company "
                    "laptops are normally looked after by a small program "
                    "that runs inside Windows, called an agent. It reports "
                    "in over the Wi-Fi, installs updates and applies the "
                    "company's rules. It is a good system with one weak "
                    "spot: the agent is part of Windows. This morning it "
                    "is working normally, and it has just fetched an "
                    "update that needs a restart. Notice the 5G modem in "
                    "the corner of this band. It belongs to Windows too."
                ),
                standard=(
                    "The host band. Fleet management is normally in-band: "
                    "an agent inside Windows that checks in over the "
                    "network, reports inventory and installs updates. The "
                    "path it uses ends in Windows, and the twin counts "
                    "that as one operating-system hop. This morning the "
                    "agent pulls down an update that needs a restart. The "
                    "optional 5G modem sits in this band as well: Windows "
                    "drives it, and nothing below Windows can."
                ),
                expert=(
                    "Host band. In-band agent, path ends in the OS (1 OS "
                    "hop). Update staged. WWAN is host-only."
                ),
            ),
            camera=host_band,
            region_ids=["wifi", "windows"],
            layer_reveal=_HOST,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="windows-goes-dark",
            title="Windows does not come back",
            script=L(
                novice=(
                    "The laptop restarts and Windows fails to start. It "
                    "tries a few times and stops on a blue screen that "
                    "says it could not start correctly. The agent is part "
                    "of Windows, so it is gone too. From the company's "
                    "side the laptop has just fallen silent, and no "
                    "ordinary tool can reach it. For most laptops the "
                    "story ends here with a cardboard box, a courier, and "
                    "about a week without a computer."
                ),
                standard=(
                    "The restart ends in a boot loop and the Windows "
                    "automatic-repair screen; the fault is illustrative. "
                    "The agent lives inside the thing that broke, so "
                    "in-band reachability goes false and no path is "
                    "drawn. On a laptop with nothing else, the remaining "
                    "options are a box and a courier, which the twin "
                    "puts at about five working days (illustrative)."
                ),
                expert=(
                    "Boot loop; OS down, in-band dark. Without another "
                    "channel: ship it, ~5 working days (illustr.)."
                ),
            ),
            camera=host_band,
            region_ids=["ssd"],
            layer_reveal=_HOST,
            trace_cursor=1,
            duration_ms=24_000,
        ),
        TourStep(
            id="still-awake-on-ac",
            title="Off, and still awake",
            script=L(
                novice=(
                    "Now the bottom band. The user has held the power "
                    "button and the laptop looks dead. But the charger is "
                    "plugged in, and that keeps one small part awake: the "
                    "management engine, a tiny separate processor with "
                    "its own software. With Windows out of the way, it "
                    "takes over the Wi-Fi card, joins the home network "
                    "using a password it was given earlier, and calls out "
                    "to the company's server. This only works on the "
                    "charger. Switched off and unplugged, this band goes "
                    "dark as well, and the laptop cannot be reached."
                ),
                standard=(
                    "The always-on band. The host is off, and the "
                    "management engine is not: on AC, Intel's mobile "
                    "power policy keeps it awake in the off state. With "
                    "no Windows driver running, its firmware drives the "
                    "Intel Wi-Fi card directly, joins the home network "
                    "with the profile synchronized from Windows, and "
                    "holds an outbound tunnel (CIRA) to the management "
                    "server, so the home router needs no configuration. "
                    "The condition matters: off and on battery, the "
                    "engine is unpowered and the laptop is unreachable."
                ),
                expert=(
                    "S5 on AC: CSME up, owns the CNVi radio, CIRA "
                    "outbound. On DC in S5: dark."
                ),
            ),
            camera=frame("wifi", "csme", "me-flash", "ec", "ac-adapter", "battery"),
            region_ids=["wifi", "csme", "ac-adapter"],
            layer_reveal=_STANDBY,
            trace_cursor=2,
            duration_ms=30_000,
        ),
        TourStep(
            id="power-on-from-afar",
            title="A power button pressed from somewhere else",
            script=L(
                novice=(
                    "The technician can now see the laptop is reachable, "
                    "by this second route. They read what the small "
                    "computer knows, and then they press the power button "
                    "from miles away. The request goes to the management "
                    "engine, which passes it to the chip behind the real "
                    "power button, and the laptop starts. It is told to "
                    "start a small repair system that Windows keeps on "
                    "the same disk, and not to try the broken Windows "
                    "again."
                ),
                standard=(
                    "The technician reads the power state, inventory and "
                    "event log from the engine's firmware store, then "
                    "powers the laptop on. The management engine asks the "
                    "embedded controller for a power-on, with a boot "
                    "override to the Windows Recovery Environment (Intel "
                    "One-Click Recovery, WinRE target). WinRE is on the "
                    "SSD's recovery partition, so this path repairs and "
                    "does not re-image; network boot over HTTPS is "
                    "documented as wired-only, and this laptop has no "
                    "Ethernet port."
                ),
                expert=(
                    "Inventory from flash; power-on to WinRE via CSME to "
                    "EC. Local recovery partition; no HTTPS boot on Wi-Fi."
                ),
            ),
            camera=frame("csme", "me-flash", "ec", "ac-adapter", "battery", pad=3.0),
            region_ids=["csme", "ec"],
            layer_reveal=_STANDBY,
            trace_cursor=5,
            duration_ms=28_000,
        ),
        TourStep(
            id="the-consent-code",
            title="Six digits only the user can see",
            script=L(
                novice=(
                    "Before the technician is allowed to see the screen, "
                    "the laptop asks permission from the person sitting "
                    "at it. A six-digit number appears on the laptop's "
                    "screen. It is not sent to the technician. The user "
                    "reads it out over the phone, and only when the "
                    "technician types it in does the screen get shared. "
                    "That is the second and last thing the user has to "
                    "do. It also means this cannot be done to a laptop "
                    "with nobody at it."
                ),
                standard=(
                    "The technician requests the KVM session, and this "
                    "fleet's policy requires consent. The management "
                    "engine draws a six-digit code on the local display; "
                    "it never crosses the network, so the user reads it "
                    "out by phone. No session exists until it is entered. "
                    "Consent is mandatory in AMT's Client Control Mode "
                    "and a policy choice in Admin Control Mode. The cost "
                    "is that an unattended laptop cannot be repaired "
                    "this way."
                ),
                expert=(
                    "User-consent code on the local display, relayed by "
                    "voice. No KVM before it. Needs a person present."
                ),
            ),
            camera=frame("csme", "ec", "panel", pad=3.0),
            region_ids=["csme", "panel"],
            layer_reveal=_STANDBY,
            trace_cursor=6,
            duration_ms=26_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer (spec 29).
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The user is about to read out the code, and the "
                        "technician's session will open. Windows on this "
                        "laptop still will not start. What do you think "
                        "the technician will be able to see?"
                    ),
                    standard=(
                        "The code is about to be entered and the KVM "
                        "session will open, with Windows still unable to "
                        "boot. What does the technician see?"
                    ),
                    expert=(
                        "KVM session opens, OS down. What is on the "
                        "technician's screen?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "Nothing they can use. Sharing a screen is "
                            "done by a program inside Windows, so Windows "
                            "has to be repaired some other way first"
                        ),
                        standard=(
                            "Nothing usable: a remote screen needs "
                            "Windows running, so the repair has to happen "
                            "another way first"
                        ),
                        expert=(
                            "Nothing; remote screen needs the OS"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "A plain text screen from the small "
                            "management computer where commands can be "
                            "typed, but not the laptop's own screen"
                        ),
                        standard=(
                            "A text console served by the management "
                            "engine, not the laptop's own screen"
                        ),
                        expert=(
                            "An ME text console, not the panel"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "The laptop's real screen, showing the "
                            "Windows repair menu. The small management "
                            "computer copies the picture and passes on "
                            "the typing, and Windows plays no part"
                        ),
                        standard=(
                            "The laptop's real screen, showing the WinRE "
                            "menu, taken from the integrated graphics "
                            "below any operating system"
                        ),
                        expert=(
                            "The real panel at WinRE, tapped below the OS"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The technician sees the Windows repair menu, "
                        "called WinRE, on the laptop's real screen and "
                        "can work it. The small management computer takes "
                        "the picture from the laptop's built-in graphics "
                        "and feeds in the keyboard and mouse underneath "
                        "any operating system. The route on the map runs "
                        "from the Wi-Fi radio to the management computer "
                        "to the screen. The number of operating systems "
                        "on that route is zero, while Windows itself "
                        "still cannot be reached."
                    ),
                    standard=(
                        "The technician sees the WinRE menu on the "
                        "laptop's real screen and drives it, with the "
                        "picture taken from the integrated graphics by "
                        "the management engine and input injected below "
                        "any operating system. The path runs radio, "
                        "management engine, screen. Operating-system hops "
                        "on it: zero, while in-band reachability is "
                        "false."
                    ),
                    expert=(
                        "WinRE on the real screen via hardware KVM: "
                        "picture from integrated graphics, input injected "
                        "below the OS. Path radio, engine, screen; zero "
                        "OS hops."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Reached below the operating system",
            script=L(
                novice=(
                    "This is the moment the whole laptop is built for. "
                    "The technician is looking at the laptop's real "
                    "screen and using its real keyboard, from far away, "
                    "while Windows is not running at all. Follow the line "
                    "on the drawing. It comes in through the Wi-Fi card, "
                    "goes down to the management engine, and across to "
                    "the screen. It never touches Windows or the disk. "
                    "The technician picks the option to remove the bad "
                    "update and waits. It takes about twenty-five "
                    "minutes, the slowest part of the story, and it is "
                    "clumsier than working at a bench. The counter of "
                    "laptops posted back reads zero."
                ),
                standard=(
                    "The twin's one idea. The KVM session is open: the "
                    "technician sees the WinRE menu on the laptop's real "
                    "screen and drives it, with the picture taken from "
                    "the integrated graphics by the management engine "
                    "and input injected below any operating system. The "
                    "path runs radio, management engine, screen. "
                    "Operating-system hops on it: zero, counted from the "
                    "map's own path data, while in-band reachability is "
                    "false. The technician uninstalls the faulty update. "
                    "This is the longest stage, about 25 minutes "
                    "(illustrative), slower than a bench and days faster "
                    "than a courier. Devices shipped: zero."
                ),
                expert=(
                    "KVM into WinRE via CSME. 0 OS hops with the OS "
                    "down. ~25 min, max dwell. devicesShipped = 0."
                ),
            ),
            camera=laptop,
            region_ids=["wifi", "csme", "panel"],
            layer_reveal=_STANDBY,
            trace_cursor=7,
            duration_ms=36_000,
        ),
        TourStep(
            id="where-it-stops",
            title="Where this stops working",
            script=L(
                novice=(
                    "While the laptop restarts, look at three parts that "
                    "set the limits. First, the charger: switched off and "
                    "unplugged, the management engine has no power and "
                    "nobody can reach it. Second, the battery: it does "
                    "not keep the engine awake when the laptop is off, "
                    "because that would drain a laptop sitting in a bag. "
                    "Third, the 5G modem at the top: the engine cannot "
                    "use it. If this laptop's only connection had been "
                    "mobile data, it could not have been reached once "
                    "Windows broke. This second route needs power and a "
                    "Wi-Fi network it already knows."
                ),
                standard=(
                    "While Windows boots, the limits, which the engine "
                    "computes and the tests pin. Off and on battery, the "
                    "management engine is unpowered: reachability is "
                    "false. On cellular only, it is false as well, "
                    "because AMT has no path through the 5G modem; "
                    "in-band management works over 5G, out-of-band does "
                    "not. And the engine joins only Wi-Fi networks whose "
                    "profile it holds. The repair in this trace happened "
                    "because the laptop was on AC, on known Wi-Fi, with a "
                    "working SSD."
                ),
                expert=(
                    "Limits: S5 on DC unreachable; no AMT over WWAN; "
                    "known Wi-Fi profiles only; WinRE needs the SSD."
                ),
            ),
            camera=frame("wwan", "ac-adapter", "battery", "csme", pad=3.0),
            region_ids=["wwan", "ac-adapter", "battery"],
            layer_reveal=_STANDBY,
            trace_cursor=8,
            duration_ms=30_000,
        ),
        TourStep(
            id="the-label-on-the-card",
            title="The label on the card",
            script=L(
                novice=(
                    "One limit was settled before this laptop was ever "
                    "switched on. The small management computer only does "
                    "this job if the laptop was bought with vPro. Dell's "
                    "cheaper sibling, the Pro 14 Plus, was listed in fifteen "
                    "ready-made builds, and eleven carried the vPro label. "
                    "Two of them cost the same 2,015 dollars and list the "
                    "same processor, memory, disk and screen: one has the "
                    "label and one does not. On the one without, this "
                    "morning ends with a box."
                ),
                standard=(
                    "One condition was decided at purchase: vPro. On the Dell "
                    "Pro 14 Plus, 11 of the 15 configuration cards on Dell's "
                    "US page carried the label when read on 2026-12-11. Two "
                    "cards at $2,015.00 list the same processor, memory, SSD "
                    "and display, and only one has it. Run this repair on a "
                    "card without the label and no step below the operating "
                    "system has a channel: one laptop shipped. The label "
                    "names no tier, so check that it includes AMT's KVM."
                ),
                expert=(
                    "PB14250: 11/15 cards labelled vPro (2026-12-11). Two "
                    "matching $2,015 cards differ only in the label. Tier "
                    "unstated."
                ),
            ),
            camera=frame("wifi", "csme", "panel"),
            region_ids=["csme"],
            layer_reveal=_STANDBY,
            trace_cursor=8,
            duration_ms=28_000,
        ),
        TourStep(
            id="nothing-shipped",
            title="Handed back, nothing shipped",
            script=L(
                novice=(
                    "Windows is running again and the user signs in. The "
                    "technician closes the remote view, the small "
                    "computer notes the visit in its own log, and the "
                    "ordinary agent reports in as if nothing had "
                    "happened. The user made one phone call and read out "
                    "one number. Nobody travelled. About seventy minutes "
                    "passed. Laptops posted back: zero. The same morning "
                    "on a laptop without the second route would have "
                    "ended with a box and a week's wait."
                ),
                standard=(
                    "Windows is up, the KVM session is closed and "
                    "logged, and the agent checks in: the drawn path "
                    "ends in Windows again. Two user actions, about 70 "
                    "minutes from failure to hand-back (illustrative), "
                    "devices shipped zero. The same steps on a laptop "
                    "with no out-of-band channel ship one device. The "
                    "DellIDRAC twin shows the same always-on idea in a "
                    "server, with its own network port and its own "
                    "power; here it borrows the laptop's radio and "
                    "screen, and inherits the laptop's limits."
                ),
                expert=(
                    "In-band back. 2 user actions, ~70 min (illustr.), "
                    "0 shipped vs 1 without out-of-band."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_EDGE,
            trace_cursor=9,
            duration_ms=28_000,
        ),
    ]

    return Tour(
        id="pro14-premium-tour",
        title="A repair below the operating system",
        intro=L(
            novice=(
                "A guided walk through one remote repair of this laptop, "
                "narrated beat by beat. Sit back and watch, or pause and "
                "click anything to look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through an out-of-band repair. Watch it "
                "play, or pause and explore; Resume tour brings the camera "
                "back."
            ),
            expert="Narrated out-of-band repair. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: LaptopAnatomy) -> TourResponse:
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
