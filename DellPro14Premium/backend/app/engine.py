"""Pure repair engine for the Dell Pro 14 Premium (PA14260).

``simulate()`` returns the deterministic trace of one remote repair: an
update breaks Windows, the user powers the laptop off, IT reaches the
management engine out-of-band, powers the laptop on into the recovery
environment, gets consent, repairs it over KVM, and hands it back. Same
purity rule as every twin in this repo: no FastAPI, no IO, no timers, no
randomness — the frontend owns the playback clock.

The minutes are illustrative; the reachability is computed. ``reachable()``
is the truth table for which management channel can carry an action, from
host power, AC, operating-system state, network kind and whether the laptop
was provisioned for Intel AMT. Each step states what it *needs* (nothing,
any management channel, or control below the operating system), and
``channel_for()`` picks the channel. A step whose need no channel can meet
is a laptop in a box: ``shipments()`` counts those, for this laptop
(``devicesShipped``, which exists to be zero) and for the same steps on a
laptop with no out-of-band channel (``shippedWithoutOob``).

``simulate(model=..., config=...)`` runs the same ten steps for a Dell Pro
14 Plus (PB14250) configuration from ``models_catalog.py``. A card with no
vPro label has no AMT, so no step that needs control below the operating
system can be served, and the laptop is shipped (``plus_steps.py``).

``os_hops()`` counts the hops of a management path that are Windows or the
SSD it lives on, from the path data in the anatomy.
"""

from __future__ import annotations

from .anatomy import ANATOMY
from .encrypted_steps import encrypted_steps
from .leveling import L
from .models import LaptopConfig, RepairState
from .models_catalog import DEFAULT_MODEL, PLUS_MODEL, config_by_id
from .plus_steps import boxed_steps, plus_poweron_description

#: The alternative, in working days: box, courier, bench, courier. Illustrative.
SHIP_ROUND_TRIP_DAYS = 5.0

#: Region kinds that are the operating system or the disk it lives on.
OS_KINDS = ("os", "storage")

#: Phases in which IT acts below the operating system.
OOB_PHASES = ("connect", "poweron", "consent", "repair", "reboot")

_KIND = {r.id: r.kind for r in ANATOMY.regions}
_PATHS = {p.id: p for p in ANATOMY.paths}

#: The laptop as deployed: provisioned for AMT, on its charger, on home Wi-Fi.
FLEET = dict(provisioned=True, on_ac=True, network="wifi")


#: Networks the management engine can be reached over. Wired was added after
#: reading, for the Pro 14 Plus (2026-12-11): Dell's owner's manual lists an
#: Intel I219-LM controller "for vPRO configurations" (I219-V otherwise),
#: Intel's product page marks the I219-LM as supported under vPro, and Intel's
#: AMT developer guide describes AMT on a shared Intel Ethernet adapter, with
#: the same AC rule in sleep and off. None of the three says in one sentence
#: "AMT works over this laptop's port": that is the twin's reading of them.
OOB_NETWORKS = ("wifi", "ethernet")
IN_BAND_NETWORKS = ("wifi", "cellular", "ethernet")


def reachable(
    *,
    provisioned: bool,
    host_on: bool,
    os_running: bool,
    on_ac: bool,
    network: str,
    vpro: bool = True,
) -> tuple[bool, bool]:
    """(in-band, out-of-band) reachability.

    In-band needs Windows running and any network Windows can use, cellular
    included. Out-of-band needs a vPro machine with AMT provisioned, Wi-Fi or
    Ethernet (the management engine cannot drive the 5G modem), and power to
    the engine: the host being on, or AC when it is off (Intel's mobile power
    policy). ``network="ethernet"`` is a property of the deployment; whether a
    build has an RJ45 port at all is in ``models_catalog.py``."""
    in_band = os_running and network in IN_BAND_NETWORKS
    out_of_band = (
        vpro and provisioned and network in OOB_NETWORKS and (host_on or on_ac)
    )
    return in_band, out_of_band


def channel_for(need: str, in_band: bool, out_of_band: bool) -> str | None:
    """The channel that serves a step's need; ``None`` means nothing can.

    ``need`` is "none", "manage" (anything a management tool does; in-band
    is preferred when Windows is up) or "below-os" (power control and the
    pre-boot screen, which only the out-of-band channel has)."""
    if need == "none":
        return "none"
    if need == "manage" and in_band:
        return "in-band"
    if out_of_band:
        return "out-of-band"
    return None


