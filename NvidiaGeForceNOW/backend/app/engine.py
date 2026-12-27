"""Pure stream engine for the NVIDIA GeForce NOW twin.

``simulate()`` returns the deterministic trace of one cloud-gaming session:
a device with no gaming GPU, a rig assigned in an NVIDIA data center, the
game launched there, one click followed stage by stage around the
input-to-photon loop, a second of steady stream, a drop in the network's
capacity, the stream's adaptation to it, and the end of the session. Same
purity rule as every twin in this repo: no FastAPI, no IO, no timers, no
randomness — the frontend owns the playback clock.

The one idea is that the round trip is a budget. Three pieces of arithmetic
carry it, and none of them is a constant written into the trace:

* :func:`stage_ledger` builds the seven stage times of one round trip, in
  integer microseconds, from the path's one-way delay, the frame's size, the
  path's capacity and any queueing. ``round_trip_us`` is their sum with no
  tolerance. :func:`local_ledger` is the counterfactual: the same click on a
  local gaming PC, with the four streaming stages removed.
* The bit ledger: :func:`raw_bps` computes uncompressed pixels per second
  from the stream's mode, and the compression ratio is that divided by the
  encoded bitrate.
* :func:`run_queue` is a first-in-first-out queue at the path's bottleneck.
  Frames arrive at the frame rate, the path drains at its capacity, and a
  frame is past its deadline when the bits queued ahead of it would take
  longer than the receiver's slack to drain. ``frames_past_deadline`` is its
  count. Run over the degraded second with the stream's step down it gives
  38 late frames and an empty queue; run without the step down it gives a
  queue that never empties (``Arithmetic.late_frames_without_adapting``).

Two more counters read zero on every step, ``game_data_on_device_gb`` and
``render_watts_at_device``, and they are ledgered the way the
DellProPrecision7R1 twin's are: :func:`data_ledger` routes each placement to
where that kind of data is kept, and :func:`power_ledger` places each load
by where its region is drawn on the anatomy map. An unrouted kind, or a load
on a device-side region, lands at the device.

The honest cost is the network. The downlink holds the unique longest dwell
because it is the largest entry in the budget and the only one the player's
location and connection set. NVIDIA's requirements (connection speed per
mode, less than 80 ms of network latency) are NVIDIA's; the stage split,
the stream bitrates, the watts, the slack and the reaction time are
illustrative.
"""

from __future__ import annotations

from .anatomy import ANATOMY
from .leveling import L
from .models import Arithmetic, StreamState

# ---- The stream's modes -----------------------------------------------------

FPS = 120
MODE_4K = (3840, 2160)
MODE_1080P = (1920, 1080)
#: The lowest mode NVIDIA lists a connection speed for (15 Mbit/s for 720p
#: at 60 fps). Only the failure scenario in ``scenarios.py`` reaches it.
MODE_720P = (1280, 720)
FPS_FLOOR = 60
#: Uncompressed colour depth used for the raw side of the bit ledger.
BITS_PER_PIXEL = 24

#: Encoded stream bitrates, in bits per second. Illustrative: NVIDIA
#: publishes the connection it asks for (45 Mbit/s for 4K at 120 fps), not
#: the stream's own rate.
BITRATE_4K = 42_000_000
BITRATE_ADAPTED = 18_000_000
BITRATE_LOADING = 6_000_000

#: What the path can carry, in bits per second. Illustrative.
CAPACITY_GOOD = 100_000_000
CAPACITY_DEGRADED = 24_000_000

# ---- The millisecond ledger's inputs, in microseconds ------------------------

STAGES = ("input", "uplink", "render", "encode", "downlink", "decode", "display")
#: The stages that exist only because the game is streamed.
STREAMING_STAGES = ("uplink", "encode", "downlink", "decode")
NETWORK_STAGES = ("uplink", "downlink")

#: One-way network delay between the device and the data center.
#: Illustrative: 20 ms there and back, inside NVIDIA's "under 30 ms" claim.
PROPAGATION_US = 10_000
#: NVIDIA's stated requirement: less than 80 ms of network latency.
NETWORK_LIMIT_US = 80_000
INPUT_US = 1_000
RENDER_US = 7_000
DISPLAY_US = 5_000
#: Encode and decode time per frame, by mode. Illustrative.
CODEC_US = {MODE_4K: 3_000, MODE_1080P: 2_000, MODE_720P: 1_500}

#: How long a frame may wait in the bottleneck queue before it misses its
#: display slot: the receiver's jitter buffer, about two frames at 120 fps.
#: Illustrative.
SLACK_US = 16_000
#: Frames the sender keeps encoding at the old bitrate before it has seen
#: the congestion and stepped down: a tenth of a second. Illustrative.
REACTION_FRAMES = 12

# ---- The two zero ledgers -----------------------------------------------------

#: Where each kind of placement is kept. The values are ledger columns.
ROUTES: dict[str, str] = {
    "install": "cloud",  # the game's files, on cloud storage
    "shaders": "cloud",  # compiled shaders and caches the game writes
    "save": "cloud",     # the save, synced by the game's store
}

#: A placement of a kind the ledger has no route for is kept where a local
#: gaming PC keeps everything: on the device.
DEFAULT_ROUTE = "device"

_ZONE_OF = {r.id: r.zone for r in ANATOMY.regions}
DEVICE_REGIONS = tuple(r.id for r in ANATOMY.regions if r.zone == "device")


def data_ledger(placements: list[tuple[str, float]]) -> dict[str, float]:
    """Route each ``(kind, gigabytes)`` placement to where it is kept."""
    totals = {"cloud": 0.0, "device": 0.0}
    for kind, gigabytes in placements:
        totals[ROUTES.get(kind, DEFAULT_ROUTE)] += gigabytes
    return totals


def power_ledger(loads: dict[str, float]) -> dict[str, float]:
    """Sum each load's watts by where its region is drawn on the map.

    A region that is not in the cloud zone, including one that is not on
    the map at all, counts at the device.
    """
    totals = {"cloud": 0.0, "device": 0.0}
    for region_id, watts in loads.items():
        side = "cloud" if _ZONE_OF.get(region_id) == "cloud" else "device"
        totals[side] += watts
    return totals


# ---- The bit ledger -------------------------------------------------------------


def raw_bps(mode: tuple[int, int], fps: int) -> int:
    """Uncompressed bits per second: pixels x frames x bits per pixel."""
    return mode[0] * mode[1] * fps * BITS_PER_PIXEL


def frame_bits(bitrate_bps: int, fps: int) -> int:
    """The average size of one encoded frame."""
    return bitrate_bps // fps


def frame_megabytes(mode: tuple[int, int]) -> float:
    """One decoded frame held in memory at 4 bytes per pixel."""
    return round(mode[0] * mode[1] * 4 / 1_000_000, 1)


