"""Catalog for the GeForce NOW twin — backend data.

Nine categories: what a player chooses, and what is chosen for them, when a
game is streamed from an NVIDIA data center. Each maps to regions of the map
via ``region_ids``; use cases in ``usecases.py`` reference these ids
(enforced in tests/test_catalog.py). Service facts are from the sources in
``anatomy.py``. Anything described as a claim is NVIDIA's; figures marked
"as reported" come from press coverage read second-hand; the millisecond and
megabit figures tied to this twin's trace are illustrative.
"""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="membership",
        name="Membership tier",
        blurb=(
            "The tier decides which rig a session gets, how soon, for how "
            "long, and what the stream may reach. It does not include "
            "games: the player brings their own from PC stores."
        ),
        limits="Performance and Ultimate: 100 hours of play a month, up to 15 unused hours roll over (NVIDIA)",
        region_ids=["gpu", "game-cpu"],
        options=[
            CatalogOption(
                id="ultimate",
                name="Ultimate",
                summary="RTX 5080-class rigs; up to 5K at 120 fps or 360 fps at 1080p. The tier this twin's trace runs on.",
                details=(
                    "NVIDIA's top tier, $19.99 a month in the United "
                    "States at the August 2025 announcement. NVIDIA says "
                    "it streams at up to 5K and 120 frames per second "
                    "with DLSS, or up to 360 frames per second at 1080p, "
                    "and that it has the longest sessions and lowest "
                    "latency; press coverage reports an eight-hour "
                    "session limit. The trace's 4K stream at 120 frames "
                    "per second needs this tier."
                ),
            ),
            CatalogOption(
                id="performance",
                name="Performance",
                summary="GeForce RTX rigs; up to 1440p at 60 fps (NVIDIA).",
                details=(
                    "The middle tier, $9.99 a month in the United States "
                    "at the August 2025 announcement. NVIDIA states up to "
                    "1440p at 60 frames per second; press coverage "
                    "reports six-hour sessions. At 60 frames per second a "
                    "frame interval is 16.7 ms, twice this trace's, so "
                    "the render and display entries of the ledger grow."
                ),
            ),
            CatalogOption(
                id="free",
                name="Free",
                summary="A basic rig, a queue, advertising, short sessions.",
                details=(
                    "NVIDIA describes free members as getting basic rigs "
                    "whose performance varies with the game and server "
                    "availability. Press coverage reports one-hour "
                    "sessions, advertising and a queue behind paying "
                    "members. The round trip has the same seven stages; "
                    "the queue comes before the first of them."
                ),
            ),
            CatalogOption(
                id="day-pass",
                name="Day Pass",
                summary="24 hours of a paid tier with no monthly commitment (NVIDIA).",
                details=(
                    "NVIDIA sells 24-hour access to premium rigs with "
                    "priority access, and says the cost can be applied to "
                    "a first month of membership. It is a way to measure "
                    "your own connection's share of the round trip before "
                    "subscribing."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="rig",
        name="Server rig",
        blurb=(
            "The computer the game actually runs on. The player does not "
            "pick it directly; the tier and what is free nearby do."
        ),
        limits="NVIDIA publishes the class of the rig, not its power draw or how many sessions share a server",
        region_ids=["gpu", "game-cpu", "dc-network", "facility"],
        options=[
            CatalogOption(
                id="rtx-5080-class",
                name="GeForce RTX 5080-class rig (Blackwell)",
                summary="62 teraflops, 48 GB frame buffer, AMD Zen 5, ConnectX-7 (NVIDIA).",
                details=(
                    "The Ultimate tier's rig since September 2025, with "
                    "the rollout reported complete in November 2025. "
                    "NVIDIA says Ultimate members get it for most games, "
                    "based on availability. NVIDIA calls it RTX "
                    "5080-class; the 48 GB "
                    "frame buffer shows it is a server part and not the "
                    "16 GB retail card. NVIDIA's membership page and FAQ "
                    "say DLSS 5, in games that support it, is available "
                    "only to Ultimate members on these rigs. In the "
                    "trace it renders a 4K frame in 7 ms (illustrative)."
                ),
            ),
            CatalogOption(
                id="rtx-4080-class",
                name="GeForce RTX 4080-class rig",
                summary="The previous Ultimate rig; taken here to be the fallback when no 5080-class rig is free.",
                details=(
                    "NVIDIA's membership terms say that when a plan's "
                    "rig is not available the member gets the next "
                    "available rig type, and its FAQ promises RTX 5080 "
                    "rigs for most games, not all. NVIDIA does not name "
                    "the fallback; the Ultimate rig before September "
                    "2025 was RTX 4080-class (Tom's Hardware), and "
                    "calling that the fallback is this twin's reading. "
                    "A slower GPU lengthens one entry of the ledger, "
                    "render, and leaves the network's 23.5 ms untouched."
                ),
            ),
            CatalogOption(
                id="basic-rig",
                name="Basic rig",
                summary="What free sessions run on; performance varies (NVIDIA).",
                details=(
                    "NVIDIA does not specify the basic rig's hardware. "
                    "This twin does not model it."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="stream-mode",
        name="Stream resolution and frame rate",
        blurb=(
            "The mode sets both ledgers at once. Pixels and frame rate "
            "set the raw bit rate the encoder starts from, and the frame "
            "rate sets how often a deadline comes round."
        ),
        limits="NVIDIA states a minimum connection for each mode; the stream's own bitrate is not published",
        region_ids=["encoder", "downlink", "display"],
        options=[
            CatalogOption(
                id="4k-120",
                name="4K at 120 fps",
                summary="NVIDIA asks for 45 Mbit/s. The trace's mode.",
                details=(
                    "3840 x 2160 at 120 frames per second: 23,888 megabits "
                    "per second raw at 24 bits per pixel. The trace "
                    "streams it at 42 megabits per second (illustrative), "
                    "about 569 to 1, with a deadline every 8.3 ms."
                ),
            ),
            CatalogOption(
                id="1080p-360",
                name="1080p at 360 fps (or 1440p at 240)",
                summary="NVIDIA asks for 55 Mbit/s. The competitive mode.",
                details=(
                    "Fewer pixels, three times the frames. A frame "
                    "interval is 2.8 ms, so render and display waits "
                    "shrink; NVIDIA pairs the mode with Reflex and "
                    "claims click-to-pixel times as low as 30 ms. "
                    "(NVIDIA's system requirements page asks for 55 "
                    "megabits; its FAQ says 48 for 1080p at 360.) "
                    "It needs a 360 Hz display, and "
                    "the network's share of the round trip gets larger, "
                    "not smaller, as everything else shrinks."
                ),
            ),
            CatalogOption(
                id="5k-120",
                name="5K at 120 fps",
                summary="NVIDIA asks for 65 Mbit/s. The Ultimate tier's ceiling.",
                details=(
                    "NVIDIA says DLSS 4 with Multi Frame Generation makes "
                    "this mode possible. Frame generation raises the "
                    "frames shown without raising how often the game "
                    "samples input, so it helps the picture more than the "
                    "round trip."
                ),
            ),
            CatalogOption(
                id="1080p-60",
                name="1080p at 60 fps",
                summary="NVIDIA asks for 25 Mbit/s. What most devices and connections can hold.",
                details=(
                    "The mode nearest to where the trace's stream lands "
                    "when it adapts (the trace keeps 120 frames per "
                    "second and sends 18 megabits, below what NVIDIA asks "
                    "for even this mode, so the picture is softer)."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="stream-quality",
        name="Encoding and picture quality",
        blurb=(
            "What the encoder is allowed to spend. More bits buy a "
            "cleaner picture and ask more of the downlink."
        ),
        limits="An encoded frame must still fit through the path before its deadline",
        region_ids=["encoder", "app"],
        options=[
            CatalogOption(
                id="balanced-stream",
                name="Standard stream",
                summary="The trace's stream: 42 Mbit/s at 4K and 120 fps (illustrative).",
                details=(
                    "A conventional game stream: colour stored at reduced "
                    "resolution (4:2:0 chroma sampling), which video "
                    "codecs assume and which softens small coloured text "
                    "slightly. The compression ratio of about 569 to 1 is "
                    "computed against 24-bit raw pixels."
                ),
            ),
            CatalogOption(
                id="cinematic-quality",
                name="Cinematic Quality Streaming",
                summary="AV1, 4:4:4 chroma, AI sharpening; 100 Mbit/s recommended (NVIDIA).",
                details=(
                    "An Ultimate-tier mode introduced with the Blackwell "
                    "rigs. Keeping colour at full resolution makes text "
                    "and fine detail sharper and costs bits; NVIDIA "
                    "recommends a 100 megabit connection. A Wccftech "
                    "hands-on reports that the Cinematic setting is "
                    "limited to 60 frames per second, and that a custom "
                    "mode keeps 120 with some of the features; NVIDIA's "
                    "own pages do not state the limit. It is a trade of "
                    "deadline frequency for picture."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="network",
        name="The player's connection",
        blurb=(
            "The part of the loop NVIDIA does not own, and the largest "
            "entry in the budget. It is crossed twice per round trip."
        ),
        limits="Less than 80 ms of network latency to an NVIDIA data center (NVIDIA)",
        region_ids=["uplink", "downlink"],
        options=[
            CatalogOption(
                id="wired-ethernet",
                name="Wired Ethernet to a fast line",
                summary="NVIDIA's first recommendation. The trace's 100 Mbit/s path with 20 ms of latency.",
                details=(
                    "A cable removes Wi-Fi's variable delay, and a line "
                    "well above the stream's bitrate keeps the queue "
                    "empty. In the trace this is the steady second: 120 "
                    "frames, none late."
                ),
            ),
            CatalogOption(
                id="wifi-5ghz",
                name="5 GHz Wi-Fi",
                summary="NVIDIA's alternative recommendation. Capacity varies with signal and neighbours.",
                details=(
                    "Wi-Fi's capacity changes from moment to moment. The "
                    "trace's drop from 100 to 24 megabits per second is "
                    "the kind of change a weak signal or a shared channel "
                    "produces, and the adaptation that follows is what "
                    "the player sees as a briefly softer picture."
                ),
            ),
            CatalogOption(
                id="l4s-isp",
                name="A provider with low-latency delivery",
                summary="NVIDIA names Comcast, Deutsche Telekom and BT Group as partners, and L4S for BT's planned trial.",
                details=(
                    "L4S (Low Latency, Low Loss, Scalable throughput) "
                    "lets the network mark packets as soon as a queue "
                    "starts to form, so a sender can slow down before "
                    "frames are late. In this twin's terms it would "
                    "shorten the 12-frame reaction window. The twin does "
                    "not model it; the window is illustrative."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="device",
        name="Client device",
        blurb=(
            "Anything with a screen, input and a video decoder. It sets "
            "the last two entries of the ledger and caps the mode."
        ),
        limits="Top modes need the native app on Windows, macOS or Linux and a display that can show them",
        region_ids=["display", "app", "controls", "gpu-space"],
        options=[
            CatalogOption(
                id="pc-mac-app",
                name="Native app on a computer",
                summary="Windows, macOS, Linux: every mode up to 5K at 120 and 360 fps (NVIDIA).",
                details=(
                    "The only clients NVIDIA lists for 5K and the 240 "
                    "and 360 frames-per-second modes; 4K at 120 is also "
                    "listed for supported smart TVs. The trace's "
                    "device is one of these with a 120 Hz 4K display."
                ),
            ),
            CatalogOption(
                id="browser-chromebook",
                name="Browser, Chromebook or phone",
                summary="Up to 1440p-class resolution at 120 fps on Ultimate (NVIDIA).",
                details=(
                    "No install at all on the device beyond a browser or "
                    "a small app. NVIDIA lists a 35 megabit connection "
                    "for the top mode on these clients; iPhone and iPad "
                    "are listed only up to 1080p at 60."
                ),
            ),
            CatalogOption(
                id="tv-shield",
                name="Smart TV or SHIELD TV",
                summary="Up to 4K; televisions add their own display delay.",
                details=(
                    "NVIDIA lists 4K at 60 on SHIELD TV and 4K at up to "
                    "120 on supported smart TVs. A television's picture "
                    "processing can add tens of milliseconds to the "
                    "display entry unless its game mode is on; that "
                    "delay is the TV's and is not in this trace."
                ),
            ),
            CatalogOption(
                id="handheld",
                name="Gaming handheld",
                summary="1440p-class at 90 or 120 fps on Ultimate (NVIDIA); up to 90 fps on Steam Deck.",
                details=(
                    "A handheld streams a game its own chip could not "
                    "run, and decoding video uses far less battery than "
                    "rendering. It is nearly always on Wi-Fi, so the "
                    "trace's degrade and adapt steps are its ordinary "
                    "life."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="latency-features",
        name="Latency features",
        blurb=(
            "What NVIDIA does to the entries of the ledger it controls. "
            "None of them moves the data center closer."
        ),
        limits="They act on render and display waits; the network's entries are unchanged",
        region_ids=["gpu", "game-cpu", "display"],
        options=[
            CatalogOption(
                id="reflex",
                name="NVIDIA Reflex in the cloud",
                summary="Removes queueing between the game and the GPU.",
                details=(
                    "Reflex makes the game sample input as late as "
                    "possible before rendering, so a click does not wait "
                    "behind a frame already in progress. It shortens the "
                    "render entry. This repo's NvidiaReflex twin is about "
                    "that stage on its own."
                ),
            ),
            CatalogOption(
                id="high-frame-rate",
                name="High frame-rate modes",
                summary="240 and 360 fps: shorter waits for the next frame at each end.",
                details=(
                    "At 360 frames per second a frame interval is 2.8 ms "
                    "instead of 8.3, which shrinks the wait to render and "
                    "the wait to display. NVIDIA's headline low-latency "
                    "claims are made in these modes."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="library",
        name="Games and where they are installed",
        blurb=(
            "GeForce NOW rents a computer, not games. The player links "
            "store accounts and plays what they already own, if the "
            "publisher has opted in."
        ),
        limits="A game must be supported or opted in to Install-to-Play; none is downloaded to the device",
        region_ids=["game-storage"],
        options=[
            CatalogOption(
                id="ready-to-play",
                name="Ready-to-play library",
                summary="Supported games kept installed in the data center.",
                details=(
                    "The trace's 148 GB launch (illustrative size) is "
                    "this case: the game is already on cloud storage and "
                    "starts without an install on either side."
                ),
            ),
            CatalogOption(
                id="install-to-play",
                name="Install-to-Play",
                summary="Paying members install other owned games to cloud storage; 100 GB single-session storage included (NVIDIA).",
                details=(
                    "Added in 2025; NVIDIA said it roughly doubled the "
                    "playable library to over 4,500 games, with more than "
                    "2,200 Steam titles opted in. Without a storage "
                    "add-on the install lasts for the session."
                ),
            ),
            CatalogOption(
                id="persistent-storage",
                name="Persistent storage add-on",
                summary="200 GB, 500 GB or 1 TB kept between sessions (NVIDIA; $2.99, $4.99, $7.99 a month at launch).",
                details=(
                    "Keeps Install-to-Play games installed in the cloud "
                    "between sessions. The gigabytes still land in the "
                    "cloud column of this twin's data ledger."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="session-limits",
        name="Session and playtime limits",
        blurb=(
            "A rented rig is shared over time, so the service rations "
            "it: per session and per month."
        ),
        limits="Session lengths are as reported by press; the 100-hour monthly figure is NVIDIA's",
        region_ids=["facility"],
        options=[
            CatalogOption(
                id="monthly-100-hours",
                name="100 hours a month",
                summary="Performance and Ultimate; up to 15 unused hours roll over; more can be bought (NVIDIA).",
                details=(
                    "NVIDIA's FAQ states the allowance and the rollover. "
                    "It applied to new members from January 2025; "
                    "NVIDIA's statement, as quoted by 9to5Google, kept "
                    "existing members unlimited until their first "
                    "billing date on or after January 1, 2026 (NVIDIA's "
                    "FAQ now gives January 15, 2026). NVIDIA sells extra "
                    "hours in 15-hour blocks, $2.99 on Performance and "
                    "$5.99 on Ultimate when announced. After the "
                    "allowance NVIDIA says "
                    "members can buy more or continue on basic rigs."
                ),
            ),
            CatalogOption(
                id="session-length",
                name="Session length",
                summary="About one hour free, six hours Performance, eight hours Ultimate, as reported.",
                details=(
                    "When a session reaches its limit it ends and the "
                    "rig is released, as in the trace's last step. "
                    "NVIDIA's terms point to a plan table for the "
                    "figures, which this twin could not read; its FAQ "
                    "says only that Ultimate has the longest sessions. "
                    "The hours are from 9to5Google (free) and PCGamesN "
                    "(paid tiers)."
                ),
            ),
        ],
    ),
]
