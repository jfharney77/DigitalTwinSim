"""The tour: a phone in the aisle, a button, and one metre."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "within-one-metre"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A walk along a row of new servers that nobody can call yet, with a phone, a button and a trolley.",
            standard="Seven stops: how to reach a server that is on no network, and what it costs to have saved on the order.", expert="Quick Sync 2 and OMM, bring-up to OOB outage."),
    beats=[
        beat("small-computer-inside", "The computer inside the computer", "A small computer inside the server", ["rack", "small-computer"], dict(
            novice="On the left are twenty new servers. One of them is drawn large in the middle. The tall block in it is a small computer that looks after the server, day and night.",
            standard="Twenty new servers, and one close up. The tall block is its iDRAC, the small computer by which it is looked after.",
            expert="20 hosts; one expanded. iDRAC is the target of every path."), ms=18_000),
        beat("no-address-yet", "The desk can't call it yet", "Far away works only after near", ["desk", "network-box", "small-computer"], dict(
            novice="The person at the desk on the right would like to help. But a new server has no address on the network, so there is nothing to call. Somebody must go there first.",
            standard="The desk reaches a server over the network, and a new server has no address there. To be looked after from afar, it must first be visited.",
            expert="No iDRAC IP, no OOB access. First touch is local."), whole=True, ms=20_000),
        beat("the-trolley", "Twenty times the trolley", "Twenty new servers, no radio", ["rack", "trolley", "sockets"], dict(
            novice="The old way is a trolley with a screen and a keyboard, plugged into one server after another. The next picture shows the same servers with a small radio in the "
                   "front, and a button beside it. After signing in, that radio carries about ten metres.",
            standard="Without a radio, a screen is wheeled to each of the twenty. Next comes the same row ordered with a radio at the front and a button beside it. Once somebody "
                     "has signed in, it carries about ten metres.",
            expert="Crash cart × 20. Next: the same hosts with Quick Sync 2, about 10 m authenticated."), whole=True, ms=26_000,
             question=question(L, dict(novice="A stranger with the app stands in the street, ten metres away. Nobody is in the hall. What does the app show?",
                                       standard="A stranger with the app stands ten metres away, and nobody has touched the server. What do they see?",
                                       expert="OMM at 10 m, module untouched: what is visible?"),
                               [(dict(novice="The server's log, but nothing can be changed", standard="The log, read only", expert="Read-only data"), False),
                                (dict(novice="The server's name and a box that asks for the password", standard="Its name and a password prompt", expert="Advertised name, auth prompt"), False),
                                (dict(novice="Nothing, because the radio is asleep until somebody presses the button", standard="Nothing at all", expert="Nothing, it is asleep"), True)],
                               dict(novice="The radio sends nothing until somebody at the server presses the button, and even then it carries only about a metre until they sign in.",
                                    standard="The radio sleeps until the button is pressed, and before anyone signs in it carries about one metre.",
                                    expert="Button-gated, and attenuated to about 1 m before authentication."))),
        beat(SIGNATURE_STEP_ID, "Within one metre", "Twenty new servers, with the radio", ["phone", "reach", "button", "radio", "small-computer"], dict(
            novice="Somebody has pressed the button, and the lamp is on. The scale shows how far the radio carries now: about one metre. The phone is held inside that metre, and the "
                   "small computer asks it for the password. To be let in, you first have to stand there. All twenty servers have turned yellow, with no network and no trolley.",
            standard="A press on the button wakes the radio, and it carries about one metre. The phone inside that metre reaches the iDRAC, which asks for the password. So the first "
                     "key is standing there, and the second is the password. All twenty are in reach with no network.",
            expert="Presence first, credentials second. BLE at about 1 m, iDRAC login, 20 of 20 without OOB."), whole=True, ms=36_000),
        beat("bad-night", "When the network is gone", "The network box dies at night", ["network-box", "desk", "phone", "radio"], dict(
            novice="Months later the network box on the right breaks, and the desk sees nothing. The same button and the same phone still work, because they never needed the network.",
            standard="The management network fails and the desk is blind. The way from the aisle does not use that network, so it still works for all twenty.",
            expert="OOB down, Quick Sync path unaffected."), whole=True, ms=22_000),
        beat("saved-on-the-order", "What was saved on the order", "The same night, half ordered without", ["rack", "trolley", "sockets"], dict(
            novice="In the next hall half of the servers came without the radio. Ten strips are grey, and the trolley is rolling. It was cheaper on the day they were bought.",
            standard="Ten of these twenty were ordered without the radio. The trolley comes out for them. The choice was made with the order and shows on a night like this.",
            expert="Partial fit: 10 crash-cart visits. Decided at purchase."), whole=True, ms=22_000),
        beat("one-more-door", "One more door", "The same night, radio switched off", ["setting", "button", "radio"], dict(
            novice="A radio is also a way in, so its owner can lock it. In this hall it is locked for good reasons. Then the radio is of no use, and it should not have been bought. "
                   "Try your own mix under the map on the first page.",
            standard="Every way in has to be guarded, and an owner may switch this one off. A hall that will always do so should order the plain panel. Other mixes can be tried under "
                     "the map on the first page.",
            expert="Disabled by policy: then do not order it."), whole=True, ms=24_000),
    ],
)