def os_hops(path_id: str | None) -> int:
    """Hops of a management path that are Windows or its disk."""
    if path_id is None:
        return 0
    return sum(1 for hop in _PATHS[path_id].hops if _KIND[hop] in OS_KINDS)


def _steps() -> list[dict]:
    """The repair as a list of stretches, before reachability is computed."""
    oob_control = ["it-console", "mgmt-server", "home-router", "wifi", "csme"]
    host_hw = ["cores", "memory", "ssd"]
    return [
        dict(
            phase="working",
            label="An ordinary morning — managed through Windows",
            description=L(
                novice=(
                    "It is a normal working morning at someone's kitchen "
                    "table. The laptop is on its charger, Windows is "
                    "running, and a small program inside Windows, the "
                    "management agent, is quietly talking to the company's "
                    "server over the home Wi-Fi. This is how nearly all "
                    "company laptops are looked after: the agent reports "
                    "what is installed and fetches updates. The line on "
                    "the drawing shows that route, ending inside Windows. "
                    "This morning the agent fetches an update that will "
                    "need a restart. Notice the block at the bottom, the "
                    "management engine. It is awake too, and nobody is "
                    "using it yet."
                ),
                plain=(
                    "A normal morning. The laptop is on AC, Windows is up, "
                    "and the management agent inside Windows is checking "
                    "in with the company's server over the home Wi-Fi. "
                    "This is in-band management: it travels the same "
                    "network path as everything else Windows does, and it "
                    "ends inside Windows. The agent downloads an update "
                    "that needs a restart. The management engine in the "
                    "bottom band is powered and idle."
                ),
                standard=(
                    "A working morning, managed the ordinary way. The "
                    "laptop is on AC at a remote worker's home, Windows 11 "
                    "is running, and the in-band agent checks in with the "
                    "management server over the home Wi-Fi and pulls down "
                    "an update that needs a restart. The drawn path is the "
                    "in-band one: console, server, router, radio, Windows. "
                    "Its last hop is the operating system, and the hop "
                    "counter says so. The management engine is powered and "
                    "provisioned, with nothing to do: while Windows owns "
                    "the radio, the engine's traffic passes through the "
                    "Windows Wi-Fi driver."
                ),
                technical=(
                    "S0, AC, Windows up. In-band agent check-in over home "
                    "Wi-Fi; a quality update is staged pending restart. "
                    "Active path in-band, osHopsOnPath = 1. CSME on, AMT "
                    "provisioned (Admin Control Mode, Wi-Fi profile "
                    "synced), idle; host owns the CNVi radio."
                ),
                expert=(
                    "S0/AC, in-band check-in, update staged. Path ends in "
                    "the OS (1 OS hop). AMT idle."
                ),
            ),
            active_regions=[
                "it-console", "mgmt-server", "home-router", "wifi", "windows",
                *host_hw, "panel", "csme", "ac-adapter",
            ],
            host_state="running", os_running=True, host_on=True,
            need="manage", path="in-band", kvm=False, user=0,
            duration=5, cost=1,
        ),
        dict(
            phase="failure",
            label="The update restarts the laptop into a boot loop",
            description=L(
                novice=(
                    "The laptop restarts to finish the update, and Windows "
                    "does not come back. It tries, fails, tries again, and "
                    "ends on a blue screen saying it could not start "
                    "correctly. Look at the drawing: the line from IT has "
                    "vanished. The agent that IT relies on lives inside "
                    "Windows, and Windows is not running, so from the "
                    "company's side this laptop has simply gone quiet. "
                    "Without anything else, the next step would be a "
                    "cardboard box and a courier. The small block at the "
                    "bottom is still lit."
                ),
                plain=(
                    "The restart goes wrong. Windows fails to boot several "
                    "times and stops at its automatic-repair screen. The "
                    "in-band agent never starts, so the in-band path is "
                    "gone: nothing drawn reaches the laptop. The cause "
                    "here is a bad update (an illustrative fault). The "
                    "management engine is still powered, because the host "
                    "is still on, but nobody has asked it for anything."
                ),
                standard=(
                    "The laptop restarts to apply the update and comes "
                    "back in a boot loop: several failed starts, then the "
                    "Windows automatic-repair screen. The fault is "
                    "illustrative, a driver in the update that stops the "
                    "boot. What matters is what it does to management. The "
                    "agent lives inside the thing that broke, so in-band "
                    "reachability goes false and no path is drawn. Every "
                    "tool that reaches the laptop through Windows is now "
                    "blind to it. The management engine is unaffected; it "
                    "does not boot from the SSD and does not load Windows "
                    "drivers."
                ),
                technical=(
                    "Restart into a boot loop, then the automatic-repair "
                    "screen (illustrative fault: a boot-critical driver in "
                    "the update). OS down: inBandReachable false, no "
                    "active path. Host still in S0, so the CSME is up; "
                    "out-of-band is reachable and unused."
                ),
                expert=(
                    "Boot loop. OS down, in-band dark. S0, CSME up, "
                    "out-of-band idle."
                ),
            ),
            active_regions=[*host_hw, "panel", "csme", "ac-adapter"],
            host_state="boot-failed", os_running=False, host_on=True,
            need="none", path=None, kvm=False, user=0,
            duration=12, cost=2,
        ),
        dict(
            phase="off",
            label="The user powers it off and calls the help desk",
            description=L(
                novice=(
                    "The person gives up, holds the power button until the "
                    "laptop goes dark, and phones the help desk. That call "
                    "is the first of only two things they will have to do. "
                    "The laptop now looks completely off: black screen, no "
                    "fan, nothing. It is not quite off. The charger is "
                    "still plugged in, so the small management computer at "
                    "the bottom still has power. With Windows out of the "
                    "way it takes over the Wi-Fi card itself, joins the "
                    "home network using the password it was given earlier, "
                    "and makes an outgoing call to the company's server. "
                    "Had the laptop been unplugged, this is the point "
                    "where it would have gone truly silent."
                ),
                plain=(
                    "The user holds the power button and calls the help "
                    "desk: user action one. The host is off. Because the "
                    "laptop is on AC, the management engine stays awake. "
                    "It now drives the Wi-Fi card directly, joins the home "
                    "network with the profile that was synchronized from "
                    "Windows, and keeps an outbound connection open to the "
                    "management server. Nothing in the host band is lit. "
                    "On battery this step would end differently: off and "
                    "unplugged, the engine is unpowered and unreachable."
                ),
                standard=(
                    "The user holds the power button and calls the help "
                    "desk, the first of two things they do. The host is "
                    "off (S5) and nothing in the host band is lit. The "
                    "always-on band is, because the laptop is on AC: "
                    "Intel's power policy for mobile systems keeps the "
                    "management engine awake in the off state on AC only. "
                    "With no Windows driver running, the engine's firmware "
                    "drives the Intel radio itself, joins the home network "
                    "with the profile synchronized from Windows, and holds "
                    "its CIRA tunnel (Client Initiated Remote Access) to "
                    "the management server. The laptop made that call "
                    "outward, so the home router needed no configuration. "
                    "Holding this tunnel with the host off is the part "
                    "real deployments report as fragile; the twin shows "
                    "the documented behaviour of a correctly provisioned "
                    "laptop."
                ),
                technical=(
                    "Forced power-off to S5; user calls the help desk "
                    "(userActions = 1). On AC the CSME stays up under the "
                    "mobile power policy (ME wake in S3, S4-5 on AC only), "
                    "takes the CNVi radio, associates with the synced "
                    "profile, DHCP, and keeps CIRA up over TLS. Host band "
                    "dark. outOfBandReachable true; computed false for the "
                    "same state on battery."
                ),
                expert=(
                    "S5 on AC. CSME owns the radio, CIRA up. Host dark. "
                    "On DC this would be unreachable."
                ),
            ),
            active_regions=["mgmt-server", "home-router", "wifi", "csme", "ac-adapter"],
            host_state="off", os_running=False, host_on=False,
            need="none", path=None, kvm=False, user=1,
            duration=20, cost=2,
        ),
        dict(
            phase="connect",
            label="IT finds the laptop reachable out-of-band",
            description=L(
                novice=(
                    "A technician opens the laptop's record. The usual "
                    "status says it has not been heard from. A second "
                    "status says something different: its management "
                    "engine is connected. A new line appears on the "
                    "drawing, running from the technician through the "
                    "server, the router and the Wi-Fi card, and ending at "
                    "the small block at the bottom of the laptop, not at "
                    "Windows. The two ends prove who they are to each "
                    "other over an encrypted link before anything else "
                    "is allowed. This is what out-of-band means: a route "
                    "that does not go through the operating system."
                ),
                plain=(
                    "The technician looks the laptop up. In-band: silent. "
                    "Out-of-band: connected. The console opens a session "
                    "to the management engine down the tunnel the engine "
                    "itself opened, and the two ends authenticate to "
                    "each other over TLS. The path now drawn ends at the "
                    "management engine and the embedded controller. It "
                    "contains no Windows and no SSD, and the hop counter "
                    "reads zero."
                ),
                standard=(
                    "The technician opens the laptop's record: the agent "
                    "has gone quiet, and the management engine is "
                    "connected. The console opens an AMT session through "
                    "the management server and down the CIRA tunnel, over "
                    "TLS, each end authenticated to the other. The path drawn is "
                    "the out-of-band control path: console, server, "
                    "router, radio, management engine, embedded "
                    "controller. The hop counter for the operating system "
                    "reads zero, and it is counted from that list, not "
                    "asserted. On a laptop with no out-of-band channel the "
                    "same request has nowhere to go, and the second "
                    "counter, shipped without out-of-band, becomes one "
                    "here."
                ),
                technical=(
                    "AMT session via the management server over CIRA, "
                    "TLS, both ends authenticated. Active path oob-control; osHopsOnPath = 0 "
                    "from the path data. Need is below-OS (host is in S5), "
                    "so channel_for() returns out-of-band; with "
                    "provisioned = false it returns none and "
                    "shippedWithoutOob increments."
                ),
                expert=(
                    "AMT over CIRA, TLS. Path oob-control, 0 OS hops. "
                    "Counterfactual ships here."
                ),
            ),
            active_regions=[*oob_control, "ac-adapter"],
            host_state="off", os_running=False, host_on=False,
            need="below-os", path="oob-control", kvm=False, user=1,
            duration=1, cost=2,
        ),
        dict(
            phase="connect",
            label="Reading the machine from its firmware",
            description=L(
                novice=(
                    "Before touching anything, the technician asks the "
                    "small computer what it knows. It answers from its own "
                    "memory chip, not from the disk: the laptop is "
                    "switched off, the charger is connected, here is the "
                    "list of parts fitted, and here is a short log of "
                    "recent power-ons and restarts. That is enough to "
                    "confirm it is the right laptop and that it is safe "
                    "to switch on. It is not enough to say what is wrong "
                    "with Windows, because this little computer cannot "
                    "read Windows' own records. For that, the technician "
                    "needs to see the screen."
                ),
                plain=(
                    "The technician reads what the management engine "
                    "holds in the firmware flash: power state (off, on "
                    "AC), hardware inventory, and AMT's event log. This "
                    "comes from the firmware's own store, so it is "
                    "available with the SSD untouched. It identifies the "
                    "machine and shows it is safe to power on. It does "
                    "not explain a Windows boot failure, because the log "
                    "holds firmware-level events, not Windows' own. The "
                    "next step is to look at the screen."
                ),
                standard=(
                    "First, read before acting. The management engine "
                    "answers from the firmware flash: power state off, AC "
                    "present, the hardware inventory, and AMT's event log "
                    "of platform-level events. None of this touches the "
                    "SSD, which is why the flash region lights and the "
                    "host band stays dark. It is a narrower view than a "
                    "server's management controller gives (the DellIDRAC "
                    "twin has sensors, a lifecycle log and its own network "
                    "port), and it does not diagnose a Windows boot "
                    "failure: the firmware does not read Windows' logs. "
                    "What it settles is that this is the right machine, "
                    "powered, and safe to start."
                ),
                technical=(
                    "Read power state (S5, AC), hardware inventory and the "
                    "AMT event log from the CSME's flash store over "
                    "oob-control. No host rail up, SSD not read. "
                    "Firmware-level events only; no OS diagnosis. What the "
                    "log records for an OS boot loop on this platform is "
                    "not something the twin claims."
                ),
                expert=(
                    "Inventory + event log from flash; host dark. No OS "
                    "diagnosis from firmware."
                ),
            ),
            active_regions=[*oob_control, "me-flash", "ac-adapter"],
            host_state="off", os_running=False, host_on=False,
            need="below-os", path="oob-control", kvm=False, user=1,
            duration=3, cost=2,
        ),
        dict(
            phase="poweron",
            label="Remote power-on, steered into recovery",
            description=L(
                novice=(
                    "Now the technician presses the power button from "
                    "miles away. The request travels down the same line "
                    "to the small computer, which passes it to the chip "
                    "that sits behind the real power button, and the "
                    "laptop starts exactly as if a finger had pressed it. "
                    "There is one extra instruction attached: do not try "
                    "to start the broken Windows again. Start the small "
                    "repair system instead, which Windows keeps in a "
                    "separate corner of the same disk for moments like "
                    "this. The screen lights up in front of a surprised "
                    "user."
                ),
                plain=(
                    "The technician sends a power-on with a boot "
                    "override: start the Windows Recovery Environment "
                    "(WinRE), not Windows. The management engine asks the "
                    "embedded controller to bring up the host, and the "
                    "laptop starts as if the button had been pressed. "
                    "WinRE is a small repair system on its own partition "
                    "of the SSD, so the disk has to be working. Booting a "
                    "repair image from the network would avoid that, but "
                    "the documentation read for this twin describes that "
                    "option as wired-only, and this laptop has no "
                    "Ethernet port."
                ),
                standard=(
                    "The technician powers the laptop on, with a boot "
                    "override. The command goes down the out-of-band "
                    "control path; the management engine asks the "
                    "embedded controller for a power-on, and the host "
                    "rails come up as they would for a finger on the "
                    "button. The override is Intel One-Click Recovery "
                    "with the Windows Recovery Environment (WinRE) as its "
                    "target, so firmware starts the repair system on the "
                    "SSD's recovery partition and the broken installation "
                    "is not attempted again. The honest limit is in that "
                    "sentence: WinRE lives on the same SSD. One-Click "
                    "Recovery can also boot an image over HTTPS, which "
                    "would survive a dead disk, but the toolkit "
                    "documentation read for this twin lists HTTPS boot as "
                    "wired-only, and the Pro 14 Premium has no RJ45. So "
                    "this trace repairs; it does not re-image."
                ),
                technical=(
                    "AMT power-on with boot override to WinRE (One-Click "
                    "Recovery, WinRE target) over oob-control; CSME to EC, "
                    "host S5 to S0, firmware boots the recovery partition. "
                    "HTTPS-boot target not used: documented wired-only "
                    "(DMT 2.27), and the chassis has no RJ45. Depends on a "
                    "working SSD."
                ),
                expert=(
                    "Power-on to WinRE (OCR). CSME to EC, S5 to S0. Local "
                    "recovery partition; no HTTPS boot over Wi-Fi."
                ),
            ),
            active_regions=[*oob_control, "ec", *host_hw, "panel", "ac-adapter"],
            host_state="recovery", os_running=False, host_on=True,
            need="below-os", path="oob-control", kvm=False, user=1,
            duration=2, cost=2,
        ),
        dict(
            phase="consent",
            label="A six-digit code on the screen — the user consents",
            description=L(
                novice=(
                    "The technician asks to see the screen, and the "
                    "laptop does not simply allow it. A six-digit number "
                    "appears on the laptop's own screen, put there by the "
                    "small management computer. The technician cannot see "
                    "that number; only a person sitting at the laptop "
                    "can. The user reads it out over the phone, the "
                    "technician types it in, and only then is the screen "
                    "shared. This is the second and last thing the user "
                    "has to do. It means nobody can watch this screen "
                    "from far away without someone in the room agreeing "
                    "to it."
                ),
                plain=(
                    "The technician requests remote control. This fleet's "
                    "policy requires user consent for that, so the "
                    "management engine draws a six-digit code on the "
                    "laptop's screen. The code is not sent over the "
                    "network; the user reads it to the technician on the "
                    "phone: user action two. Until the right code is "
                    "entered no remote-control session exists. The price "
                    "of this safeguard is that a consent-required repair "
                    "needs a person at the laptop."
                ),
                standard=(
                    "The technician asks for the KVM session, and policy "
                    "interposes. AMT can require user consent for "
                    "redirection: the management engine draws a six-digit "
                    "code on the local display, and the session opens "
                    "only when the technician enters it. The code never "
                    "crosses the network, so it proves a person is in "
                    "front of the machine and agrees. The user reads it "
                    "out, the second and last thing they do. Consent is "
                    "mandatory in AMT's Client Control Mode and a policy "
                    "choice in Admin Control Mode; this fleet keeps it on "
                    "for KVM, which is the twin's configuration, not a "
                    "Dell default it can cite. The cost is plain: "
                    "unattended repair of a laptop nobody is sitting at "
                    "is not possible under this policy."
                ),
                technical=(
                    "KVM redirection requested; user-consent policy (KVM "
                    "only, Admin Control Mode) makes the CSME render a "
                    "six-digit code on the local display. Out-of-band "
                    "voice relay, userActions = 2. kvmSessionOpen stays "
                    "false on this step. Path oob-kvm, terminating at the "
                    "panel."
                ),
                expert=(
                    "User-consent code on the local display; read out by "
                    "the user. KVM not yet open."
                ),
            ),
            active_regions=[
                "it-console", "mgmt-server", "home-router", "wifi", "csme",
                "panel", *host_hw, "ac-adapter",
            ],
            host_state="recovery", os_running=False, host_on=True,
            need="below-os", path="oob-kvm", kvm=False, user=2,
            duration=1, cost=2,
        ),
        dict(
            phase="repair",
            label="The screen below the operating system — the repair",
            description=L(
                novice=(
                    "Now the technician sees precisely what the user "
                    "sees: the blue repair menu, live, and can move "
                    "through it with their own keyboard and mouse. This "
                    "is not an ordinary screen-sharing program, because "
                    "those run inside Windows and Windows is not running. "
                    "The picture is taken straight from the laptop's "
                    "graphics hardware by the small management computer. "
                    "The technician chooses the option to remove the "
                    "latest update and waits while it is taken out. This "
                    "is the slowest part of the whole story, about "
                    "twenty-five minutes, done over a home Wi-Fi "
                    "connection. It is slower and clumsier than working "
                    "at a bench. It is also several days faster than the "
                    "post."
                ),
                plain=(
                    "The KVM session is open. The technician sees the "
                    "recovery menu and drives it with their own keyboard "
                    "and mouse. The picture comes from the integrated "
                    "graphics by way of the management engine, and the "
                    "keystrokes go in below any operating system, so it "
                    "works on a recovery menu or a firmware setup screen "
                    "as well as on a desktop. The technician uninstalls "
                    "the latest update from WinRE and lets it finish. "
                    "This takes about 25 minutes (illustrative) and is "
                    "the longest step. Windows and its agent play no part "
                    "in carrying the session."
                ),
                standard=(
                    "The session opens, and this is the twin's one idea "
                    "made visible. The technician is looking at the "
                    "laptop's real screen, the WinRE menu, through AMT's "
                    "hardware KVM: the management engine takes the "
                    "picture from the integrated graphics output and "
                    "injects keyboard and mouse input below any operating "
                    "system. The drawn path ends at the screen and "
                    "keyboard and passes through neither Windows nor the "
                    "SSD; the hop counter reads zero while the operating "
                    "system is, by any in-band measure, unreachable. The "
                    "technician uninstalls the latest quality update from "
                    "the recovery menu and waits for it to finish. This "
                    "is the longest stage, about 25 minutes "
                    "(illustrative), and the honest cost: one skilled "
                    "person working through a remote screen over somebody "
                    "else's home Wi-Fi, slower than a bench. The "
                    "alternative it replaces is measured in days."
                ),
                technical=(
                    "KVM open over oob-kvm: frames from the integrated "
                    "graphics via the CSME, input injected pre-OS. "
                    "Technician runs 'uninstall latest quality update' in "
                    "WinRE. ~25 min (illustrative), unique max cycleCost. "
                    "osHopsOnPath = 0 with inBandReachable false. WinRE "
                    "itself runs from the SSD; the management path does "
                    "not traverse it."
                ),
                expert=(
                    "KVM into WinRE, update rolled back. ~25 min, max "
                    "dwell. 0 OS hops; in-band dark."
                ),
            ),
            active_regions=[
                "it-console", "mgmt-server", "home-router", "wifi", "csme",
                "panel", *host_hw, "ac-adapter",
            ],
            host_state="recovery", os_running=False, host_on=True,
            need="below-os", path="oob-kvm", kvm=True, user=2,
            duration=25, cost=5,
            removes_update=True,
        ),
        dict(
            phase="reboot",
            label="Remote restart — Windows boots",
            description=L(
                novice=(
                    "The update is out. The technician restarts the "
                    "laptop from the repair menu and keeps watching. "
                    "Because the picture comes from underneath Windows, "
                    "the view does not drop when the laptop restarts: the "
                    "technician sees the Dell logo, the spinning dots, "
                    "and then the sign-in screen, the same as the user "
                    "does. Windows is starting but its agent has not "
                    "reported in yet, so for these few minutes the "
                    "management computer is still the only way in."
                ),
                plain=(
                    "The technician restarts the laptop and stays "
                    "connected. A KVM session below the operating system "
                    "survives the restart, so the technician watches the "
                    "firmware logo, the Windows boot and the sign-in "
                    "screen arrive. Windows is booting, not yet up: the "
                    "agent has not checked in, in-band is still "
                    "unreachable, and the path drawn is still the "
                    "out-of-band one."
                ),
                standard=(
                    "With the update removed, the technician restarts the "
                    "laptop and watches it come up. An in-band remote "
                    "desktop would have dropped at this moment; the KVM "
                    "session, served from below the operating system, "
                    "carries on through the firmware logo and the Windows "
                    "boot to the sign-in screen. As the Windows Wi-Fi "
                    "driver loads, the host takes the radio back and the "
                    "engine's traffic passes through the driver again, "
                    "which Intel documents as the normal handover. Until "
                    "the agent checks in, in-band reachability stays "
                    "false and the out-of-band path is the only one "
                    "drawn."
                ),
                technical=(
                    "Reset from WinRE; KVM persists across the reset. "
                    "Firmware, boot manager, Windows boot. Radio control "
                    "returns to the host driver on load. Host state "
                    "booting, osRunning false until agent check-in; path "
                    "oob-kvm."
                ),
                expert=(
                    "Reset; KVM persists through boot. Radio back to the "
                    "host driver. In-band not yet up."
                ),
            ),
            active_regions=[
                "it-console", "mgmt-server", "home-router", "wifi", "csme",
                "panel", *host_hw, "windows", "ac-adapter",
            ],
            host_state="booting", os_running=False, host_on=True,
            need="below-os", path="oob-kvm", kvm=True, user=2,
            duration=3, cost=2,
        ),
        dict(
            phase="handback",
            label="Handed back — nothing was shipped",
            description=L(
                novice=(
                    "Windows is running again and the user signs in. The "
                    "technician closes the remote view, and the small "
                    "management computer writes a note in its own log "
                    "that the session happened. The line on the drawing "
                    "goes back to where it started, ending inside "
                    "Windows, because the ordinary agent has reported in "
                    "and the faulty update has been blocked for this "
                    "laptop. Count it up. The user made one phone call "
                    "and read out one number. Nobody visited. Laptops "
                    "posted back: zero. About seventy minutes passed "
                    "between the failure and this moment. The same "
                    "morning on a laptop without this second route ends "
                    "with a box, a courier and roughly a working week "
                    "without a computer."
                ),
                plain=(
                    "Windows is up. The technician closes the KVM "
                    "session, which is recorded in AMT's log, and the "
                    "agent checks in, so the in-band path is drawn again. "
                    "IT blocks the faulty update for this laptop through "
                    "the agent. Totals: two user actions (a phone call "
                    "and a consent code), no visit, devices shipped zero, "
                    "about 70 minutes from failure to working. The same "
                    "steps on a laptop with no out-of-band channel ship "
                    "one device, and the twin puts that round trip at "
                    "about five working days (illustrative)."
                ),
                standard=(
                    "Windows is up and the user signs in. The technician "
                    "closes the KVM session, which the management engine "
                    "records in its log, and the agent checks in: in-band "
                    "reachability returns and the drawn path ends in "
                    "Windows again, where IT defers the faulty update for "
                    "this machine. The engine goes back to waiting. The "
                    "counters close the argument. The user did two "
                    "things. Devices shipped is zero, and it is computed: "
                    "at every step that needed a management channel, one "
                    "was reachable. Run the same steps on a laptop with "
                    "no out-of-band channel and the first step after the "
                    "failure has none, which is one laptop in a box and, "
                    "on the twin's illustrative figure, about five "
                    "working days. The claim holds for this situation and "
                    "not for all of them: on AC, on a Wi-Fi network the "
                    "firmware knows, with a working SSD."
                ),
                technical=(
                    "Agent check-in: inBandReachable true, path in-band, "
                    "update deferred. KVM closed and logged. Totals: "
                    "userActions 2, devicesShipped 0 (computed), "
                    "shippedWithoutOob 1, ~69 min from failure to "
                    "hand-back (illustrative) against a ~5 working-day "
                    "round trip (illustrative). Preconditions: AC, known "
                    "Wi-Fi profile, working SSD."
                ),
                expert=(
                    "In-band back; KVM closed and logged. Shipped 0 "
                    "(computed) vs 1 without out-of-band."
                ),
            ),
            active_regions=[
                "it-console", "mgmt-server", "home-router", "wifi", "windows",
                *host_hw, "panel", "csme", "me-flash", "ac-adapter",
            ],
            host_state="running", os_running=True, host_on=True,
            need="manage", path="in-band", kvm=False, user=2,
            duration=2, cost=1,
        ),
    ]


