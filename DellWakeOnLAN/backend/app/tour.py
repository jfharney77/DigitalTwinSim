"""The tour: a call at two in the morning to computers that were told to listen."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "told-to-listen-and-deaf"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through an office at night, to see why computers that were told to listen don't hear.", standard="Seven stops with 500 desktops that are off, and one call that should start them.", expert="WoL across 500 clients: aux power, scope, drift."),
    beats=[
        beat("a-dark-office", "A dark office", "500 computers, and all of them are off", ["caller", "network-a", "network-b"], dict(
            novice="Each square is a computer, and all 500 are off. At two in the morning the program on the left is going to call them, so that they start and take an update. Nobody has to walk through the building.",
            standard="500 desktops in two networks, all off. At two in the morning a program will call them over the network to start them.", expert="500 clients in S5, two subnets."), ms=18_000),
        beat("off-is-not-off", "Off, with one ear open", "Off isn't quite off", ["mains", "ear", "light", "deep-sleep", "wake-setting"], dict(
            novice="Here is one of them, seen close. Its network port can stay awake on a little power from the wall and wait for its own number. Two settings in its menu matter: one allows waking, and one is called deep sleep. Tonight the call goes out for the "
                   "first time, and by morning it will be clear that something is wrong.",
            standard="One of them seen close. The network port can stay awake on a little power and wait for its own number. Two settings matter, waking by network and deep sleep. After the first night something will be wrong.", expert="NIC on aux power, two BIOS options."),
             whole=True, ms=30_000,
             question=question(L, dict(novice="A computer doesn't wake. You stand beside it, it is off, and you may look at only one thing. Which one tells you the most?",
                                       standard="A computer won't wake. You stand beside it, it is off, and you may look at one thing. Which?", expert="Client won't wake. One look, powered off. At what?"),
                               [(dict(novice="The little light next to the network cable", standard="The light at the network socket", expert="Link LED"), True),
                                (dict(novice="The screen, to see whether a message is on it", standard="The screen", expert="Display"), False),
                                (dict(novice="The fan, to hear whether it still turns", standard="The fan", expert="Fan"), False)],
                               dict(novice="If that light is on while the computer is off, the part that listens has power. If it's dark, nobody is listening.", standard="Lit while the computer is off, it shows that the port has power. Dark, nobody is listening.",
                                    expert="LED on in S5 means a powered NIC."))),
        beat(SIGNATURE_STEP_ID, "Told to listen, and deaf", "Told to listen, and deaf", ["wake-setting", "deep-sleep", "ear", "light", "network-a"], dict(
            novice="Two in the morning. The call goes out to 300 computers, and every one of them stays dark. On each, \"wake by network\" is on. Somebody made sure of it. But deep sleep is on as well, and it saves power by switching off the very part that should "
                   "listen. So each was told to listen and had its ears stopped, and not one of them said so. The little light at the back was dark on all 500. It would have told anybody who looked.",
            standard="The call reaches 300 computers, and none wakes. Waking by network is on everywhere, and so is deep sleep, which has switched off the port that should be listening. The two settings don't know of each other, and nothing reports the clash. Only the dark "
                     "light at the socket showed it, the evening before.",
            expert="WoL on and Deep Sleep on: NIC unpowered, 0 of 300. No alert, LED dark."), whole=True, ms=40_000),
        beat("one-setting", "One setting, and a whole network wakes", "Deep sleep is switched off", ["deep-sleep", "network-a", "network-b"], dict(
            novice="With deep sleep off the first network wakes, all 300. It costs a little power every night from now on. The blue ones could hear too, but the call never got to them.", standard="With deep sleep off, all 300 wake, for a little more power each night. The blue 200 could "
            "hear, and nobody called them.", expert="300 / 0 / 200."), whole=True, ms=20_000),
        beat("through-the-door", "Through the door", "The call goes to both networks", ["caller", "door", "network-b"], dict(
            novice="Now the call goes to both networks, and the door lets it through. Everybody wakes.", standard="The call goes to both networks, and the router passes it on. All 500 wake.", expert="Broadcast per subnet: 500."), whole=True, ms=16_000),
        beat("left-with-the-old", "It left with the old ones", "100 are replaced, and nobody thinks of it", ["network-a", "deep-sleep", "light"], dict(
            novice="In spring 100 computers are replaced, and these come with deep sleep on. The setting was inside the old ones and left with them. Nobody notices, because nothing complains.",
            standard="100 replacements come with deep sleep on, and they're deaf. The setting lives in each machine and leaves with it. Nothing reports that.", expert="Per-box state drifts on every swap."), whole=True, ms=22_000),
        beat("count-the-lights", "Count the lights", "Over the weekend, 40 plugs are pulled", ["mains", "light", "network-b"], dict(
            novice="And then somebody pulls 40 plugs. So look at the lights now and then, and give every new computer its settings before it gets a desk. For laptops in bags and on batteries don't count on this at all. Update those by day, and let them sleep as deeply as "
                   "they like.",
            standard="Without mains power nothing helps. Count the lights now and then, and set every replacement before it is put on a desk. Laptops on battery don't hear a call by design, so update them another way.",
            expert="AC only. Audit LEDs, bake settings into provisioning, and skip WoL for mobile clients."), whole=True, ms=28_000),
    ],
)
