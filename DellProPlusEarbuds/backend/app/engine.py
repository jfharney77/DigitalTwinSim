"""Pure engine for the Dell Pro 5 Earbuds (EB525) twin, sold at launch as the
Dell Pro Plus Earbuds.

``simulate()`` returns the deterministic trace of one working day: the case
closed on a desk, the earbuds going in, two links coming up, music from a
phone, a call arriving on a laptop and taking the audio, the call ending, and
everything going back in the case. Same purity rule as every twin in this
repo: no FastAPI, no IO, no timers, no randomness. The frontend owns the
playback clock.

The day is a list of events run through a small state machine, so the counts
are computed, not typed in. Three counts are kept apart on every step and
``tests/test_engine.py`` recomputes each one from the host list:

* ``hosts_paired``: hosts in the pairing list. Dell's limit is 8.
* ``hosts_connected``: hosts with a live link. Dell's limit is 2.
* ``hosts_heard``: hosts whose audio is rendered. The twin's claim is that
  this is never more than 1.

    hosts_heard <= 1,  hosts_heard <= hosts_connected <= 2,
    hosts_connected <= hosts_paired <= 8

What is Dell's and what is the twin's. The two limits, Bluetooth 5.3, the
receiver, the pinch gestures, the listening modes and the management tools
are Dell's, from the product page and the User's Guide (``sources.json``).
Dell publishes no rule for which of two connected hosts is heard, so
``arbitrate`` is this twin's own model and every surface that shows it says
so: a call outranks media, and between equals the host already heard keeps
the audio. Whether the receiver's link counts as one of the two connections
is also not stated by Dell; the twin counts it. Times are illustrative. The
trace carries no battery
figure; the day planner in ``battery.py`` is a separate sum.
"""

from __future__ import annotations

from .leveling import L
from .models import ArbitrationRow, EarbudState, HostLink

#: Dell: "Maximum Number of Paired Devices Supported 8" (product page).
PAIRING_LIMIT = 8

#: Dell: "Maximum Number of Simultaneous Connections 2" (product page).
CONNECTION_LIMIT = 2

#: The twin's claim, which no state may break.
HEARD_LIMIT = 1

#: The twin's own ranking of what a host can be sending. Not Dell's.
PRIORITY = {"call": 2, "media": 1}

#: The pairing list on the day of the trace: (id, label, radio path, the map
#: region that stands for it). Five of the eight places are used. The hosts
#: and the day are invented for the example.
HOSTS = [
    ("laptop", "Laptop", "receiver", "laptop"),
    ("phone", "Phone", "bluetooth", "phone"),
    ("desk-pc", "Desk PC", "bluetooth", "desk-pc"),
    ("tablet", "Tablet, at home", "bluetooth", "elsewhere"),
    ("home-pc", "Home PC, at home", "bluetooth", "elsewhere"),
]

#: The regions between each connected host and the earbuds' controller.
PATH_REGIONS = {
    "laptop": ["laptop", "receiver", "receiver-link", "multipoint"],
    "phone": ["phone", "bluetooth-link", "multipoint"],
    "desk-pc": ["desk-pc", "bluetooth-link", "multipoint"],
}


def arbitrate(wants: list[tuple[str, str]], incumbent: str | None) -> str | None:
    """Which host is heard. The twin's own rule; Dell does not publish one.

    ``wants`` lists (host, "call" or "media") in the order the hosts began to
    ask. The highest-ranked kind wins. Among hosts of that kind, the one
    already heard keeps the audio; failing that, the one that asked first.
    Returns ``None`` when nobody is asking. Never returns more than one host.
    """
    if not wants:
        return None
    for _, kind in wants:
        if kind not in PRIORITY:
            raise ValueError(f"unknown stream kind {kind!r}")
    top = max(PRIORITY[kind] for _, kind in wants)
    candidates = [host for host, kind in wants if PRIORITY[kind] == top]
    if incumbent in candidates:
        return incumbent
    return candidates[0]


def can_pair(paired: list[str]) -> bool:
    """Whether the pairing list has room (Dell's limit of 8)."""
    return len(paired) < PAIRING_LIMIT


def can_connect(connected: list[str]) -> bool:
    """Whether another live link is allowed (Dell's limit of 2)."""
    return len(connected) < CONNECTION_LIMIT