def _config_for(model: str, config: str | None) -> LaptopConfig | None:
    """The Pro 14 Plus card a trace runs on; ``None`` for the Pro 14 Premium.
    ``KeyError`` for a model or configuration that does not exist."""
    if model == DEFAULT_MODEL:
        if config is not None:
            raise KeyError(f"{model} has no configuration {config!r}")
        return None
    if model != PLUS_MODEL:
        raise KeyError(f"unknown model {model!r}")
    card = config_by_id(config)
    if card is None:
        raise KeyError(f"unknown configuration {config!r} for {model}")
    return card


def _steps_for(
    card: LaptopConfig | None, scenario: str | None = None
) -> list[dict]:
    """The stretches as they run on one machine."""
    steps = _steps()
    if scenario is not None:
        # The encrypted-drive story is told on the Pro 14 Premium only.
        if card is not None:
            raise KeyError(f"scenario {scenario!r} is for {DEFAULT_MODEL} only")
        try:
            return encrypted_steps(steps, scenario, SHIP_ROUND_TRIP_DAYS)
        except KeyError:
            raise KeyError(f"unknown scenario {scenario!r}") from None
    if card is None:
        return steps
    if not card.vpro:
        return boxed_steps(steps, card, SHIP_ROUND_TRIP_DAYS)
    for s in steps:
        if s["phase"] == "poweron":
            s["description"] = plus_poweron_description(card)
    return steps


