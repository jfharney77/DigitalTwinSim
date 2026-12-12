"""The repair's prose and stretches as they run on a Pro 14 Plus (DCI-222).

Pure, like ``engine.py``, which is the only caller. A card with the vPro label
runs the Premium's ten steps with one paragraph changed (the port facts). A
card without it runs the same ten phases with nothing to carry any step below
the operating system, so the laptop goes in a box.

The minutes of the boxed stretches are the remote repair's, kept so the two
traces line up step for step; the last one is the round trip.
"""

from __future__ import annotations

from .leveling import L
from .models import LaptopConfig

#: Minutes in a working day, for the illustrative round trip.
WORKDAY_MINUTES = 8 * 60


def plus_poweron_description(card: LaptopConfig) -> str:
    port = (
        "This processor family can be ordered with an RJ45 port on the "
        "laptop chassis, but the worker here is on home Wi-Fi."
        if card.rj45
        else "This processor family cannot be ordered with an RJ45 port."
    )
    return L(
        novice=(
            "The technician presses the power button from miles away. The "
            "request reaches the small management computer, which passes it "
            "to the chip behind the real power button, and the laptop starts "
            "as if a finger had pressed it, with one extra instruction: skip "
            "the broken Windows and start the small repair system kept in "
            f"another corner of the same disk. {port}"
        ),
        standard=(
            f"The technician powers on this Dell Pro 14 Plus ({card.processor}, "
            f"{card.memory}) with a boot override into the Windows Recovery "
            "Environment (WinRE), over the out-of-band control path: "
            "management engine, embedded controller, host rails. WinRE lives "
            "on the same SSD, so the disk has to work; the toolkit "
            "documentation read for this twin lists HTTPS boot as wired-only. "
            f"{port}"
        ),
        expert=(
            f"Power-on to WinRE (OCR) on PB14250, {card.family}. CSME to EC, "
            f"S5 to S0, local recovery partition. {port}"
        ),
    )


def plus_intro(card: LaptopConfig) -> tuple[str, str]:
    """Title and landing paragraph for a Pro 14 Plus trace."""
    what = f"Dell Pro 14 Plus, {card.processor}, {card.memory}, {card.price}"
    if card.vpro:
        title = L(standard="Pro 14 Plus with the vPro label: repaired where it sits")
        body = L(
            novice=(
                f"This is the same bad morning on a different laptop ({what}). "
                "Its listing carried the vPro label, so the second way in is "
                "there and nothing is posted."
            ),
            standard=(
                f"The same ten steps on a {what}, whose card carries the vPro "
                "label. The twin assumes the label includes AMT's remote "
                "screen; the listing names no tier."
            ),
            expert=f"{card.id}: vPro label, AMT assumed. Shipped 0.",
        )
    else:
        title = L(standard="Pro 14 Plus without the vPro label: it goes in a box")
        body = L(
            novice=(
                f"This is the same bad morning on a different laptop ({what}). "
                "Its listing did not carry the vPro label. Watch the point "
                "where IT finds nothing to connect to, and the laptops-posted "
                "number turn to one."
            ),
            standard=(
                f"The same ten steps on a {what}, whose card carries no vPro "
                "label. The first step that needs control below the operating "
                "system has no channel, and the laptop is shipped."
            ),
            expert=f"{card.id}: no vPro label. Shipped 1.",
        )
    return title, body