_TABLE = [
    ("call-over-media", "Phone, music", "A call rings on the laptop",
     [("phone", "media"), ("laptop", "call")], "phone",
     "The phone's music is paused",
     "A call outranks media."),
    ("media-under-call", "Laptop, a call", "The phone starts a video",
     [("laptop", "call"), ("phone", "media")], "laptop",
     "The phone's video is not heard",
     "Media does not interrupt a call."),
    ("media-over-media", "Phone, music", "The laptop plays a video",
     [("phone", "media"), ("laptop", "media")], "phone",
     "The laptop's video is not heard",
     "Between equals, the host already heard keeps the audio."),
    ("call-over-call", "Laptop, a call", "A second call rings on the phone",
     [("laptop", "call"), ("phone", "call")], "laptop",
     "The phone rings on its own",
     "Between equals, the host already heard keeps the audio."),
]

_LABEL = {host: label for host, label, _, _ in HOSTS}


def arbitration_table() -> list[ArbitrationRow]:
    """The rule, case by case, computed by ``arbitrate`` and never typed in."""
    rows: list[ArbitrationRow] = []
    for rid, incumbent_text, challenger_text, wants, incumbent, loser, basis in _TABLE:
        winner = arbitrate(wants, incumbent)
        rows.append(
            ArbitrationRow(
                id=rid,
                incumbent=incumbent_text,
                challenger=challenger_text,
                winner="incumbent" if winner == incumbent else "challenger",
                outcome=_LABEL[winner],
                loser=loser,
                basis=basis + " The twin's model, not Dell's.",
            )
        )
    return rows


ARBITRATION_NOTE = (
    "This table is the twin's own rule. Dell states that two devices can be "
    "connected at once and does not publish which one is heard when both "
    "have audio. Real earbuds may behave differently."
)