def shipments(
    *,
    provisioned: bool,
    on_ac: bool,
    network: str,
    vpro: bool = True,
    steps: list[dict] | None = None,
) -> list[int]:
    """Cumulative laptops shipped, step by step, for a laptop deployed this
    way. A step whose need no channel can meet puts the laptop in a box;
    it is counted once, since a boxed laptop takes no further steps."""
    shipped = 0
    out: list[int] = []
    for s in _steps() if steps is None else steps:
        in_band, oob = reachable(
            provisioned=provisioned, host_on=s["host_on"],
            os_running=s["os_running"], on_ac=on_ac, network=network,
            vpro=vpro,
        )
        # Reaching the machine is not enough for a step that has to open an
        # encrypted drive with a key nobody holds.
        keyless = s.get("needs_unlock") and s.get("key") == "none"
        if shipped == 0 and (keyless or channel_for(s["need"], in_band, oob) is None):
            shipped = 1
        out.append(shipped)
    return out


def simulate(
    model: str = DEFAULT_MODEL,
    config: str | None = None,
    scenario: str | None = None,
) -> list[RepairState]:
    """The repair as pure data, with reachability computed at every step.

    ``scenario`` is one of the encrypted-drive stories in
    ``encrypted_steps.py``; ``None`` is the plain repair, which does not
    model the drive's encryption."""
    card = _config_for(model, config)
    vpro = True if card is None else card.vpro
    steps = _steps_for(card, scenario)
    shipped = shipments(**FLEET, vpro=vpro, steps=steps)
    without = shipments(**{**FLEET, "provisioned": False}, vpro=vpro, steps=steps)
    states: list[RepairState] = []
    elapsed = 0.0
    for i, s in enumerate(steps):
        in_band, oob = reachable(
            host_on=s["host_on"], os_running=s["os_running"], vpro=vpro, **FLEET
        )
        channel = channel_for(s["need"], in_band, oob) or "none"
        path = s["path"] if channel != "none" else None
        elapsed += s["duration"]
        states.append(
            RepairState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=s["active_regions"],
                host_state=s["host_state"],
                os_running=s["os_running"],
                on_ac=FLEET["on_ac"],
                in_band_reachable=in_band,
                out_of_band_reachable=oob,
                channel=channel,
                active_path=path,
                os_hops_on_path=os_hops(path),
                kvm_session_open=s["kvm"],
                user_actions=s["user"],
                devices_shipped=shipped[i],
                shipped_without_oob=without[i],
                elapsed_minutes=elapsed,
                duration_minutes=s["duration"],
                cycle_cost=s["cost"],
                drive_locked=s.get("locked"),
                recovery_key_source=s.get("key"),
            )
        )
    return states