# ---- The millisecond ledger -------------------------------------------------------


def transit_us(bits: int, capacity_bps: int) -> int:
    """Time to push ``bits`` through a path of ``capacity_bps``."""
    return bits * 1_000_000 // capacity_bps


def stage_ledger(
    mode: tuple[int, int] = MODE_4K,
    bitrate_bps: int = BITRATE_4K,
    capacity_bps: int = CAPACITY_GOOD,
    propagation_us: int = PROPAGATION_US,
    queue_us: int = 0,
    fps: int = FPS,
    display_us: int = DISPLAY_US,
) -> dict[str, int]:
    """The seven stages of one streamed round trip, in microseconds.

    The downlink is distance, plus the time to push the frame's bits through
    the path, plus any wait in the bottleneck queue. ``display_us`` is the
    display stage; a jitter buffer larger than :data:`SLACK_US` adds to it
    (``jitter.py``, DCI-140), because the buffer sits before the display.
    """
    return {
        "input": INPUT_US,
        "uplink": propagation_us,
        "render": RENDER_US,
        "encode": CODEC_US[mode],
        "downlink": propagation_us
        + transit_us(frame_bits(bitrate_bps, fps), capacity_bps)
        + queue_us,
        "decode": CODEC_US[mode],
        "display": display_us,
    }


def local_ledger() -> dict[str, int]:
    """The same click on a local gaming PC: no network, no codec."""
    ledger = stage_ledger()
    return {k: (0 if k in STREAMING_STAGES else v) for k, v in ledger.items()}


def round_trip_us(ledger: dict[str, int]) -> int:
    return sum(ledger[stage] for stage in STAGES)


# ---- Frames against the deadline ----------------------------------------------------


def run_queue(
    frames: list[int],
    capacity_bps: int,
    fps: int = FPS,
    slack_us: int = SLACK_US,
    backlog_bits: int = 0,
) -> dict[str, int]:
    """Send ``frames`` (sizes in bits, one per frame interval) through a
    first-in-first-out bottleneck of ``capacity_bps``.

    A frame is late when the bits already queued ahead of it take longer
    than ``slack_us`` to drain. Returns the number late, the backlog left
    at the end, and the largest backlog seen.
    """
    drain_per_frame = capacity_bps // fps
    late = 0
    peak = backlog_bits
    for bits in frames:
        if backlog_bits * 1_000_000 > slack_us * capacity_bps:
            late += 1
        backlog_bits = max(0, backlog_bits + bits - drain_per_frame)
        peak = max(peak, backlog_bits)
    return {"late": late, "backlog": backlog_bits, "peak": peak}


def run_queue_dropping(
    frames: list[int],
    capacity_bps: int,
    fps: int = FPS,
    slack_us: int = SLACK_US,
    backlog_bits: int = 0,
) -> dict[str, int]:
    """The same bottleneck with a sender that has no smaller frame to offer.

    A frame that would be late (the bits queued ahead of it take longer
    than ``slack_us`` to drain) is not sent at all: it is dropped at the
    sender and counted. Every frame that is sent therefore arrives inside
    its deadline. Returns the number sent, the number dropped, the backlog
    left and the largest backlog seen. ``sent + dropped == len(frames)``.
    """
    drain_per_frame = capacity_bps // fps
    sent = 0
    dropped = 0
    peak = backlog_bits
    for bits in frames:
        if backlog_bits * 1_000_000 > slack_us * capacity_bps:
            dropped += 1
            bits = 0
        else:
            sent += 1
        backlog_bits = max(0, backlog_bits + bits - drain_per_frame)
        peak = max(peak, backlog_bits)
    return {"sent": sent, "dropped": dropped, "backlog": backlog_bits, "peak": peak}


