"""Somebody who calls, two networks full of dark computers, and one of them seen close."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, NETWORK_A, NETWORK_B
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("caller", "caller", "The one who calls", (2, 2, 13, 22), dict(
        novice="A program on another computer that is awake all night. It knows the number of each of the 500 and sends out a message with that number in it. It gets no answer, so it can't tell who heard.",
        standard="The management program that sends the wake-up messages. Each holds the number of one network port. Nothing comes back, so it doesn't know who heard.",
        expert="Magic packet sender. Fire and forget.")),
    _r("door", "gateway", "The door between the networks", (2, 30, 13, 22), dict(
        novice="A router, the box that joins the two networks. By itself it doesn't pass on a call that is meant for everybody next door. Somebody has to tell it to.",
        standard="The router between the two networks. In this story it passes the call on only after somebody has allowed it.",
        expert="Router between subnets, directed broadcast off at first.")),
    _r("network-a", "room", f"First network, {NETWORK_A} computers", (21, 2, 37, 28), dict(
        novice="One square for each computer. Dark is off. Yellow has heard the call and started. Orange was called and didn't hear it.",
        standard="300 desktops, one square each. Yellow is awake, orange was called and is deaf.",
        expert="Subnet A, 300 clients."), grid=[20, 15]),
    _r("network-b", "room", f"Second network, {NETWORK_B} computers", (21, 33, 37, 19), dict(
        novice="The other 200, behind the door. Blue means that the call never got here. Yellow is awake, and orange was called and didn't hear it.",
        standard="200 desktops behind the router. Blue was never called, yellow is awake, orange was called and is deaf.",
        expert="Subnet B, 200 clients."), grid=[20, 10]),
    _r("computer", "computer", "One of them, seen close", (64, 2, 34, 50), dict(
        novice="One computer out of the 500, drawn large, with what decides whether it hears the call. In each step it is one of those that the step is about.",
        standard="One computer of the 500, drawn large. In each step it stands for the ones the step is about.",
        expert="Representative client for the step.")),
    _r("deep-sleep", "setting", "Setting: deep sleep", (65.5, 6, 13.5, 12), dict(
        novice="A setting in the computer's own menu, the one that can be opened while it starts. Switched on, it saves a little power while the computer is off, and it can do that only by switching off more parts. The network port is one of them.",
        standard="Deep Sleep Control in the BIOS. It lowers the power used while the computer is off, and it can switch off the network port for that.",
        expert="Deep Sleep Control, S4 and S5. Cuts NIC auxiliary power."), parent="computer"),
    _r("wake-setting", "setting", "Setting: wake by network", (83, 6, 13.5, 12), dict(
        novice="A setting in the same menu. It allows the network port to start the computer. It doesn't check whether the port is awake.",
        standard="Wake-on-LAN in the BIOS. It allows the network port to start the computer, and it has to be on.",
        expert="Wake-on-LAN enable."), parent="computer"),
    _r("ear", "port", "Network port, listening", (65.5, 22, 13.5, 12), dict(
        novice="The small part that stays awake when everything else is off. It waits for a message with its own number. It needs a little power all night.",
        standard="The network port. It can go on listening while the computer is off, if it gets power, and it starts the computer when its own number is called.",
        expert="NIC in D3 with auxiliary power."), parent="computer"),
    _r("light", "sign", "Light at the network socket", (83, 22, 13.5, 12), dict(
        novice="A tiny light next to the network cable at the back. If it is on while the computer is off, the port is awake. It is the only thing a person can look at to know.",
        standard="The link light at the back. Lit while the computer is off means that the port has power. Dell's guide says to check it.",
        expert="Link LED in S5: NIC powered."), parent="computer"),
    _r("mains", "plug", "The plug in the wall", (65.5, 38, 13.5, 12), dict(
        novice="Without it nobody listens. A laptop that runs on its battery doesn't hear the call either.",
        standard="Mains power. It is needed even by a laptop with a full battery.",
        expert="AC required, not on battery by design."), parent="computer"),
    _r("fast-start", "setting", "Windows: fast start", (83, 38, 13.5, 12), dict(
        novice="A setting in Windows that makes the computer start a little sooner, because it doesn't shut down completely. Dell says to switch it off where computers are to be woken.",
        standard="Windows's fast startup. Dell's guide says to switch it off for waking by network. In this story it is off everywhere.",
        expert="Fast Startup, hybrid S4. Off."), parent="computer"),
]

ANATOMY = IdeaAnatomy(
    id="wake-on-lan", name="Dell Wake-on-LAN", tagline="Starting a computer that is off with a message over the network",
    height=54, left_caption="Who calls", right_caption="What decides whether one computer hears it",
    kind_labels={"caller": "the program that calls", "gateway": "a router", "room": "computers in one network", "computer": "one computer", "setting": "settings", "port": "the part that listens", "sign": "what a person can see",
                 "plug": "power"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A computer that is off can be started from afar, if a small part of it stays awake. The network port listens all night for a message with its own number in it, and then it starts the computer. That costs a little power. So there is a second setting, "
               "deep sleep, which saves that power by switching off more parts, and the port is among them. The two settings stand in the same menu, and both can be on. Then the computer has been told to listen and can't hear, and it doesn't say so. The only "
               "sign is a small light at the back, next to the network cable. If it is dark, nobody is listening.",
        plain="A computer that is off can be started over the network, as long as its network port stays awake. The setting called deep sleep switches that port off to save power. With both settings on nothing wakes, and only a dark light at the network socket "
              "shows it.",
        standard="Wake-on-LAN lets the network port of a switched-off computer listen for a message with its own number and start the computer. Deep sleep saves power by cutting off more of the computer, the port included. Both can be on at once, and then the call "
                 "isn't heard. It also needs mains power, no fast start in Windows, and a call that reaches the right network. The light at the network socket tells beforehand who will hear.",
        technical="WoL from S3, S4 or S5 depending on the model, on AC only. Deep Sleep Control removes auxiliary power from the NIC and has to be off, as does Windows Fast Startup. Use a broadcast address for each subnet. Link LED in the off state is the test. "
                  "Defaults differ between models, so check after every hardware swap.",
        expert="NIC needs aux power in S5: Deep Sleep off, Fast Startup off, AC on, broadcast scoped right. Check link LEDs."),
    stats=[Stat(label="Wakes from", value="sleep, hibernation or off, depending on the model"), Stat(label="Power", value="from the wall, not on battery"), Stat(label="Deep sleep", value="has to be off"), Stat(label="Windows's fast start", value="has to be off"),
           Stat(label="How to check", value="the light at the network socket, with the computer off"), Stat(label="In this story", value="500 desktops, two networks")],
)