def _day() -> list[dict]:
    """The day as events with their prose. ``event`` is (kind, argument)."""
    return [
        dict(
            phase="case-closed",
            event=("start", None),
            label="Case closed: five hosts on the list, none connected",
            description=L(
                novice=(
                    "The earbuds are in their charging case and the lid is "
                    "shut. Over the past weeks they have been introduced to "
                    "five devices: a laptop, a phone, a desk PC, and a "
                    "tablet and a PC at home. Being introduced is called "
                    "pairing, and the earbuds remember each device in a "
                    "list. Dell says the list can hold up to eight. A place "
                    "on the list is only a memory. Right now none of the "
                    "five has a live radio link to the earbuds, and nothing "
                    "can be heard. Keep an eye on three numbers as the day "
                    "goes on: how many devices are on the list, how many "
                    "are connected, and how many you can actually hear."
                ),
                plain=(
                    "The earbuds are in the closed case. Their pairing list "
                    "holds five devices: laptop, phone, desk PC, and a "
                    "tablet and a PC at home. Dell's limit for the list is "
                    "eight. Pairing is a stored record, not a link. No "
                    "device is connected and none is heard."
                ),
                standard=(
                    "The earbuds sit in the closed charging case. Their "
                    "pairing list holds five hosts: a laptop, a phone, a "
                    "desk PC, and a tablet and a PC at home. Dell's limit "
                    "for the list is eight devices. A pairing is a stored "
                    "record, and it is not a link: no host is connected and "
                    "no host is heard. The three counts read five paired, "
                    "zero connected, zero heard."
                ),
                technical=(
                    "Case closed. Pairing list: 5 of Dell's 8 (laptop, "
                    "phone, desk PC, two off site). Links 0 of 2. Heard 0."
                ),
                expert="Closed case. Paired 5/8, connected 0/2, heard 0.",
            ),
            duration=1000, cost=1,
        ),
        dict(
            phase="paired",
            event=("open", None),
            label="Lid open, earbuds in, receiver into the laptop",
            description=L(
                novice=(
                    "The lid opens. The earbuds go into the ears, and the "
                    "small USB-C receiver that Dell's guide shows as a part "
                    "of the case is plugged into the laptop. A receiver is "
                    "a tiny radio that gives one computer its own link to "
                    "the earbuds. The earbuds start in noise cancelling "
                    "mode, which Dell calls Adaptive ANC: they listen to "
                    "the room and play its opposite so the room seems "
                    "quieter. Nothing has changed in the three numbers yet. "
                    "Five devices are remembered, and none is connected, "
                    "because opening the lid only starts the search."
                ),
                plain=(
                    "The lid opens, the earbuds go in, and the USB-C "
                    "receiver from the case goes into the laptop. The "
                    "earbuds are in Adaptive ANC, Dell's noise cancelling "
                    "mode. Still five paired, none connected: opening the "
                    "lid only starts the search for known devices."
                ),
                standard=(
                    "The lid opens and the earbuds go in. The Dell Wireless "
                    "Audio Receiver, which Dell's guide labels as a part of "
                    "the case, is plugged into the laptop's USB-C port. The "
                    "earbuds are in Adaptive ANC, the noise cancelling mode. "
                    "The counts have not moved: five paired, zero "
                    "connected. Opening the lid starts the search for hosts "
                    "the earbuds already know, and a link takes a moment "
                    "longer."
                ),
                technical=(
                    "Lid open, earbuds worn, HR024 receiver in the laptop's "
                    "USB-C port. Adaptive ANC on. Paired 5, connected 0: "
                    "advertising only."
                ),
                expert="Lid open, receiver plugged in, ANC on. Links 0.",
            ),
            duration=4000, cost=1,
        ),
        dict(
            phase="connected",
            event=("connect", "laptop"),
            label="The laptop connects through the receiver",
            description=L(
                novice=(
                    "The first link comes up. Dell's guide says that "
                    "opening the lid makes the earbuds pair with the "
                    "receiver automatically, and that a light on the "
                    "receiver turns blue when they are connected. So the "
                    "laptop now has a live link, and it runs through the "
                    "receiver, not through the laptop's own Bluetooth. Dell "
                    "calls this the recommended way to connect a computer. "
                    "One device is connected. Nothing is playing, so the "
                    "number of devices heard is still zero. Connected and "
                    "heard are different things."
                ),
                plain=(
                    "The laptop connects through the receiver. Dell's guide "
                    "says the earbuds pair with the receiver when the lid "
                    "opens and that the receiver's light turns blue once "
                    "connected. Dell calls the receiver the recommended "
                    "mode for a computer. One connected, none heard."
                ),
                standard=(
                    "The first link comes up, through the receiver. Dell's "
                    "guide says opening the lid pairs the earbuds with the "
                    "receiver automatically and that the receiver's LED "
                    "turns blue when they are connected; it calls the "
                    "receiver the recommended mode on a computer. One host "
                    "is connected. Nothing is playing, so zero are heard: a "
                    "live link carries no audio until a host sends some."
                ),
                technical=(
                    "Laptop link up via the receiver (auto on lid open, "
                    "receiver LED blue, per Dell's guide). Connected 1 of "
                    "2. Heard 0."
                ),
                expert="Receiver link up. Connected 1/2, heard 0.",
            ),
            duration=3000, cost=1,
        ),
        dict(
            phase="connected",
            event=("connect", "phone"),
            label="The phone connects over Bluetooth: both links are in use",
            description=L(
                novice=(
                    "The phone connects next, straight over Bluetooth, the "
                    "short range radio built into phones. Dell says these "
                    "earbuds use Bluetooth 5.3 and can be connected to two "
                    "devices at the same time. That is now the case: the "
                    "laptop through its receiver and the phone on "
                    "Bluetooth. This twin counts the receiver's link as one "
                    "of the two, which Dell does not spell out. The desk PC "
                    "is in the same room and is on the list, but there is "
                    "no third link for it. Five remembered, two connected, "
                    "none heard."
                ),
                plain=(
                    "The phone connects over Bluetooth 5.3. Dell allows two "
                    "simultaneous connections, and both are now in use: "
                    "laptop by receiver, phone by Bluetooth. The twin "
                    "counts the receiver as one of the two; Dell does not "
                    "say. The desk PC is paired and in the room, with no "
                    "link left for it. Five paired, two connected, none "
                    "heard."
                ),
                standard=(
                    "The phone connects directly over Bluetooth 5.3. Dell "
                    "states a maximum of two simultaneous connections, and "
                    "both are now taken: the laptop through the receiver "
                    "and the phone over Bluetooth. Counting the receiver's "
                    "link as one of the two is this twin's reading; Dell "
                    "does not state it. The desk PC is paired and within "
                    "range, and there is no third link for it to hold. "
                    "Five paired, two connected, zero heard."
                ),
                technical=(
                    "Phone link up over Bluetooth 5.3. Connected 2 of "
                    "Dell's 2 (receiver counted as one: the twin's "
                    "reading). Desk PC paired, in range, unlinked. Heard 0."
                ),
                expert="Phone on Bluetooth. Connected 2/2, paired 5, heard 0.",
            ),
            duration=3000, cost=1,
        ),
        dict(
            phase="connected",
            event=("manage", None),
            label="Dell Display and Peripheral Manager sees the earbuds",
            description=L(
                novice=(
                    "On the laptop, a Dell program called Dell Display and "
                    "Peripheral Manager shows the earbuds. Dell says it is "
                    "where a person changes what the pinch controls do, "
                    "sets the sound with an equaliser, switches adaptive "
                    "noise cancelling on or off, and installs new firmware, "
                    "which is the software inside the earbuds. It runs on "
                    "Windows. For a whole company, Dell points to a "
                    "separate cloud service, the Dell Device Management "
                    "Console. None of this plays any sound, so the three "
                    "numbers stay where they were."
                ),
                plain=(
                    "Dell Display and Peripheral Manager on the laptop "
                    "shows the earbuds. Dell says it sets the pinch "
                    "controls, the equaliser and adaptive ANC, and delivers "
                    "firmware updates; it runs on Windows. Fleets are "
                    "handled in the Dell Device Management Console. The "
                    "counts do not change."
                ),
                standard=(
                    "On the laptop, Dell Display and Peripheral Manager "
                    "lists the earbuds. Dell says it customises the earbud "
                    "controls, holds equaliser presets, toggles adaptive "
                    "ANC and delivers firmware updates, on Windows; the "
                    "phone's Dell Audio app can update firmware too. For a "
                    "fleet Dell points to the cloud-based Dell Device "
                    "Management Console. Management is not audio: five "
                    "paired, two connected, zero heard."
                ),
                technical=(
                    "DDPM (Windows) enumerates the earbuds: controls, EQ "
                    "presets, adaptive ANC toggle, firmware. Fleet: Dell "
                    "Device Management Console. Counts unchanged."
                ),
                expert="DDPM sees the earbuds. No audio; counts unchanged.",
            ),
            duration=20_000, cost=1,
        ),
        dict(
            phase="media",
            event=("play", "phone"),
            label="Music from the phone: one host is heard",
            description=L(
                novice=(
                    "Music starts on the phone, and it is the first sound "
                    "of the day. The number of devices heard goes from "
                    "zero to one. The music travels over the phone's "
                    "Bluetooth link to the earbuds and out through their "
                    "speakers. The laptop is still connected and is simply "
                    "silent, waiting. On the map, the phone's path is drawn "
                    "heavy and the laptop's path is drawn thin: both links "
                    "are alive, and one of them is carrying what you hear."
                ),
                plain=(
                    "The phone plays music. Hosts heard goes to one. The "
                    "audio runs over the phone's Bluetooth link to the "
                    "speakers. The laptop stays connected and silent. Five "
                    "paired, two connected, one heard."
                ),
                standard=(
                    "The phone starts playing music, and hosts heard goes "
                    "from zero to one. The stream runs over the phone's "
                    "Bluetooth link to the earbuds' speakers. The laptop's "
                    "link through the receiver stays up and carries "
                    "nothing. The chain now reads at full length: five "
                    "paired, two connected, one heard."
                ),
                technical=(
                    "Phone media over Bluetooth. Heard 1 (phone), waiting 1 "
                    "(laptop, receiver link idle), not linked 3. ANC on."
                ),
                expert="Phone media heard. 5 paired, 2 connected, 1 heard.",
            ),
            duration=1_500_000, cost=2,
        ),
        dict(
            phase="switch",
            event=("ring", "laptop"),
            label="A Teams call rings on the laptop: the call takes the audio",
            description=L(
                novice=(
                    "A Microsoft Teams call starts ringing on the laptop "
                    "while the phone's music is still playing. Two devices "
                    "now want the ears, and the earbuds have only one pair "
                    "of speakers. They do not mix the two. In this twin, "
                    "the call wins: the phone's music is paused, and the "
                    "ringing from the laptop is what you hear, arriving "
                    "through the receiver. The count of devices heard is "
                    "still one. It was the phone, and now it is the laptop. "
                    "Be clear about whose rule this is. Dell says two "
                    "devices can be connected at once and does not publish "
                    "which one is heard, so 'a call beats music' is this "
                    "twin's own model. The price of the switch is plain to "
                    "see: the music stopped."
                ),
                plain=(
                    "A Teams call rings on the laptop while the phone "
                    "plays. Two hosts want the audio and one can have it. "
                    "In this twin the call wins: the phone's music is "
                    "paused and the laptop's ringing is heard through the "
                    "receiver. Hosts heard stays at one. Dell does not "
                    "publish this rule; it is the twin's model."
                ),
                standard=(
                    "A Microsoft Teams call rings on the laptop while the "
                    "phone is playing. Two hosts now want the audio, and "
                    "the earbuds render one. The twin's rule decides: an "
                    "incoming call outranks media, so the phone's stream "
                    "is paused and the laptop's call audio is routed "
                    "through the receiver. Hosts heard is still one; the "
                    "host changed, the count did not. Dell states two "
                    "simultaneous connections and publishes no arbitration "
                    "order, so this order is the twin's own model. What "
                    "the switch costs is the paused music."
                ),
                technical=(
                    "Incoming Teams call on the laptop during phone media. "
                    "Wanting 2, heard 1. Twin's rule (not Dell's): call "
                    "outranks media. Phone paused; laptop heard over the "
                    "receiver link."
                ),
                expert=(
                    "Call on laptop preempts phone media (twin's rule). "
                    "Heard 1, phone paused."
                ),
            ),
            duration=2000, cost=4,
        ),
        dict(
            phase="call",
            event=("answer", "laptop"),
            label="Answered: the microphone path opens",
            description=L(
                novice=(
                    "A single pinch on the right earbud answers the call, "
                    "which is the control Dell's guide lists. Until now "
                    "sound has only travelled towards the ears. A call "
                    "needs the other direction too, so the microphones "
                    "switch on. Dell describes the microphone as AI "
                    "powered and built to recognise your voice and filter "
                    "out background noise. That filter sits only on the "
                    "way out, from your mouth to the other person; it does "
                    "nothing to what you hear. Dell's guide also gives a "
                    "practical reason to take calls through the receiver: "
                    "the earbuds' mute control does not stay in step with "
                    "the computer when the link is plain Bluetooth."
                ),
                plain=(
                    "One pinch on the right earbud answers (Dell's guide). "
                    "The microphone path opens for the first time. Dell "
                    "describes an AI powered microphone that recognises "
                    "your voice and filters background noise; it acts on "
                    "the outgoing sound only. Dell's guide says to use the "
                    "receiver because the mute button does not sync with "
                    "the computer over Bluetooth."
                ),
                standard=(
                    "A single pinch on the right earbud answers the call, "
                    "per Dell's control table. The uplink opens: the "
                    "microphones and the noise model now run, on the "
                    "outgoing path only. Dell describes the microphone as "
                    "AI-powered, engineered to recognise the wearer's "
                    "voice and filter background noise. Dell's guide gives "
                    "the reason this call belongs on the receiver: over "
                    "plain Bluetooth the earbuds' mute button does not "
                    "sync with the system. Still one host heard, the "
                    "laptop, now in both directions."
                ),
                technical=(
                    "Answer by single pinch, right earbud. Uplink open: "
                    "microphones and noise model, send path only. Mute "
                    "sync needs the receiver (Dell's guide). Heard 1, "
                    "laptop, duplex."
                ),
                expert="Call answered. Uplink and noise model on. Heard 1.",
            ),
            duration=5000, cost=2,
        ),
        dict(
            phase="call",
            event=("mode", "transparency"),
            label="Transparency for a colleague at the desk",
            description=L(
                novice=(
                    "A colleague walks up and says something. The wearer "
                    "holds a pinch for two seconds, which Dell's guide "
                    "lists as the way to move between noise cancelling, "
                    "off and transparency. Transparency does the reverse "
                    "of noise cancelling: it lets the room's sound in on "
                    "purpose, so you can hear a person beside you without "
                    "taking the earbuds out. Notice what did not change. "
                    "The call is still on the laptop, still through the "
                    "receiver, and it is still the only thing heard. The "
                    "listening mode is a setting on how you hear. It is "
                    "not a second source of audio."
                ),
                plain=(
                    "A colleague speaks. A two second pinch and hold "
                    "changes the listening mode (Dell's guide), here to "
                    "transparency, which lets room sound in. The call "
                    "stays on the laptop through the receiver. The mode "
                    "changes how you hear, and it does not change which "
                    "host is heard."
                ),
                standard=(
                    "A colleague speaks at the desk. A two-second pinch "
                    "and hold cycles the listening mode, per Dell's "
                    "control table, and the wearer stops on transparency, "
                    "which passes room sound through. Nothing else moves: "
                    "the laptop's call is still the one host heard, over "
                    "the receiver. The listening mode is a property of the "
                    "active state, and it is not a host."
                ),
                technical=(
                    "Two-second pinch and hold: ANC to transparency. "
                    "Active host, path and stream unchanged. Heard 1."
                ),
                expert="Mode to transparency. Routing unchanged.",
            ),
            duration=600_000, cost=1,
        ),
        dict(
            phase="resume",
            event=("hangup", "laptop"),
            label="The call ends: the phone's music comes back",
            description=L(
                novice=(
                    "The call ends with a double pinch, as Dell's guide "
                    "lists. The microphones switch off again. Only one "
                    "device still wants the ears, the phone, whose music "
                    "has been paused all this time. In this twin the "
                    "earbuds hand the audio back to it and the music picks "
                    "up. The wearer also holds a pinch to go back to noise "
                    "cancelling. Once more the number heard is one: it was "
                    "the laptop, and now it is the phone again. Handing "
                    "the audio back automatically is part of the twin's "
                    "model. Dell does not say what happens here."
                ),
                plain=(
                    "A double pinch ends the call (Dell's guide). The "
                    "microphone path closes. The phone is the only host "
                    "still asking, so in this twin its music resumes. The "
                    "wearer returns to ANC. One host heard, the phone. The "
                    "automatic resume is the twin's model, not Dell's."
                ),
                standard=(
                    "A double pinch ends the call, per Dell's control "
                    "table, and the uplink closes. The phone is now the "
                    "only host asking for the audio, so the twin's rule "
                    "returns it: the paused stream resumes over Bluetooth, "
                    "and the wearer goes back to ANC. Hosts heard is one "
                    "throughout, the laptop and then the phone, never "
                    "both. The automatic resume belongs to the twin's "
                    "model; Dell does not describe it."
                ),
                technical=(
                    "Call ended by double pinch. Uplink closed. Only the "
                    "phone wants audio: media resumes over Bluetooth "
                    "(twin's rule). ANC on. Heard 1."
                ),
                expert="Call over. Phone media resumes. Heard 1.",
            ),
            duration=3000, cost=2,
        ),
        dict(
            phase="docked",
            event=("dock", None),
            label="Back in the case, and the receiver with them",
            description=L(
                novice=(
                    "At the end of the day the music is stopped, the "
                    "earbuds go back into the case and the receiver is "
                    "unplugged from the laptop and put back with them. "
                    "Both links drop, so nothing is connected and nothing "
                    "is heard. The list is untouched: the same five "
                    "devices are remembered for tomorrow, and there is "
                    "still room for three more. Over the whole day the "
                    "list never went above Dell's eight, the live links "
                    "never went above Dell's two, and at no moment did "
                    "sound from two devices reach the ears together."
                ),
                plain=(
                    "The music stops, the earbuds go into the case and the "
                    "receiver goes back with them. Both links drop: zero "
                    "connected, zero heard. The pairing list still holds "
                    "five of Dell's eight. All day, no more than two were "
                    "connected and no more than one was heard."
                ),
                standard=(
                    "The music is stopped, the earbuds return to the case "
                    "and the receiver is unplugged and stored with them. "
                    "Both links drop: zero connected, zero heard. The "
                    "pairing list is unchanged at five of Dell's eight. "
                    "Across the day the list stayed within eight, the "
                    "links within Dell's two, and no state rendered two "
                    "hosts at once."
                ),
                technical=(
                    "Docked, receiver stored. Connected 0, heard 0, paired "
                    "5 of 8. Day's maxima: connected 2, heard 1."
                ),
                expert="Docked. Paired 5, connected 0, heard 0.",
            ),
            duration=10_000, cost=1,
        ),
    ]


