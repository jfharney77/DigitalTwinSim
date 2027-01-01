"""The tour: forty switches ask, forty are ready, and the price of nobody having been there."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "nobody-was-there"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a hall with forty new switches that set themselves up, and a look at whom they listen to.",
            standard="Seven stops: forty switches ask the network what to do, and get a good answer, a wrong one and a stranger's.", expert="OS10 ZTD, happy path and two failure modes."),
    beats=[
        beat("forty-empty-boxes", "Forty empty boxes", "Forty switches that know nothing", ["switches", "person"], dict(
            novice="Each square is a network switch, a box that computers are plugged into. All forty are new and have no settings. Somebody could type them in with a laptop and a cable. That "
                   "would take ten hours.",
            standard="Forty new switches without settings. With a cable and a laptop, at 15 minutes each, that is ten hours of typing.", expert="40 switches, 10 h of console work."), ms=20_000),
        beat("written-once", "One sheet for all of them", "The answer is written beforehand", ["address-server", "file-server"], dict(
            novice="On the right the answer is made ready. One server has a sheet of instructions and the settings. The other server gives out addresses, and it has been told to mention where the "
                   "sheet is.",
            standard="The file server holds the script and the files it names. The address server gets one extra line, option 240, with the place of the script.",
            expert="Script and files on HTTP, DHCP option 240 pointing there.")),
        beat("the-question", "Every switch asks", "All plugged in, all asking", ["switches", "network", "address-server"], dict(
            novice="They are switched on, and all forty call out: who am I, and what shall I do? The question goes to everybody on the network. They will wait five minutes for an answer.",
            standard="On their first start all forty ask on every port for an address and a script. They wait at most five minutes.", expert="First boot: DHCP on all ports, 5 min window."), whole=True),
        beat("no-line-no-luck", "One missing line stops it all", "If the extra line is missing", ["address-server", "five-minutes", "switches"], dict(
            novice="It hangs on that one extra line. Without it the switches wait for five minutes and give up, and then somebody has to go round after all. So a good deal depends on the answer.",
            standard="Without option 240 all forty give up after five minutes. Everything rests on the answer.", expert="No option 240: 40 exits. The answer is everything."), whole=True, ms=24_000,
             question=question(L, dict(novice="Now the line is there and an answer comes. How does a new switch know that it comes from the right server?",
                                       standard="A switch gets an answer. How does it know that the right server sent it?", expert="How does ZTD authenticate the DHCP answer?"),
                               [(dict(novice="By a password that was set in the factory", standard="By a password from the factory", expert="Factory credential"), False),
                                (dict(novice="It doesn't know. It follows the answer it gets", standard="It doesn't. It follows the answer it accepts", expert="It doesn't, as far as documented"), True),
                                (dict(novice="It asks a person to confirm it", standard="It waits for a person to confirm", expert="Operator approval"), False)],
                               dict(novice="It is new and has nothing to compare the answer with. That is why it works without anybody there, and why the place matters.",
                                    standard="A new switch has no key and no password to check it with, and the guide pages read name no such check.", expert="No authentication step in the guide pages read."))),
        beat(SIGNATURE_STEP_ID, "Nobody was there", "With the line there, nobody was needed", ["switches", "network", "file-server", "person"], dict(
            novice="All forty squares are green. Each switch has fetched the sheet, loaded the settings and started once more, all at the same time. Look at the place of the person with the "
                   "cable: nobody was there. No switch asked who had written the sheet. It took the answer that came, and here, in a closed hall on the first day, the answer was the right one.",
            standard="Forty of forty are ready after one restart each, and nobody stood in front of any of them. None could check who was answering. They took the answer that came, and it came "
                     "from the right server.",
            expert="40 of 40, one reboot, zero console sessions, and zero authentication."), whole=True, ms=36_000),
        beat("forty-times-wrong", "A slip is copied too", "One wrong digit, forty times", ["settings-file", "switches"], dict(
            novice="Months later there is one wrong digit in the file, and all forty have it. A person with a cable would have made the mistake once, and might have seen it.",
            standard="One wrong digit in the file, and all forty switches have it. Let one switch ask first, and the slip stays in one.", expert="One bad batch file, 40 bad switches. Canary first."),
             whole=True, ms=24_000),
        beat("a-stranger", "The price: anybody can answer", "A stranger answers one of them", ["laptop", "network", "switches"], dict(
            novice="At the lower right a laptop has joined the network, and it answers as well. One switch has followed it and turned orange. So this is something for a closed room on the first day. "
                   "In a network that is in use, turn it off. You can try other cases under the map on the first page.",
            standard="A laptop on the same network answers too, and one switch obeys it. Use the feature in a closed network and turn it off afterwards, as the government rule demands. Try "
                     "other cases under the map on the first page.",
            expert="Rogue DHCP takes one switch. Isolated segment for ZTD, then disable."), whole=True, ms=28_000),
    ],
)
