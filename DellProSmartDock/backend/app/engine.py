"""1,000 docks in one night: how many are updated when nobody is there.

The ledger splits the docks into those that are up to date, those that can be
reached over the air and are not done, and those somebody has to visit. A dock
reaches the first row only through the second, or by a visit.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DOCK_S, DOCKS, ENROLLED, FIRMWARE_S, MISSED
from .leveling import L

ACT_PHASE = "night"
ACT_TITLE = "Update every dock on a night when nobody is in"
#: Docks behind each cell of the floor plan.
PER_CELL = 5

INTRO = L(
    novice="A dock is the small box on a desk that a laptop plugs into to get its screens, network and power through one cable. There is a small computer inside "
           "the box, and its software needs updates like any other. This dock can fetch them by itself over Wi-Fi, at night, with no laptop in the building.",
    standard="A dock has firmware in seven places, and on a wired dock the way in is a laptop on its cable. The SD25 has its own Wi-Fi radio. Follow 1,000 docks "
             "through one night in an empty building, and see what had to happen first.",
    expert="SD25: out-of-band firmware updates over the dock's own Wi-Fi, against host-dependent updates on wired docks. 1,000 docks, one night.")


def night(enrolled: int, missed: int, laptop_share: float = 0.0) -> tuple[int, int, int]:
    """Docks done, reachable but not done, and in need of a visit after one night.

    ``laptop_share`` is the part of the desks where a laptop was left docked and on: it updates a dock that isn't enrolled."""
    absent = min(missed, enrolled)
    by_laptop = round((DOCKS - enrolled) * laptop_share)
    return enrolled - absent + by_laptop, absent, DOCKS - enrolled - by_laptop


def hours_by_hand(docks: int) -> float:
    """Hours for one laptop to update ``docks`` docks one after another, with no walking."""
    return docks * DOCK_S / 3600


def book(done: int, air: int, visit: int):
    return ledger("Where the 1,000 docks stand", "docks",
                  [("Up to date", done), ("Reached over the air, not done", air), ("Someone has to go there", visit)],
                  "All the docks in the building", "illustrative")


