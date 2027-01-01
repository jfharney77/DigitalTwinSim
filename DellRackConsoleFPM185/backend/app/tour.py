"""The FPM185's tour: up to the moment when one server is on the screen and fifteen are not."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "one-at-a-time"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk to a drawer with a screen in it, and to what it doesn't show.",
            standard="Seven stops at a rack with sixteen servers and one screen.", expert="FPM185 with a 16-port KVM: sessions and failure modes."),
    beats=[
        beat("no-screens", "Computers without screens", "Sixteen computers and no screen", ["servers"], dict(
            novice="On the left is a rack with sixteen servers. They are computers, but nobody sits in front of them, so none has a screen or a keyboard. That is fine until one of them hangs.",
            standard="A rack with sixteen servers, none with a screen. That is fine until one of them stops answering.",
            expert="16 headless servers."), ms=19_000),
        beat("the-drawer", "A drawer one unit high", "One drawer for all of them", ["drawer", "screen", "keys", "switch"], dict(
            novice="At the top right is a drawer. Pushed in, it is as flat as one server. Pulled out, its lid folds up and becomes a screen. Behind it a switch holds a cable from "
                   "every server.",
            standard="The FPM185 is a drawer one rack unit high, with an 18.5-inch screen and a keyboard. The switch behind it is cabled to all sixteen servers.",
            expert="FPM185, 1U, with the KVM behind it."), whole=True),
        beat("all-quiet", "Shut, on most days", "All is well, and the drawer is shut", ["servers", "drawer"], dict(
            novice="Most days the drawer stays shut. Then, one Tuesday, server 7 stops answering. Someone walks to the rack and takes hold of the handle.",
            standard="Usually the drawer is shut and nobody misses it. Then server 7 stops answering, and somebody walks to the rack.",
            expert="No sessions. Server 7 goes dark."), whole=True, ms=24_000,
             question=question(L, dict(novice="The drawer is joined to sixteen servers. How many can the person in front of it watch at once?",
                                       standard="Sixteen servers are cabled to one drawer. How many can be watched on it at once?", expert="Targets visible on the local console at once?"),
                               [(dict(novice="All sixteen, in small pictures", standard="Sixteen, as small pictures", expert="16, tiled"), False),
                                (dict(novice="Four, one in each quarter of the screen", standard="Four, a quarter each", expert="Four, quad view"), False),
                                (dict(novice="One, and then the next", standard="Just one", expert="One session"), True)],
                               dict(novice="The switch joins the screen to one server. To see another, one has to change over.",
                                    standard="The switch connects the screen with one server at a time.", expert="One local session, one target."))),
        beat(SIGNATURE_STEP_ID, "One at a time", "One server on the screen, fifteen unseen", ["servers", "switch", "screen"], dict(
            novice="Server 7 is on the screen, in yellow. Now look at the other fifteen, in grey. Perhaps one of them is saying something important. Nobody is reading it. Sixteen cables lead "
                   "here, but it is one screen, sixteen times in turn. Usually that is enough, because one only comes here when something is already wrong.",
            standard="Server 7 is on the screen, in yellow. The other fifteen are grey: whatever they are saying, nobody reads it. The drawer is one screen sixteen times in turn. "
                     "That usually does, because people come here when something is already wrong.",
            expert="One target visible, 15 not. Multiplexed, not monitored."), whole=True, ms=35_000),
        beat("from-afar", "Two more, and then no more", "A third colleague finds no place", ["far-places", "network", "colleague-1", "colleague-2", "colleague-3"], dict(
            novice="The switch also has two places for people far away. Two colleagues watch servers 3 and 12, in blue. The third finds no place. Three of sixteen servers are watched, and "
                   "with this switch it will never be more.",
            standard="Two people can look over the network, in blue. The third is turned away. So at most three of sixteen servers are ever watched.",
            expert="Two IP sessions, third blocked. Ceiling: 3 of 16."), whole=True, ms=25_000),
        beat("without-network", "When the network is gone", "The network fails, and the drawer doesn't", ["network", "drawer", "colleague-1", "colleague-2", "colleague-3"], dict(
            novice="Then the network breaks. Everyone far away has lost the picture. The drawer still shows server 7, because it hangs on plain cables. It is slow, it is small, and one has to "
                   "walk to it. On a day like this it is what is left.",
            standard="The network fails, and with it every picture far away. The drawer goes on, since it needs only power, the switch and a cable. That is its reason to exist.",
            expert="LAN down: IP sessions lost, local path intact. Break-glass."), whole=True, ms=27_000),
        beat("who-needs-it", "Who needs one", "The network fails, and the drawer doesn't", ["servers", "drawer"], dict(
            novice="For one rack looked after by people nearby it makes sense. For a hall with hundreds of servers it doesn't: there each server shows its own screen over the network, and a "
                   "screen on a trolley serves for the rest. And let the servers send a message when they are in trouble. The drawer won't tell you.",
            standard="It suits a single rack with somebody nearby. In a large hall each server's own remote access does the daily work, and one screen on a trolley covers the "
                     "rest. Either way, let the servers raise alarms, because the drawer can't.",
            expert="Good for a lone rack. At scale use iDRAC on its own network plus a crash cart, and alerting regardless."), whole=True, ms=26_000),
    ],
)