def _boxed_texts(card: LaptopConfig, round_trip_days: float) -> list[tuple[str, str]]:
    """(label, description) for each of the ten stretches."""
    who = f"{card.processor}, {card.memory}, listed at {card.price}"
    days = f"{round_trip_days:g}"
    return [
        (
            L(standard="An ordinary morning — managed through Windows"),
            L(
                novice=(
                    "A normal working morning. The laptop is on its charger "
                    "and the small management program inside Windows is "
                    "talking to the company over home Wi-Fi. This laptop's "
                    "listing did not say vPro, so there is no second way in: "
                    "that program is the only one."
                ),
                standard=(
                    f"A Dell Pro 14 Plus bought from a card with no Intel "
                    f"vPro label ({who}). It is managed the ordinary way, by "
                    "the agent inside Windows. There is no Active Management "
                    "Technology behind it, so this in-band path is the only "
                    "one it has."
                ),
                expert=f"PB14250, no vPro label ({card.id}). In-band only.",
            ),
        ),
        (
            L(standard="The update restarts the laptop into a boot loop"),
            L(
                novice=(
                    "The update goes wrong and Windows will not start. The "
                    "program IT relies on lives inside Windows, so the laptop "
                    "goes quiet, and nothing inside it can answer instead."
                ),
                standard=(
                    "The same bad update and the same boot loop. The agent "
                    "dies with Windows. The chipset still has a management "
                    "engine, but without vPro it runs no AMT, so it offers "
                    "IT nothing."
                ),
                expert="Boot loop. In-band dark, no AMT.",
            ),
        ),
        (
            L(standard="The user powers it off and calls the help desk"),
            L(
                novice=(
                    "The person switches the laptop off and phones the help "
                    "desk. The charger is still in, but with no vPro that "
                    "changes nothing: the laptop is silent."
                ),
                standard=(
                    "Power off and a phone call: one user action. AC is "
                    "connected and the Wi-Fi network is known, which would "
                    "have been enough on a vPro build. Here neither matters."
                ),
                expert="S5 on AC. Unreachable: vpro = false.",
            ),
        ),
        (
            L(standard="IT finds nothing to connect to"),
            L(
                novice=(
                    "The technician looks the laptop up and finds nothing to "
                    "connect to. This is where it is decided: the laptop "
                    "will have to travel."
                ),
                standard=(
                    f"The card this laptop was bought from carries no "
                    f"{_LABEL_NAME} label, so reachability is false and the "
                    "first step that needs control below the operating system "
                    "has no channel. Devices shipped becomes one here."
                ),
                expert="No channel for a below-OS need. devicesShipped = 1.",
            ),
        ),
        (
            L(standard="No firmware record to read from here"),
            L(
                novice=(
                    "A vPro laptop could report its own parts and power "
                    "state while switched off. This one cannot, so the help "
                    "desk works from the purchase record."
                ),
                standard=(
                    "No remote read of power state, inventory or event log. "
                    "The help desk works from its asset record and what the "
                    "user describes."
                ),
                expert="No AMT inventory.",
            ),
        ),
        (
            L(standard="No remote power-on: the laptop goes in a box"),
            L(
                novice=(
                    "Nobody can switch it on from far away, so the person "
                    "packs it up for the courier: a second thing they have "
                    "to do. In real life the help desk might first try "
                    "talking them through the repair menu on the phone, which "
                    "this picture leaves out."
                ),
                standard=(
                    "No remote power-on, so the laptop is boxed: the second "
                    "user action. The twin counts it as shipped and does not "
                    "model a help desk talking the user through the recovery "
                    "menu by phone, which sometimes works."
                ),
                expert="Boxed. Phone-guided WinRE is not modelled.",
            ),
        ),
        (
            L(standard="No consent code: there is no remote screen to share"),
            L(
                novice=(
                    "There is no six-digit code to read out, because there is "
                    "no remote view of the screen to agree to."
                ),
                standard=(
                    "No hardware KVM, so no consent step. The laptop is in "
                    "transit."
                ),
                expert="No KVM. In transit.",
            ),
        ),
        (
            L(standard="The repair waits for a bench"),
            L(
                novice=(
                    "A technician can fix it only once the box arrives and "
                    "the laptop is on their desk."
                ),
                standard=(
                    "The same repair, removing the faulty update from the "
                    "recovery menu, waits until the laptop is on a bench."
                ),
                expert="Repair deferred to the bench.",
            ),
        ),
        (
            L(standard="The restart happens at the bench"),
            L(
                novice=(
                    "The repaired laptop is restarted where the technician "
                    "is, checked, and packed to go back."
                ),
                standard=(
                    "Restarted and checked at the bench, then couriered back. "
                    "The user still has no laptop."
                ),
                expert="Bench reboot, return leg.",
            ),
        ),
        (
            L(standard="Back after the round trip — one laptop shipped"),
            L(
                novice=(
                    f"About {days} working days later (a made-up but "
                    "reasonable figure) the laptop is back on the kitchen "
                    "table and Windows runs. Laptops posted: one. The "
                    "difference from the other story was decided when the "
                    "laptop was bought."
                ),
                standard=(
                    f"Windows is up after a round trip of about {days} working "
                    "days (illustrative), which this last stretch carries. "
                    "Devices shipped: one. The difference was decided by the "
                    "label on the configuration card."
                ),
                expert=f"~{days} working days (illustr.). Shipped 1.",
            ),
        ),
    ]


_LABEL_NAME = "Intel vPro"


def boxed_steps(
    steps: list[dict], card: LaptopConfig, round_trip_days: float
) -> list[dict]:
    """The same ten phases for a laptop with no vPro."""
    texts = _boxed_texts(card, round_trip_days)
    host = ["cores", "memory", "ssd"]
    in_band = ["it-console", "mgmt-server", "home-router", "wifi", "windows"]
    out: list[dict] = []
    for i, (step, (label, description)) in enumerate(zip(steps, texts)):
        s = {**step, "label": label, "description": description, "kvm": False}
        if i == 0:
            s["active_regions"] = [*in_band, *host, "panel", "ac-adapter"]
        elif i == 1:
            s["active_regions"] = [*host, "panel", "ac-adapter"]
        elif i == len(steps) - 1:
            s["active_regions"] = [*in_band, *host, "panel", "ac-adapter"]
            s["user"] = 2
            s["duration"] = round_trip_days * WORKDAY_MINUTES
            s["cost"] = 5
        else:
            s["active_regions"] = ["it-console", "mgmt-server"]
            s["path"] = None
            if i >= 3:
                s["host_state"] = "off"
                s["host_on"] = False
                s["os_running"] = False
                s["cost"] = 1
            if i >= 5:
                s["user"] = 2
        out.append(s)
    return out