def floor(done: int, air: int, visit: int):
    cells = [("good", done // PER_CELL), ("on", air // PER_CELL), ("off", visit // PER_CELL)]
    if done:
        return look("floor", f"{done} done", tone="good", cells=cells)
    return look("floor", f"{air} in reach" if air else "0 in reach", tone="on" if air else "off", cells=cells)


def _step(label: str, when: str, state: tuple[int, int, int], prose: dict[str, str], lit: list[str], looks: list, lines: list,
          hold: int = 3) -> dict:
    done, air, visit = state
    return step(L, ACT_PHASE, label, prose, when=when, lit=["floor", *lit], looks=[floor(*state), *looks], lines=lines, hold=hold, book=book(*state),
                readouts=[readout("docks up to date", f"{done:,} of {DOCKS:,}"), readout("one laptop, for the docks to visit", f"{hours_by_hand(visit):.1f} hours")])


_AIR = [line("console", "firewall", tone="on", weight=0.6), line("firewall", "wifi", tone="on", weight=0.6),
        line("wifi", "radio", tone="on", weight=0.6), line("wifi", "floor", tone="on", weight=0.9)]


def simulate() -> list[IdeaState]:
    fresh, enrolled, after = (0, 0, DOCKS), (0, ENROLLED, DOCKS - ENROLLED), night(ENROLLED, MISSED)
    usb = sum(v for k, v in FIRMWARE_S.items() if k.startswith("USB"))
    return number([
        step(L, SETUP, "One cable to the laptop", dict(
            novice="The big block is one dock, seen from above with its back edge at the bottom. The screens, the network and the wall socket plug into the back. The "
                   "laptop needs one cable, and through it gets the picture, the network and its power.",
            standard="One dock from above, its back edge at the bottom. Screens, network and power go in at the back, and one USB-C cable carries all of it to the "
                     "laptop, with up to 130 W for a Dell one.",
            expert="SD25, rear edge at the bottom. USB-C upstream, up to 130 W PD to Dell hosts."),
             when="any Tuesday", lit=["laptop", "laptop-cable", "hdmi", "displayport", "usb-c", "usb-a", "ethernet", "power-in", "screens", "wall-power"],
             looks=[look("laptop", "docked", tone="second"), look("screens", "in use", tone="second"), look("wall-power", "180 W", tone="second")],
             lines=[line("screens", "displayport", tone="second"), line("wall-power", "power-in", tone="second", weight=0.6),
                    line("laptop-cable", "laptop", tone="second", weight=0.8)]),
        step(L, SETUP, "Seven parts with software in them", dict(
            novice="Inside the dock are several chips, and each one runs a little program of its own. Dell lists seven. To bring them all up to date takes about four and "
                   "a half minutes for one dock. Most of that is the part that lets the dock be managed from far away.",
            standard=f"Seven parts carry firmware: a display hub, three USB hubs, power delivery, the embedded controller and remote management. Dell's times add to "
                     f"{DOCK_S} seconds a dock, measured from a PC. More than half is remote management.",
            expert=f"7 firmware images: MST, 3 hubs, PD, EC, RMM. Σ {DOCK_S} s via host utility, 156 s of it RMM."),
             when="under the lid", lit=["display-hub", "usb-hubs", "power-chip", "small-controller", "remote-manager"],
             looks=[look("display-hub", f"{FIRMWARE_S['Display hub (MST)']} s"), look("usb-hubs", f"{usb} s"),
                    look("power-chip", f"{FIRMWARE_S['Power delivery (PD)']} s"), look("small-controller", f"{FIRMWARE_S['Embedded controller (EC)']} s"),
                    look("remote-manager", f"{FIRMWARE_S['Remote management (RMM)']} s")],
             readouts=[readout("one dock, all seven", f"{DOCK_S} s"), readout("one laptop, 1,000 docks in a row", f"{hours_by_hand(DOCKS):.1f} hours")]),
        _step("Delivered, and unknown to everyone", "Monday, week one", fresh, dict(
            novice="A thousand docks stand on a thousand desks. Each has a Wi-Fi radio and none of them knows the company's Wi-Fi password. The light on top is off. "
                   "At this moment nothing can reach them, and every dock counts as a visit.",
            standard="1,000 docks are plugged into the wall. The radio is there and knows no network, so the light on top is off and the console sees none of them. All "
                     "1,000 still need a visit.",
            expert="1,000 powered, unprovisioned. No Wi-Fi profile, LED off, console empty."),
              ["radio", "status-light", "wall-power"],
              [look("radio", "no network", tone="off"), look("status-light", "off", tone="off"), look("wall-power", "180 W", tone="second")],
              [line("wall-power", "power-in", tone="second", weight=0.6)]),
        _step("Each one is introduced once", "the first week", enrolled, dict(
            novice="Now each dock has to be introduced once. Either a laptop that the company already manages is plugged in, or a network cable is, on a network prepared "
                   "for it. The dock is given the Wi-Fi password, and its light turns white. After a week 900 are done. The other 100 stand on desks that nobody "
                   "came to, and they stay grey.",
            standard="Enrolment takes one cable, once: to a registered PC, or to an Ethernet network prepared for it. The dock receives its Wi-Fi settings and its light "
                     "turns solid white. 900 docks get that far in the week. 100 never meet either cable.",
            expert="One-time enrolment: host-based via DDPM and DDMA, or ZTP over LAN with DHCP or DNS set up. 900 enrolled, 100 not."),
              ["laptop", "laptop-cable", "lan-socket", "ethernet", "remote-manager", "radio", "status-light"],
              [look("laptop", "one visit", tone="second"), look("lan-socket", "or this", tone="second"), look("radio", "joined"), look("status-light", "white", tone="good")],
              [line("laptop", "laptop-cable", tone="second", weight=0.7), line("lan-socket", "ethernet", tone="second", weight=0.5),
               line("wifi", "radio", weight=0.4), line("wifi", "floor", weight=0.6)]),
        _step("Two in the morning, nobody in", "Sunday, 02:00", after, dict(
            novice="It is two o'clock on Sunday morning. No laptop is in the building. The update comes down from Dell over the internet, through the company's Wi-Fi, "
                   "and into each dock by itself. 880 docks turn green. Twenty did not answer, and the hundred grey ones never heard that there was an update.",
            standard="The schedule set in the console starts with no laptop on any desk. Each enrolled dock fetches its own update over Wi-Fi: 880 finish, 20 do not "
                     "answer and will be tried again, and the 100 that were never enrolled are not even asked.",
            expert="Scheduled policy, zero hosts attached. 880 updated over the air, 20 offline, 100 never enrolled."),
              ["console", "firewall", "wifi", "radio", "remote-manager", "status-light"],
              [look("console", "02:00"), look("firewall", "3 ways out", tone="second"), look("wifi", "900 docks"), look("radio", "fetching"),
               look("remote-manager", "updating"), look("status-light", "white", tone="good"), look("laptop", "none", tone="off"), look("hand-hours", "0 h", tone="off", fill=0)],
              _AIR, hold=5),
        _step("The same night with wired docks", "Sunday, 02:00, another building", fresh, dict(
            novice="Here is the same night in a building with ordinary docks, the kind with no Wi-Fi. The update is ready and there is no way in, because the only way is "
                   "through a laptop on the cable. A person with one laptop, going from desk to desk, would need more than 75 hours just for the waiting.",
            standard=f"A wired dock takes updates only while a laptop is connected and switched on. Nobody is in, so nothing happens on any desk. One laptop working "
                     f"through all 1,000 would need {hours_by_hand(DOCKS):.1f} hours of update time, before anyone walks between desks.",
            expert=f"Wired fleet: no host, no update. {hours_by_hand(DOCKS):.1f} h serial from one PC."),
              ["laptop", "laptop-cable", "hand-hours"],
              [look("laptop", "none", tone="warn"), look("radio", "no radio", tone="off"), look("wifi", "0 docks", tone="off"),
               look("hand-hours", f"{hours_by_hand(DOCKS):.1f} h", tone="warn", fill=1.0)],
              [line("laptop", "laptop-cable", tone="off", weight=0.3, moving=False)]),
        _step("Monday, and what was taken on", "Monday, 09:00", after, dict(
            novice="Back to the first building. 880 docks are up to date and nobody lost a minute. A hundred still need somebody to walk over. And the company now has 900 "
                   "more things on its Wi-Fi to keep safe, a way out through its firewall to look after, and an update that depends on Dell's service being up.",
            standard="880 are done, 20 will be tried again and 100 need a person. The price is 900 more devices on the Wi-Fi, three outbound paths in the firewall, and an "
                     "update that depends on a cloud service. A site that bars such devices should buy the wired dock.",
            expert="880 / 20 / 100. Taken on: 900 Wi-Fi clients, 3 egress rules, a cloud dependency. No-wireless sites: buy wired."),
              ["firewall", "wifi", "console", "hand-hours", "laptop"],
              [look("wifi", "900 more", tone="warn"), look("firewall", "3 ways out", tone="warn"), look("console", "Dell's cloud", tone="second"),
               look("laptop", "100 visits", tone="second"), look("hand-hours", f"{hours_by_hand(DOCKS - ENROLLED):.1f} h", tone="second", fill=hours_by_hand(DOCKS - ENROLLED) / hours_by_hand(DOCKS))],
              [line("firewall", "console", tone="second", weight=0.3), line("wifi", "firewall", tone="second", weight=0.3), line("wifi", "floor", tone="on", weight=0.3)], hold=4),
    ])


def _answer(enrolled: int, share: float, missed: int):
    done, air, visit = night(enrolled, missed, share)
    hand = f" One laptop would need {hours_by_hand(visit):.1f} hours for the {visit:,} still to be visited." if visit else " No dock needs a visit."
    if done == 0:
        said, tone = "Nothing is updated: no dock was reached and no laptop was there." + hand, "off"
    else:
        said, tone = f"By morning {done:,} of {DOCKS:,} docks are up to date." + hand, "good" if visit == 0 else "on"
    return book(done, air, visit), said, tone


WHAT_IF = what_if(
    "Your building, one night",
    L(novice="Choose how many docks were introduced to the Wi-Fi beforehand, and how many desks still have a laptop plugged in and switched on that night. With none "
             "introduced, the docks behave like ordinary ones.",
      standard="Set how many docks are enrolled, how many desks have a laptop left on, and how many docks do not answer. With none enrolled, this is a building of wired docks.",
      expert="Fleet coverage from enrolment, attached hosts and offline docks. Zero enrolled is the wired case."),
    [("enrolled", "Docks enrolled beforehand", [("None, as with wired docks", 0), ("500", 500), ("900", 900), ("1,000", 1000)], 2),
     ("laptops", "Desks with a laptop left on", [("None", 0.0), ("1 in 10", 0.1), ("Half", 0.5), ("All", 1.0)], 0),
     ("missed", "Enrolled docks that do not answer", [("0", 0), ("20", 20), ("100", 100)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Reached over the air, not done yet",
    second="Cables, the laptop and the console",
    good="Up to date",
    warn="Done by hand, or something new to watch",
    ledger={"Up to date": "good", "Reached over the air, not done": "on", "Someone has to go there": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