def arithmetic() -> Arithmetic:
    """The trace's inputs and its counterfactuals, for the UI and the tests."""
    at_limit = stage_ledger(propagation_us=NETWORK_LIMIT_US // 2)
    stalled = run_queue([frame_bits(BITRATE_4K, FPS)] * FPS, CAPACITY_DEGRADED)
    local = local_ledger()
    return Arithmetic(
        local_round_trip_us=round_trip_us(local),
        local_ledger_us={stage: local[stage] for stage in STAGES},
        round_trip_at_limit_us=round_trip_us(at_limit),
        network_limit_us=NETWORK_LIMIT_US,
        late_frames_without_adapting=stalled["late"],
        stall_without_adapting_us=transit_us(stalled["backlog"], CAPACITY_DEGRADED),
        slack_us=SLACK_US,
        reaction_frames=REACTION_FRAMES,
        bits_per_pixel_raw=BITS_PER_PIXEL,
    )


# ---- The trace -------------------------------------------------------------------------

_LOOP = [
    "controls", "uplink", "dc-network", "game-cpu", "gpu", "encoder",
    "downlink", "app", "display",
]


def _loads(gpu=0.0, cpu=0.0, storage=0.0, net=0.0, facility=0.0) -> dict[str, float]:
    """Illustrative draws for this player's rig, keyed by region. The
    encoder is part of the GPU and is counted in its figure."""
    raw = {
        "gpu": gpu, "game-cpu": cpu, "game-storage": storage,
        "dc-network": net, "facility": facility,
    }
    return {k: v for k, v in raw.items() if v}


_PLAY_LOADS = dict(gpu=300.0, cpu=90.0, storage=6.0, net=10.0, facility=81.0)
_PLAY = dict(
    status="streaming", mode=MODE_4K, bitrate=BITRATE_4K,
    capacity=CAPACITY_GOOD, input=40.0, placements=[], frames=0,
)


def _steps() -> list[dict]:
    """The stream as a list of moments, before the ledgers are run over it.

    ``reached`` is how many of the seven stages the followed click has
    passed; ``frames`` is how many frames the step sends through the queue
    model at the step's bitrate and capacity.
    """
    return [
        dict(
            phase="idle",
            label="Idle — a launcher on a device with no gaming GPU",
            description=L(
                novice=(
                    "Start with the device on the left of the map. It "
                    "could be an old laptop, a handheld, a TV or a phone. "
                    "It is showing the GeForce NOW app, which is a list of "
                    "games. It has a screen, a way to take your input, and "
                    "a chip that can play video. It does not have a gaming "
                    "graphics card; the map draws a dashed outline where "
                    "one would be. Nothing on the right of the map belongs "
                    "to this player yet. Every counter reads zero. Three "
                    "of them are the ones to watch: the round trip, which "
                    "is about to be built up one step at a time, and two "
                    "that should never move at all, game data on the "
                    "device and watts spent drawing the game on the device."
                ),
                plain=(
                    "The device shows the GeForce NOW app and nothing "
                    "else. It has a display, input devices and a video "
                    "decoder, and no gaming graphics card: the map's "
                    "dashed outline marks where one would be. No rig is "
                    "assigned yet, so the right side of the map is dark. "
                    "The round trip ledger is empty, and game data on the "
                    "device and rendering watts at the device both read "
                    "zero."
                ),
                standard=(
                    "The device shows the GeForce NOW launcher. It can be "
                    "almost anything with a screen and a hardware video "
                    "decoder: NVIDIA lists Windows, macOS, Linux and "
                    "ChromeOS computers, phones, handhelds, smart TVs and "
                    "browsers. What it lacks is a gaming GPU, and the "
                    "map's dashed outline is where one would be. No rig "
                    "is assigned, so nothing in the data center is lit. "
                    "The millisecond ledger is empty and the two device "
                    "counters, game data on device and render watts at "
                    "device, start at zero. The session that follows "
                    "renders a 4K game at 120 frames per second, and the "
                    "claim under test is that neither device counter moves "
                    "while the round trip is paid for in full."
                ),
                technical=(
                    "Client idle in the launcher: display, HID, hardware "
                    "decode, no gaming GPU (ghost region unlit for the "
                    "whole trace). No rig assigned. Stage ledger all 0; "
                    "gameDataOnDeviceGb = 0, renderWattsAtDevice = 0."
                ),
                expert="Client idle, no rig. Ledger empty; device counters 0.",
            ),
            active=["display", "app"],
            status="none", mode=None, bitrate=0, capacity=CAPACITY_GOOD,
            reached=0, frames=0, placements=[], loads=_loads(), input=0.0, cost=1,
        ),
        dict(
            phase="connect",
            label="Connect — a rig is assigned in the nearest data center",
            description=L(
                novice=(
                    "The player picks a game and presses play. The app "
                    "asks NVIDIA for a rig, which is a share of a powerful "
                    "computer in a data center. NVIDIA picks a data center "
                    "close to the player, because distance costs time on "
                    "every click later. Paying members get a rig quickly. "
                    "Free members wait in a queue, and at busy times that "
                    "wait can be long. In this session the player is on "
                    "the top tier, called Ultimate, so the rig has one of "
                    "the fastest graphics chips NVIDIA rents out. The rig "
                    "wakes up and starts drawing a little power, and all "
                    "of it is counted on the right of the map."
                ),
                plain=(
                    "The player starts a game and the app requests a rig. "
                    "NVIDIA assigns one in a nearby data center, since "
                    "network distance is paid on every later click. Free "
                    "members queue for a basic rig; Performance and "
                    "Ultimate members get priority. This session is "
                    "Ultimate, so the rig is one NVIDIA describes as "
                    "GeForce RTX 5080-class. The rig idles at about 72 W "
                    "(illustrative), all of it in the data center."
                ),
                standard=(
                    "The player starts a game and the client asks for a "
                    "rig. The service assigns one in a nearby NVIDIA data "
                    "center, because the network delay to it is paid "
                    "twice on every later round trip. The tier decides "
                    "what is assigned and how soon: Free members queue "
                    "for a basic rig and, as reported, are limited to "
                    "one-hour sessions, and Performance and Ultimate members get "
                    "priority and, since January 2026, 100 hours of play "
                    "a month. This session is on Ultimate, on a rig NVIDIA "
                    "describes as GeForce RTX 5080-class; NVIDIA's terms "
                    "say the next available rig type is given when none "
                    "is free. The rig idles at about 72 W in "
                    "this twin (illustrative), counted in the cloud "
                    "column."
                ),
                technical=(
                    "Session request; rig assigned in a nearby data "
                    "center (network delay is paid twice per round trip). "
                    "Tier sets queue priority, rig class and session "
                    "limits. Ultimate here: RTX 5080-class per NVIDIA, "
                    "next available rig type as fallback (NVIDIA's terms). Rig idle ~72 W "
                    "(illustrative), cloud column only."
                ),
                expert=(
                    "Rig assigned nearby, RTX 5080-class (Ultimate). Idle "
                    "~72 W cloud-side, illustr."
                ),
            ),
            active=["display", "app", "uplink", "downlink", "dc-network", "facility"],
            status="starting", mode=None, bitrate=0, capacity=CAPACITY_GOOD,
            reached=0, frames=0, placements=[],
            loads=_loads(gpu=30.0, cpu=20.0, storage=5.0, net=5.0, facility=12.0),
            input=2.0, cost=2,
        ),
        dict(
            phase="launch",
            label="Launch — the game starts, in the cloud",
            description=L(
                novice=(
                    "The game starts on the rig. Its files, about 148 "
                    "gigabytes in this example, are read from storage in "
                    "the data center into the rig's memory. None of them "
                    "is downloaded to the player's device, which is why "
                    "there was no install to wait for. What the device "
                    "receives is a video of the loading screen. A loading "
                    "screen hardly changes from one picture to the next, "
                    "so it takes very few bits to send. The counter for "
                    "game data in the cloud jumps to 148 gigabytes. The "
                    "counter for game data on the device stays at zero. "
                    "The game itself is the player's own copy, bought "
                    "from a store such as Steam; NVIDIA rents out the "
                    "computer, not the game."
                ),
                plain=(
                    "The game launches on the rig from cloud storage: "
                    "148 GB in this twin (illustrative), read in the data "
                    "center. Nothing is installed on the device. The "
                    "stream begins at 4K and 120 frames per second, but a "
                    "loading screen is nearly static, so the encoder "
                    "needs only about 6 megabits per second. Game data in "
                    "the cloud reads 148 GB and game data on the device "
                    "reads zero. The game is the player's own copy from a "
                    "PC store."
                ),
                standard=(
                    "The game launches on the rig, from storage in the "
                    "data center: a 148 GB install in this twin "
                    "(illustrative). Most supported games are kept ready "
                    "to play; with Install-to-Play, paying members install "
                    "other games they own onto cloud storage. Either way "
                    "the data ledger routes the install to the cloud "
                    "column, and game data on device stays at zero. The "
                    "stream starts at 3840 x 2160 and 120 frames per "
                    "second. A loading screen barely changes between "
                    "frames, and a video encoder spends bits on change, "
                    "so the stream runs at about 6 megabits per second "
                    "against 23,888 of raw pixels: roughly 3,981 to 1. "
                    "The device holds one decoded frame, 33.2 MB, in "
                    "volatile memory."
                ),
                technical=(
                    "Launch from cloud storage: install 148 GB "
                    "(illustrative) routed to the cloud column, "
                    "gameDataOnDeviceGb = 0. Stream up at 4K120; a "
                    "near-static loading screen encodes at ~6 Mbit/s "
                    "against 23,888 Mbit/s raw, ~3,981:1. Client holds "
                    "one 33.2 MB decoded frame, volatile."
                ),
                expert=(
                    "Launch cloud-side: 148 GB install, 0 GB on device. "
                    "Loading screen ~6 Mbit/s, ~3,981:1."
                ),
            ),
            active=[
                "display", "app", "uplink", "downlink", "dc-network",
                "encoder", "gpu", "game-cpu", "game-storage", "facility",
            ],
            status="streaming", mode=MODE_4K, bitrate=BITRATE_LOADING,
            capacity=CAPACITY_GOOD, reached=0, frames=0,
            placements=[("install", 148.0)],
            loads=_loads(gpu=120.0, cpu=80.0, storage=12.0, net=8.0, facility=44.0),
            input=2.0, cost=3,
        ),
        dict(
            phase="input",
            label="Input — the click leaves the device",
            description=L(
                novice=(
                    "Now follow one click. The player presses the mouse "
                    "button. The device notices the press and the app "
                    "sends it off, which takes about 1 thousandth of a "
                    "second (a millisecond). Then the click has to travel "
                    "to the data center across the thin band at the "
                    "bottom of the map. That takes 10 milliseconds here. "
                    "On a computer with its own graphics card this trip "
                    "would not exist, because the game would be in the "
                    "same box as the mouse. The round trip counter now "
                    "reads 11 milliseconds, and nothing has happened in "
                    "the game yet."
                ),
                plain=(
                    "One click is now followed around the loop. The "
                    "device samples the click and the app sends it: 1 ms. "
                    "It crosses the uplink to the data center: 10 ms, "
                    "half of an assumed 20 ms of network latency. The "
                    "ledger reads 11 ms. On a local gaming PC the uplink "
                    "entry would be zero. The uplink is drawn thin "
                    "because input is only about 40 kilobits per second."
                ),
                standard=(
                    "One click is followed from here. The device samples "
                    "it and the client sends it, 1 ms in this twin. It "
                    "then crosses the uplink: 10 ms, one direction of an "
                    "assumed 20 ms of network latency. NVIDIA requires "
                    "less than 80 ms to one of its data centers and says "
                    "most players in supported regions see under 30 ms. "
                    "The ledger reads 11 ms, and the game has not yet "
                    "heard about the click. The uplink carries about 40 "
                    "kilobits per second of input, a thousandth of what "
                    "will come back, which is why the map draws it thin; "
                    "but it costs the same distance as the downlink."
                ),
                technical=(
                    "Followed click: HID sample and client send 1,000 us, "
                    "uplink 10,000 us (half of an assumed 20 ms RTT; "
                    "NVIDIA requires under 80 ms, claims under 30 ms for "
                    "most). Ledger 11,000 us. Input ~40 kbit/s."
                ),
                expert="Sample 1 ms + uplink 10 ms. Ledger 11 ms.",
            ),
            active=["controls", "app", "uplink"],
            reached=2, loads=_loads(**_PLAY_LOADS), cost=2, **_PLAY,
        ),
        dict(
            phase="render",
            label="Render — the rig simulates and draws the frame",
            description=L(
                novice=(
                    "The click arrives at the rig. The rig's processor "
                    "runs the game: it works out what the click does, "
                    "such as firing a shot. Then the graphics chip draws "
                    "the next picture, more than eight million coloured "
                    "dots. Together that takes 7 milliseconds here. This "
                    "is the part a gaming computer at home would also "
                    "do, and it is the part NVIDIA can speed up with "
                    "faster chips. It is also where the electricity goes: "
                    "about 487 watts for this one player, all of it in "
                    "the data center. The round trip counter reads 18 "
                    "milliseconds."
                ),
                plain=(
                    "The input reaches the rig. The processor advances "
                    "the game and the graphics chip (GPU) renders the "
                    "next frame: 7 ms together, a little under one frame "
                    "at 120 frames per second. The ledger reads 18 ms. "
                    "This stage also exists on a local gaming PC. The rig "
                    "draws about 487 W while playing (illustrative), all "
                    "in the cloud column; rendering watts at the device "
                    "stay at zero."
                ),
                standard=(
                    "The input arrives through the data-center network. "
                    "The processor, AMD Zen 5 according to NVIDIA, "
                    "advances the game's simulation, and the RTX "
                    "5080-class GPU renders the next 3840 x 2160 frame. "
                    "This twin charges 7 ms for both, a little under one "
                    "frame interval at 120 frames per second. The ledger "
                    "reads 18 ms. This is the one stage a faster GPU "
                    "shortens, and the one NVIDIA Reflex acts on by "
                    "removing queueing between the game and the GPU. The "
                    "power ledger places the rig's draw, about 487 W "
                    "while playing (illustrative; NVIDIA publishes no "
                    "figure), in the cloud column, and render watts at "
                    "device stay at zero."
                ),
                technical=(
                    "Sim + render 7,000 us on Zen 5 and the RTX "
                    "5080-class GPU (under one 8.33 ms frame interval). "
                    "Ledger 18,000 us. Rig ~487 W (illustrative) in the "
                    "cloud column; renderWattsAtDevice = 0. Reflex and a "
                    "faster GPU act on this stage only."
                ),
                expert="Sim+render 7 ms. Ledger 18 ms. ~487 W cloud-side.",
            ),
            active=["dc-network", "game-cpu", "gpu", "facility"],
            reached=3, loads=_loads(**_PLAY_LOADS), cost=3, **_PLAY,
        ),
        dict(
            phase="encode",
            label="Encode — 199 megabits become 350 kilobits",
            description=L(
                novice=(
                    "The picture is finished, but it is far too big to "
                    "send. One picture is about 199 million bits. The rig "
                    "makes 120 of them every second, which would be "
                    "nearly 24 billion bits a second, hundreds of times "
                    "more than a home internet connection can carry. So "
                    "the rig squeezes each picture with a video encoder, "
                    "the same kind of trick that makes video calls and "
                    "films possible to send. It mostly sends what changed "
                    "since the last picture. The result is about 350 "
                    "thousand bits per picture, and 42 million bits a "
                    "second. The encoder threw away all but one part in "
                    "569. This takes 3 milliseconds, and the counter "
                    "reads 21."
                ),
                plain=(
                    "The frame is captured and compressed by the GPU's "
                    "video encoder: 3 ms. Raw, a 4K frame is about 199 "
                    "megabits, and 120 of them a second is 23,888 megabits "
                    "per second. The stream is 42 megabits per second, "
                    "about 350 kilobits per frame. The compression ratio, "
                    "raw divided by sent, is about 569 to 1. The ledger "
                    "reads 21 ms. A local gaming PC skips this stage: it "
                    "sends the raw frame down a display cable."
                ),
                standard=(
                    "The rendered frame is captured and compressed by the "
                    "GPU's hardware encoder, 3 ms in this twin. This is "
                    "the bit ledger. Raw, the stream is 3840 x 2160 "
                    "pixels x 120 frames x 24 bits: 23,888 megabits per "
                    "second, or about 199 megabits per frame. The encoded "
                    "stream is 42 megabits per second, about 350 kilobits "
                    "per frame, so the encoder removes all but one part "
                    "in 569. NVIDIA asks for a 45 megabit connection for "
                    "this mode; the 42 is this twin's figure. NVIDIA's "
                    "Cinematic Quality Streaming mode uses AV1 with 4:4:4 "
                    "chroma sampling and an AI sharpening filter, and "
                    "NVIDIA recommends 100 megabits for it. The ledger "
                    "reads 21 ms. Encoding is a stage a local PC does not "
                    "have."
                ),
                technical=(
                    "Capture + hardware encode 3,000 us. Raw 3840 x 2160 "
                    "x 120 x 24 bit = 23,888 Mbit/s; stream 42 Mbit/s "
                    "(illustrative; NVIDIA asks for a 45 Mbit/s "
                    "connection), 350,000 bit per frame, ratio ~569:1. "
                    "Ledger 21,000 us. CQS on Ultimate: AV1, 4:4:4, AI "
                    "sharpening, 100 Mbit/s recommended (NVIDIA)."
                ),
                expert="Encode 3 ms; 23,888 to 42 Mbit/s, ~569:1. Ledger 21 ms.",
            ),
            active=["gpu", "encoder", "facility"],
            reached=4, loads=_loads(**_PLAY_LOADS), cost=2, **_PLAY,
        ),
        dict(
            phase="downlink",
            label="Downlink — the frame crosses the network",
            description=L(
                novice=(
                    "The squeezed picture now travels back to the player "
                    "across the thick band at the top of the map. This is "
                    "the slowest step of the whole loop: 13.5 "
                    "milliseconds. Ten of those are distance, the same as "
                    "on the way out. The other 3.5 are the time it takes "
                    "to push the picture's 350 thousand bits through a "
                    "connection that carries 100 million bits a second. "
                    "The counter reads 34.5 milliseconds. Add the trip "
                    "out and the network has now used 23.5 of them, more "
                    "than everything the rig did. NVIDIA cannot move the "
                    "player closer or make their home connection faster, "
                    "so this is the part of the budget it controls least, "
                    "and the reason the page stays on this step longest."
                ),
                plain=(
                    "The encoded frame crosses the downlink: 13.5 ms. "
                    "That is 10 ms of distance plus 3.5 ms to push "
                    "350,000 bits through a 100 megabit per second path. "
                    "The ledger reads 34.5 ms, and the network's two "
                    "crossings now total 23.5 ms, more than rendering, "
                    "encoding and decoding together. This is the largest "
                    "entry in the budget and the one that depends on "
                    "where the player lives and what connection they "
                    "have, so the trace dwells here longest."
                ),
                standard=(
                    "The encoded frame leaves through the data-center "
                    "network and crosses the downlink: 13.5 ms. It has "
                    "two parts on a clear path: 10 ms of one-way delay, "
                    "and 3.5 ms to serialize the frame, 350,000 bits "
                    "through a path of 100 megabits per second. The "
                    "ledger reads 34.5 ms. The network's two entries now "
                    "total 23.5 ms, more than every stage in the data "
                    "center together, and unlike those it is set by the "
                    "player's distance and connection. This is the "
                    "honest cost of renting the GPU, and it holds the "
                    "trace's longest dwell. NVIDIA recommends wired "
                    "Ethernet or 5 GHz Wi-Fi, and is working with "
                    "internet providers (it names Comcast, Deutsche "
                    "Telekom and BT Group) on low-latency delivery."
                ),
                technical=(
                    "Downlink 13,500 us: 10,000 one-way delay + 3,500 to "
                    "serialize 350,000 bit at 100 Mbit/s; queue 0. Ledger "
                    "34,500 us; network total 23,500, more than render + "
                    "encode + decode. Largest entry and the only "
                    "location-dependent one: the trace's unique longest "
                    "dwell."
                ),
                expert="Downlink 13.5 ms (10 + 3.5). Ledger 34.5; network 23.5.",
            ),
            active=["encoder", "dc-network", "downlink"],
            reached=5, loads=_loads(**_PLAY_LOADS), cost=6, **_PLAY,
        ),
        dict(
            phase="decode",
            label="Decode — the device unpacks the frame",
            description=L(
                novice=(
                    "The squeezed picture arrives at the device, and the "
                    "app unpacks it back into eight million coloured "
                    "dots. This is the only heavy work the device does, "
                    "and it is the same work it does to play any online "
                    "video. Most devices have a small chip made for "
                    "exactly this, which is why a thin laptop or a TV can "
                    "manage it. It takes 3 milliseconds. The counter "
                    "reads 37.5. The unpacked picture, about 33 megabytes, "
                    "sits in the device's memory until the next one "
                    "replaces it a moment later. It is a picture of the "
                    "game. The game is still in the data center."
                ),
                plain=(
                    "The device receives the frame and its hardware "
                    "video decoder unpacks it: 3 ms. The ledger reads "
                    "37.5 ms. Decoding is the device's only demanding "
                    "task, and it is the same task as playing a video, "
                    "which is why low-power devices can do it. The "
                    "decoded frame, 33.2 MB, is held in memory until the "
                    "next one replaces it. It is not game data, and the "
                    "device counter stays at zero."
                ),
                standard=(
                    "The client receives the frame and decodes it, "
                    "normally in the device's hardware video decoder: "
                    "3 ms in this twin. The ledger reads 37.5 ms. This "
                    "is the device's whole computational share of the "
                    "game, and it is media work, not rendering: this "
                    "repo's DellXPS14 twin shows a thin laptop doing "
                    "video playback on its low-power cores. The decoded "
                    "frame, 3840 x 2160 at 4 bytes per pixel or 33.2 MB, "
                    "sits in volatile memory until the next frame "
                    "overwrites it 8.3 ms later. The data ledger does not "
                    "count it as game data, and nothing the game owns has "
                    "been placed on the device."
                ),
                technical=(
                    "Client hardware decode 3,000 us. Ledger 37,500 us. "
                    "One decoded 33.2 MB frame held in volatile memory, "
                    "overwritten each frame interval; not routed as game "
                    "data. Device compute is media decode only."
                ),
                expert="Decode 3 ms. Ledger 37.5 ms. One volatile frame on device.",
            ),
            active=["app"],
            reached=6, loads=_loads(**_PLAY_LOADS), cost=2, **_PLAY,
        ),
        dict(
            phase="photon",
            label="Photon — the round trip closes at 42.5 ms",
            description=L(
                novice=(
                    "The screen shows the picture, and the player sees "
                    "what their click did. Screens redraw at fixed "
                    "moments, so the picture waits a little for the next "
                    "one: 5 milliseconds here. The loop is closed, and "
                    "the whole map is lit to show the path the click "
                    "took. Add the seven steps: 1 + 10 + 7 + 3 + 13.5 + 3 "
                    "+ 5 = 42.5 milliseconds, about a twenty-fifth of a "
                    "second. The two network steps are 23.5 of that, more "
                    "than half. If the game ran on a computer under the "
                    "desk, only three of the steps would exist and the "
                    "total would be 13 milliseconds. The other 29.5 are "
                    "what streaming costs. At the slowest connection "
                    "NVIDIA allows, the total would be 102.5."
                ),
                plain=(
                    "The display shows the frame: 5 ms to wait for the "
                    "next refresh and change the pixels. The round trip "
                    "is closed, and the ledger sums exactly: 1 + 10 + 7 "
                    "+ 3 + 13.5 + 3 + 5 = 42.5 ms. The network is 23.5 ms "
                    "of that, 55 percent. The same click on a local "
                    "gaming PC would have only input, render and display: "
                    "13 ms. Streaming adds 29.5 ms, most of it network. "
                    "At NVIDIA's limit of 80 ms of network latency the "
                    "same ledger gives 102.5 ms."
                ),
                standard=(
                    "The display scans the frame out, 5 ms in this twin, "
                    "and light leaves the screen: the photon in "
                    "input-to-photon. The round trip is closed and the "
                    "ledger sums with no tolerance: input 1 + uplink 10 + "
                    "render 7 + encode 3 + downlink 13.5 + decode 3 + "
                    "display 5 = 42.5 ms. The network's two crossings are "
                    "23.5 ms, 55 percent of the budget and more than any "
                    "other stage. Two counterfactuals come from the same "
                    "function. A local gaming PC has no uplink, encode, "
                    "downlink or decode: 13 ms, so streaming costs 29.5. "
                    "At NVIDIA's stated limit of 80 ms of network latency "
                    "the total is 102.5 ms. NVIDIA's own headline figures "
                    "are for a different mode: up to 360 frames per "
                    "second at 1080p with Reflex, where NVIDIA claims "
                    "click-to-pixel times as low as 30 ms. The stage split here is "
                    "illustrative; the sum is exact. For what happens to "
                    "the render stage alone, see this repo's NvidiaReflex "
                    "twin."
                ),
                technical=(
                    "Scan-out 5,000 us; loop closed. roundTripUs = 1,000 "
                    "+ 10,000 + 7,000 + 3,000 + 13,500 + 3,000 + 5,000 = "
                    "42,500 exactly; networkUs 23,500 (55%), the largest "
                    "term. Counterfactuals from the same ledger: local PC "
                    "13,000 (streaming stages zeroed), NVIDIA's 80 ms "
                    "network limit 102,500. Split illustrative; NVIDIA's "
                    "published figures are the 80 ms ceiling, its "
                    "sub-30 ms network claim and click-to-pixel as low "
                    "as 30 ms in the 360 fps mode."
                ),
                expert=(
                    "Display 5 ms. Round trip 42.5 ms exact; network 23.5. "
                    "Local 13; at the 80 ms limit 102.5."
                ),
            ),
            active=list(_LOOP),
            reached=7, loads=_loads(**_PLAY_LOADS), cost=4,
            **{**_PLAY, "frames": 1},
        ),
        dict(
            phase="steady",
            label="Steady — 120 frames a second, none late",
            description=L(
                novice=(
                    "That was one click and one picture. The stream does "
                    "this 120 times every second, and the pictures keep "
                    "coming whether or not the player clicks. Each one "
                    "has a deadline: it has to reach the device in time "
                    "for its turn on the screen. The connection can carry "
                    "100 million bits a second and the stream needs 42 "
                    "million, so nothing has to wait and no picture is "
                    "late. Over this one second the device received 42 "
                    "million bits of video, a little over 5 megabytes. "
                    "At that rate an hour of play is about 19 gigabytes "
                    "passing through the connection. None of it is kept: "
                    "the game data on the device is still zero."
                ),
                plain=(
                    "One second of steady stream: 120 frames, each about "
                    "350,000 bits, on a path that can carry 100 megabits "
                    "per second. The path drains faster than frames "
                    "arrive, so no frame waits and none is past its "
                    "deadline. The stream delivers 42 megabits in the "
                    "second, about 5.25 MB, or about 19 GB an hour. That "
                    "video passes through the device and is not stored; "
                    "game data on the device stays at zero. A cloud save "
                    "of 0.02 GB is written in the data center."
                ),
                standard=(
                    "One second of steady play. A queue model sends 120 "
                    "frames of 350,000 bits through a path that drains "
                    "833,333 bits per frame interval. Nothing queues, so "
                    "frames past deadline stays at zero; the deadline "
                    "here is 16 ms of waiting, the receiver's jitter "
                    "buffer, about two frames (illustrative). Each round "
                    "trip costs the same 42.5 ms. The stream delivers 42 "
                    "megabits in the second, 5.25 MB, which is about "
                    "19 GB an hour passing through the connection. None "
                    "of it is stored on the device. The game writes a "
                    "save, routed to the cloud column like the install. "
                    "This is the baseline the next two steps are measured "
                    "against."
                ),
                technical=(
                    "Steady second: 120 x 350,000 bit into a 100 Mbit/s "
                    "FIFO (drain 833,333 bit per interval), backlog 0, "
                    "framesPastDeadline 0 against 16,000 us of slack "
                    "(illustrative). Round trip 42,500 us. 42 Mbit "
                    "delivered, ~19 GB/h through the link, 0 stored. Save "
                    "routed cloud-side."
                ),
                expert="120 frames, 0 late, 42.5 ms each. ~19 GB/h through, 0 kept.",
            ),
            active=list(_LOOP) + ["facility"],
            reached=7, loads=_loads(**_PLAY_LOADS), cost=3,
            **{**_PLAY, "frames": FPS, "placements": [("save", 0.02)]},
        ),
        dict(
            phase="degrade",
            label="Degrade — the path narrows and frames miss the deadline",
            description=L(
                novice=(
                    "Now the connection gets worse. Perhaps someone else "
                    "in the house starts a big download, or the Wi-Fi "
                    "signal drops. The connection can now carry only 24 "
                    "million bits a second, and the stream is still "
                    "sending 42 million. More is arriving than can get "
                    "through, so pictures start to queue up, like cars at "
                    "a lane closure. The stream needs about a tenth of a "
                    "second, 12 pictures, to notice. In that time the "
                    "queue grows until a picture waits 75 milliseconds. "
                    "Nine of the 12 pictures arrive too late for their "
                    "turn on the screen. The round trip for a click right "
                    "now is 128.6 milliseconds, three times normal. The "
                    "player feels a stutter."
                ),
                plain=(
                    "The path's capacity falls from 100 to 24 megabits "
                    "per second while the stream is still sending 42. "
                    "Each frame adds 350,000 bits to the queue and the "
                    "path drains only 200,000, so the queue grows by "
                    "150,000 bits per frame. The stream takes 12 frames, "
                    "a tenth of a second, to react (illustrative). By "
                    "then the queue holds 1.8 megabits, a 75 ms wait, and "
                    "9 of the 12 frames have missed their deadline. A "
                    "click at the worst moment takes 128.6 ms."
                ),
                standard=(
                    "The path's capacity falls from 100 to 24 megabits "
                    "per second, as it might when a Wi-Fi signal weakens "
                    "or a household download starts, and the encoder is "
                    "still producing 42. The queue model shows what "
                    "follows. Each frame interval brings 350,000 bits "
                    "and drains 200,000, so the backlog grows by 150,000 "
                    "bits a frame. The sender needs time to see the "
                    "congestion, 12 frames in this twin (illustrative). "
                    "From the fourth frame on, the bits queued ahead take "
                    "more than the 16 ms of slack to drain: 9 of the 12 "
                    "frames are past their deadline. At the end of the "
                    "window the backlog is 1.8 megabits, 75 ms of "
                    "waiting, and the ledger for a click at that moment "
                    "is 128.6 ms, with 99.6 of it in the downlink. "
                    "Nothing in the data center got slower."
                ),
                technical=(
                    "Capacity 100 to 24 Mbit/s, stream still 42. Backlog "
                    "+150,000 bit per interval over a 12-frame reaction "
                    "window (illustrative): frames 3 to 11 exceed 16,000 "
                    "us of queue wait, framesPastDeadline = 9; backlog "
                    "1.8 Mbit = 75,000 us. Worst-case ledger 128,583 us "
                    "(downlink 99,583 = 10,000 + 14,583 + 75,000); every "
                    "cloud stage unchanged."
                ),
                expert=(
                    "24 Mbit/s path, 42 Mbit/s stream, 12-frame reaction: "
                    "9 late, 75 ms queue, 128.6 ms round trip."
                ),
            ),
            active=list(_LOOP) + ["facility"],
            reached=7, loads=_loads(**_PLAY_LOADS), cost=3,
            **{**_PLAY, "capacity": CAPACITY_DEGRADED, "frames": REACTION_FRAMES},
        ),
        dict(
            phase="adapt",
            label="Adapt — a smaller picture, back inside the deadline",
            description=L(
                novice=(
                    "The stream reacts. It cannot make the connection "
                    "faster, so it makes the pictures smaller: a quarter "
                    "as many dots, and 18 million bits a second instead "
                    "of 42. That is now less than the connection can "
                    "carry, so the queue starts to shrink. It takes a "
                    "little while to clear, and 29 more pictures are late "
                    "while it does. After that no picture is late. In "
                    "all, 38 pictures out of 120 missed their turn, about "
                    "a third of a second of stutter. The picture is "
                    "softer, and the round trip is back to 43 "
                    "milliseconds. If the stream had refused to shrink, "
                    "the queue would have grown without end: within one "
                    "second almost every picture would be late and the "
                    "game would be three quarters of a second behind."
                ),
                plain=(
                    "The stream steps down from 4K to 1080p and from 42 "
                    "to 18 megabits per second, below the path's 24. Each "
                    "frame now adds 150,000 bits and the path drains "
                    "200,000, so the backlog shrinks by 50,000 bits a "
                    "frame and is gone after 36 frames. While it drains, "
                    "29 more frames are late; after that, none. The total "
                    "is 38 late frames. The round trip returns to "
                    "43.25 ms at a lower resolution. Without the step "
                    "down, 117 of the 120 frames in the first second would be "
                    "late and the stream 750 ms behind."
                ),
                standard=(
                    "The stream adapts: the encoder steps down from 3840 "
                    "x 2160 at 42 megabits per second to 1920 x 1080 at "
                    "18, under the path's 24. The frame rate stays at "
                    "120. Each frame now brings 150,000 bits against "
                    "200,000 drained, so the 1.8 megabit backlog shrinks "
                    "by 50,000 bits a frame and is empty after 36 frames. "
                    "Until it falls under the slack, 29 more frames are "
                    "late; the count then stops at 38. The ledger "
                    "afterwards is 43.25 ms: encode and decode are "
                    "quicker on a smaller frame, and the downlink is "
                    "16.25 ms because each frame takes longer to "
                    "serialize on the narrower path. The counterfactual "
                    "is the same queue without the step down: 117 of 120 "
                    "frames late in the first second and a backlog of "
                    "750 ms, still growing. The stream gives up "
                    "resolution to keep its deadline. NVIDIA does not "
                    "publish its adaptation rules; the timing and the "
                    "chosen step are this twin's reading."
                ),
                technical=(
                    "Encoder steps to 1080p120 at 18 Mbit/s under a "
                    "24 Mbit/s path: backlog -50,000 bit per interval, "
                    "empty after 36 frames, 29 more late (total "
                    "framesPastDeadline 38 of 120), then 0. Ledger "
                    "43,250 us (codec 2,000 each way, downlink 16,250 = "
                    "10,000 + 6,250). Raw 5,972 Mbit/s, ~332:1. "
                    "Unadapted counterfactual: 117 of 120 late, backlog "
                    "750,000 us and growing. Adaptation rules "
                    "unpublished; this is the twin's reading."
                ),
                expert=(
                    "Step to 1080p/18 Mbit/s: queue drains in 36 frames, "
                    "38 late total, 43.25 ms. Unadapted: 117 of 120 late, "
                    "750 ms behind."
                ),
            ),
            active=list(_LOOP) + ["facility"],
            reached=7, loads=_loads(**_PLAY_LOADS), cost=4,
            **{
                **_PLAY, "mode": MODE_1080P, "bitrate": BITRATE_ADAPTED,
                "capacity": CAPACITY_DEGRADED, "frames": FPS - REACTION_FRAMES,
            },
        ),
        dict(
            phase="end",
            label="End — the device holds nothing",
            description=L(
                novice=(
                    "The player quits. The video stops, the last picture "
                    "leaves the device's memory, and the rig is handed "
                    "back to NVIDIA for the next person. Look at what is "
                    "left. On the device: nothing. No game was installed, "
                    "and no electricity was spent drawing it there. In "
                    "the data center: the game's files and the player's "
                    "save. Across the session 241 pictures were counted "
                    "and 38 were late, all in the moment the connection "
                    "got worse. That is the trade. The player did not "
                    "need a gaming computer, and in exchange every click "
                    "paid for two trips across the internet. Sessions "
                    "also have limits: paying members get 100 hours a "
                    "month."
                ),
                plain=(
                    "The session ends and the rig is released. The device "
                    "holds no frame and no game data, and it drew no "
                    "rendering watts at any step. The cloud column holds "
                    "the 148 GB install and the save. Of 241 frames "
                    "counted, 38 were past their deadline, all during the "
                    "capacity drop. The cost of the service was itemised "
                    "on the way: 29.5 ms added to every round trip, tens "
                    "of megabits of video, and a softer picture when the "
                    "network could not carry the sharp one."
                ),
                standard=(
                    "The player quits; the stream stops and the rig is "
                    "released for the next session. The device's frame "
                    "buffer is empty, and game data on device and render "
                    "watts at device have read zero on every step. The "
                    "dashed GPU outline was never lit. The cloud column "
                    "holds 148.02 GB: the install and the save. Frames "
                    "past deadline ends at 38 of 241 counted, every one "
                    "of them from the capacity drop and none from the "
                    "rig. The bill was itemised on the way: 29.5 ms more "
                    "than a local PC on every round trip, 23.5 of them "
                    "network; about 19 GB an hour of bandwidth; and "
                    "resolution given up when the path narrowed. Sessions "
                    "are also rationed: NVIDIA gives Performance and "
                    "Ultimate members 100 hours a month. This is the same "
                    "bargain as this repo's DellProPrecision7R1 and "
                    "DellThinClient twins, struck with a far tighter "
                    "deadline, and the opposite choice from the "
                    "NvidiaGeForceRTX5090 twin, where the GPU is in the "
                    "room."
                ),
                technical=(
                    "Session end, rig released. Device: no frame, "
                    "gameDataOnDeviceGb = 0 and renderWattsAtDevice = 0 "
                    "on every step, ghost region never lit. Cloud: 148.02 "
                    "GB. framesPastDeadline 38 of 241, all from the "
                    "capacity drop. Costs paid: +29,500 us per round trip "
                    "against local, ~19 GB/h, resolution under "
                    "congestion; 100 h monthly cap on paid tiers (NVIDIA)."
                ),
                expert=(
                    "End. Device 0 GB, 0 W throughout; cloud 148.02 GB. "
                    "38 of 241 frames late, all network."
                ),
            ),
            active=["display", "app"],
            status="ended", mode=None, bitrate=0, capacity=CAPACITY_GOOD,
            reached=0, frames=0, placements=[], loads=_loads(), input=0.0, cost=2,
        ),
    ]


def simulate() -> list[StreamState]:
    """The stream as pure data, with every ledger run over it."""
    return run(_steps())


def run(
    steps: list[dict],
    slack_us: int = SLACK_US,
    display_us: int = DISPLAY_US,
) -> list[StreamState]:
    """Run every ledger over a list of moments (see :func:`_steps`).

    Two optional keys exist for the failure scenario and are absent from
    every step of the happy path: ``fps`` (the step's frame rate, default
    :data:`FPS`) and ``drop`` (the sender drops a frame that would be late
    instead of queueing it). ``slack_us`` and ``display_us`` are the
    receiver's jitter buffer and the display stage; ``jitter.py`` sizes both
    from the path (DCI-140), and the defaults are the trace as it always was.
    """
    states: list[StreamState] = []
    on_device_gb = 0.0
    in_cloud_gb = 0.0
    frames_sent = 0
    late = 0
    dropped = 0
    backlog = 0
    for i, s in enumerate(steps):
        data = data_ledger(s["placements"])
        power = power_ledger(s["loads"])
        on_device_gb += data["device"]
        in_cloud_gb += data["cloud"]

        mode = s["mode"]
        fps = s.get("fps", FPS)
        queue_us = 0
        if s["frames"] and s.get("drop"):
            queue = run_queue_dropping(
                [frame_bits(s["bitrate"], fps)] * s["frames"],
                s["capacity"],
                fps=fps,
                slack_us=slack_us,
                backlog_bits=backlog,
            )
            backlog = queue["backlog"]
            dropped += queue["dropped"]
            frames_sent += queue["sent"]
            queue_us = transit_us(backlog, s["capacity"])
        elif s["frames"]:
            queue = run_queue(
                [frame_bits(s["bitrate"], fps)] * s["frames"],
                s["capacity"],
                fps=fps,
                slack_us=slack_us,
                backlog_bits=backlog,
            )
            backlog = queue["backlog"]
            late += queue["late"]
            frames_sent += s["frames"]
            queue_us = transit_us(backlog, s["capacity"])

        spent = dict.fromkeys(STAGES, 0)
        if s["reached"]:
            ledger = stage_ledger(
                mode, s["bitrate"], s["capacity"], queue_us=queue_us, fps=fps,
                display_us=display_us,
            )
            for stage in STAGES[: s["reached"]]:
                spent[stage] = ledger[stage]

        raw = raw_bps(mode, fps) if mode else 0
        states.append(
            StreamState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=s["active"],
                session_status=s["status"],
                stream_width=mode[0] if mode else 0,
                stream_height=mode[1] if mode else 0,
                stream_fps=fps if mode else 0,
                input_us=spent["input"],
                uplink_us=spent["uplink"],
                render_us=spent["render"],
                encode_us=spent["encode"],
                downlink_us=spent["downlink"],
                decode_us=spent["decode"],
                display_us=spent["display"],
                round_trip_us=sum(spent.values()),
                network_us=sum(spent[k] for k in NETWORK_STAGES),
                queue_delay_us=queue_us if s["reached"] >= 5 else 0,
                raw_mbps=round(raw / 1_000_000, 1),
                bitrate_mbps=s["bitrate"] / 1_000_000,
                compression_ratio=round(raw / s["bitrate"], 1) if s["bitrate"] else 0.0,
                link_capacity_mbps=s["capacity"] / 1_000_000,
                input_up_kbps=s["input"],
                frames_sent=frames_sent,
                frames_past_deadline=late,
                frames_dropped=dropped,
                game_data_on_device_gb=round(on_device_gb, 3),
                game_data_in_cloud_gb=round(in_cloud_gb, 3),
                render_watts_at_device=round(power["device"], 1),
                cloud_watts=round(power["cloud"], 1),
                device_frame_mb=frame_megabytes(mode) if mode else 0.0,
                cycle_cost=s["cost"],
            )
        )
    return states