def simulate() -> list[EarbudState]:
    """The day as pure data: the events run through the state machine."""
    paired = [host for host, _, _, _ in HOSTS]
    if len(paired) > PAIRING_LIMIT:
        raise ValueError("the pairing list is longer than Dell's limit")
    path_of = {host: path for host, _, path, _ in HOSTS}

    connected: list[str] = []
    wants: list[tuple[str, str]] = []   # (host, kind), in order of asking
    ringing: set[str] = set()
    heard: str | None = None
    case_open = False
    in_case = True
    receiver_in_case = True
    mode: str | None = None
    mic_open = False

    states: list[EarbudState] = []
    elapsed = 0
    for i, s in enumerate(_day()):
        kind, arg = s["event"]
        managed = False
        if kind == "start":
            pass
        elif kind == "open":
            case_open, in_case, receiver_in_case, mode = True, False, False, "anc"
        elif kind == "connect":
            if arg not in paired:
                raise ValueError(f"{arg!r} is not in the pairing list")
            if not can_connect(connected):
                raise ValueError("both connections are in use")
            connected.append(arg)
        elif kind == "manage":
            managed = True
        elif kind == "play":
            if arg not in connected:
                raise ValueError(f"{arg!r} is not connected")
            wants.append((arg, "media"))
        elif kind == "ring":
            if arg not in connected:
                raise ValueError(f"{arg!r} is not connected")
            wants.append((arg, "call"))
            ringing.add(arg)
        elif kind == "answer":
            ringing.discard(arg)
            mic_open = True
        elif kind == "mode":
            mode = arg
        elif kind == "hangup":
            wants = [w for w in wants if w != (arg, "call")]
            mic_open = False
            mode = "anc"
        elif kind == "dock":
            wants, connected = [], []
            ringing = set()
            case_open, in_case, receiver_in_case = False, True, True
            mode, mic_open = None, False
        else:
            raise ValueError(f"unknown event {kind!r}")

        heard = arbitrate(wants, heard)
        want_kind = dict(wants)
        if heard is not None and want_kind[heard] != "call":
            mic_open = False

        hosts: list[HostLink] = []
        for host, label, path, _ in HOSTS:
            if host not in connected:
                status = "paired"
            elif host == heard:
                if want_kind[host] == "media":
                    status = "playing"
                else:
                    status = "ringing" if host in ringing else "in-call"
            elif host in want_kind:
                status = "paused" if want_kind[host] == "media" else "ringing"
            else:
                status = "connected"
            hosts.append(
                HostLink(
                    id=host, label=label, path=path, status=status,
                    paired=True, connected=host in connected, heard=host == heard,
                )
            )

        n_paired = len(paired)
        n_connected = len(connected)
        n_heard = sum(1 for h in hosts if h.heard)

        heard_regions: list[str] = []
        if heard is not None:
            heard_regions = [*PATH_REGIONS[heard], "speakers"]
            if mic_open:
                heard_regions.append("mic-model")
        active: list[str] = []
        if kind in ("start", "open", "dock"):
            active.append("case")
        for host in connected:
            for rid in PATH_REGIONS[host]:
                if rid not in active:
                    active.append(rid)
        if not receiver_in_case and "receiver" not in active:
            active.append("receiver")
        if not in_case:
            for rid in ("multipoint", "listening-mode"):
                if rid not in active:
                    active.append(rid)
        if managed:
            active.append("ddpm")
        for rid in heard_regions:
            if rid not in active:
                active.append(rid)

        paused = [h.id for h in hosts if h.status == "paused"]
        elapsed += s["duration"]
        states.append(
            EarbudState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=active,
                heard_regions=heard_regions,
                hosts=hosts,
                hosts_paired=n_paired,
                hosts_connected=n_connected,
                hosts_heard=n_heard,
                hosts_waiting=n_connected - n_heard,
                hosts_not_linked=n_paired - n_connected,
                hosts_wanting=len(wants),
                hosts_heard_beyond_one=max(0, n_heard - HEARD_LIMIT),
                active_host=heard,
                active_path=path_of[heard] if heard else None,
                stream="none" if heard is None else want_kind[heard],
                paused_host=paused[0] if paused else None,
                listening_mode=mode,
                mic_open=mic_open,
                case_open=case_open,
                earbuds_in_case=in_case,
                receiver_in_case=receiver_in_case,
                elapsed_ms=elapsed,
                cycle_cost=s["cost"],
            )
        )
    return states
