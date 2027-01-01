"""The smart dock's tour: up to the night when nobody is there, and what it costs."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "updated-with-nobody-there"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk around a laptop dock that can look after itself at night, once somebody has introduced it.",
            standard="Seven stops around the SD25, from its ports to a night when it updates itself in an empty building.", expert="SD25: out-of-band dock updates, enrolment first."),
    beats=[
        beat("one-cable", "A box that stays on the desk", "One cable to the laptop", ["dock", "laptop", "laptop-cable", "screens"], dict(
            novice="This is a dock, seen from above. Screens, keyboard, network and power are plugged into its back and stay there. The laptop comes and goes with one cable.",
            standard="The Dell Pro Smart Dock SD25, its back edge at the bottom. One USB-C cable joins the laptop to everything on the desk.",
            expert="SD25 from above, rear at the bottom, one USB-C upstream."), ms=20_000),
        beat("seven-programs", "Seven programs in a box", "Seven parts with software in them", ["display-hub", "usb-hubs", "power-chip", "small-controller", "remote-manager"], dict(
            novice="There are seven small programs inside, and now and then each needs a newer version. Dell says that takes about four and a half minutes for all of them. "
                   "On an ordinary dock those minutes start only when a laptop is plugged in.",
            standard="Seven parts carry firmware, 272 seconds in all when a PC does it. On a wired dock a PC is the only way, so a dock that nobody uses keeps its old firmware.",
            expert="Seven images, 272 s via host. Wired docks: host required."), ms=23_000),
        beat("nobody-knows-it", "Plugged in, and on its own", "Delivered, and unknown to everyone", ["radio", "status-light", "floor"], dict(
            novice="A thousand of these docks have been delivered. Each has power, and a Wi-Fi radio of its own. The light on top is off. The squares on the right are the "
                   "building, five docks to a square, and all of them are grey.",
            standard="1,000 docks with power and a radio each. The light is off, and on the floor plan every square is grey, for docks in need of a visit.",
            expert="1,000 powered docks, WLAN radios fitted, LED off."), whole=True, ms=24_000,
             question=question(L, dict(novice="One of these docks has only its power plug in. It has never met a company laptop or a network cable. Can it be updated tonight?",
                                       standard="A new smart dock has power and nothing else. It has met neither a registered PC nor a network cable. Can the console update it tonight?",
                                       expert="Powered, never enrolled by host or LAN. Update tonight?"),
                               [(dict(novice="Yes, because it has its own Wi-Fi", standard="Yes, it has Wi-Fi", expert="Yes, over WLAN"), False),
                                (dict(novice="No, because it doesn't know the Wi-Fi's password and the console doesn't know the dock", standard="No, it has not been enrolled", expert="No, not enrolled"), True),
                                (dict(novice="Only if a screen is plugged in too", standard="Only if a screen is connected", expert="Only with a display attached"), False)],
                               dict(novice="A radio is no use without a network to join. Somebody has to introduce the dock once, with a cable.",
                                    standard="It has a radio and no network settings. Those arrive during enrolment, over one cable or the other.", expert="No WLAN profile, no registration."))),
        beat(SIGNATURE_STEP_ID, "Updated with nobody there", "Two in the morning, nobody in", ["console", "wifi", "radio", "floor"], dict(
            novice="In the first week 900 docks were introduced, each with one cable, once. Now it is two o'clock on Sunday morning and the building is empty. The update "
                   "comes through the air into every dock that was introduced, and 880 of them turn green. No laptop, no person. The grey corner is the "
                   "hundred docks that were never introduced, and nothing reaches them.",
            standard="900 docks were enrolled during the week, each over one cable. At 02:00 on Sunday the schedule runs with no laptop in the building, and 880 docks "
                     "finish. Twenty do not answer. The hundred that were never enrolled have a radio too, and are not updated.",
            expert="900 enrolled, 0 hosts attached, 880 updated at 02:00. The unenrolled 100 stay dark despite the radio."), whole=True, ms=38_000),
        beat("the-wired-night", "The same night without the radio", "The same night with wired docks", ["laptop", "hand-hours", "floor"], dict(
            novice="With ordinary docks the same night changes nothing. There is no laptop, so there is no way in. One person with one laptop would wait more than 75 "
                   "hours in all, dock after dock.",
            standard="A building of wired docks on the same night: no laptop, no update. By hand it is 75.6 hours for one laptop, without the walking.",
            expert="Wired: zero updated. 75.6 h serial by hand."), whole=True, ms=22_000),
        beat("what-it-costs", "What the company took on", "Monday, and what was taken on", ["wifi", "firewall", "console", "floor"], dict(
            novice="Nothing is free. The company has 900 more devices on its Wi-Fi, three doors through its firewall, and it depends on Dell's service. If the same twelve "
                   "people dock every day, an ordinary dock does the job.",
            standard="The price is 900 more devices on the Wi-Fi, three outbound paths and a cloud service that has to be up. Where the same laptops dock every day, a wired "
                     "dock gets its updates anyway.",
            expert="Cost: 900 WLAN clients, 3 egress rules, cloud dependency. Fixed desks: buy wired."), whole=True, ms=26_000),
    ],
)
