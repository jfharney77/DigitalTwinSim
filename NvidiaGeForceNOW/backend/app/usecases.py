"""Use-case build sheets for the GeForce NOW twin — backend data.
Every ``category_id``/``option_id`` must resolve against catalog.py
(enforced in tests/test_catalog.py). All three players are representative,
not sourced customers, and each says so in its summary. Millisecond and
megabit figures are this twin's illustrative arithmetic unless labelled as
NVIDIA's requirement or as press reporting."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="living-room-4k",
        title="A 4K game on a computer that could not run it",
        summary=(
            "Representative: a five-year-old office desktop on a wired "
            "connection, a 4K 120 Hz monitor, and a new game it has no "
            "hope of rendering. This is the session the trace follows."
        ),
        narrative=[
            (
                "The desktop has integrated graphics. It can decode 4K "
                "video and that is all the game will ask of it. The game "
                "runs on an RTX 5080-class rig in an NVIDIA data center "
                "about 20 ms away by network, and arrives as a 42 megabit "
                "per second stream at 120 frames per second."
            ),
            (
                "Every click costs 42.5 ms from press to picture in this "
                "twin's ledger, against 13 ms if the same GPU were in the "
                "desktop. The difference, 29.5 ms, is the price of not "
                "buying the card, and 23.5 ms of it is the network. For a "
                "story-driven game that is hard to notice. The player "
                "installed nothing: the 148 GB of game is in the data "
                "center, and so are the 487 W it takes to draw it."
            ),
        ],
        config=[
            UseCaseItem(category_id="membership", option_id="ultimate", qty=1,
                        rationale="4K at 120 fps is above the Performance tier's 1440p at 60."),
            UseCaseItem(category_id="rig", option_id="rtx-5080-class", qty=1,
                        rationale="What the Ultimate tier assigns when one is free nearby."),
            UseCaseItem(category_id="stream-mode", option_id="4k-120", qty=1,
                        rationale="Matches the monitor; NVIDIA asks for a 45 Mbit/s connection."),
            UseCaseItem(category_id="stream-quality", option_id="balanced-stream", qty=1,
                        rationale="Cinematic Quality Streaming would sharpen text and, as reported, cap the frame rate at 60."),
            UseCaseItem(category_id="network", option_id="wired-ethernet", qty=1,
                        rationale="A cable keeps the downlink's entry at its minimum and the queue empty."),
            UseCaseItem(category_id="device", option_id="pc-mac-app", qty=1,
                        rationale="NVIDIA lists 4K at 120 fps for the native computer apps and supported smart TVs."),
            UseCaseItem(category_id="library", option_id="ready-to-play", qty=1,
                        rationale="No install on either side."),
            UseCaseItem(category_id="session-limits", option_id="monthly-100-hours", qty=1,
                        rationale="About three hours a day; enough for this player."),
        ],
        outcomes=[
            Stat(label="Game data on the device", value="0 GB"),
            Stat(label="Round trip, click to picture (illustrative)", value="42.5 ms, of which 23.5 ms is network"),
            Stat(label="The same click on a local gaming PC (illustrative)", value="13 ms"),
            Stat(label="Bandwidth used (illustrative)", value="About 19 GB an hour at 42 Mbit/s"),
        ],
    ),
    UseCase(
        id="competitive-360",
        title="A competitive shooter at 360 frames per second",
        summary=(
            "Representative: a player with a 360 Hz monitor on a fibre "
            "line near an NVIDIA data center, who wants the shortest "
            "round trip the service can give."
        ),
        narrative=[
            (
                "In a shooter the round trip is the game. The player "
                "gives up resolution for frame rate: 1080p at 360 frames "
                "per second. A frame interval falls from 8.3 ms to 2.8, "
                "so the waits to render and to display shrink, and Reflex "
                "stops a click from queueing behind a frame already "
                "being drawn. NVIDIA claims click-to-pixel times as low "
                "as 30 ms in this mode, and separately that most players "
                "see under 30 ms of network latency."
            ),
            (
                "The lesson of the ledger is sharper here than in the 4K "
                "case. Every entry NVIDIA controls has been cut, so the "
                "network's two crossings are a larger share of what is "
                "left. A player 10 ms from the data center gets the "
                "headline figure. A player 60 ms away, still inside "
                "NVIDIA's 80 ms requirement, cannot, and no setting will "
                "change that. NVIDIA asks for a 55 megabit connection for "
                "this mode."
            ),
        ],
        config=[
            UseCaseItem(category_id="membership", option_id="ultimate", qty=1,
                        rationale="The 240 and 360 fps modes are Ultimate only."),
            UseCaseItem(category_id="rig", option_id="rtx-5080-class", qty=1,
                        rationale="The frame rate has to be rendered before it can be streamed."),
            UseCaseItem(category_id="stream-mode", option_id="1080p-360", qty=1,
                        rationale="Frame rate over pixels; a deadline every 2.8 ms."),
            UseCaseItem(category_id="latency-features", option_id="reflex", qty=1,
                        rationale="Removes the queue in front of the GPU."),
            UseCaseItem(category_id="latency-features", option_id="high-frame-rate", qty=1,
                        rationale="Shorter waits at both ends of the loop."),
            UseCaseItem(category_id="network", option_id="wired-ethernet", qty=1,
                        rationale="Wi-Fi's variable delay would be larger than everything Reflex saved."),
            UseCaseItem(category_id="network", option_id="l4s-isp", qty=1,
                        rationale="Early congestion marking, where the provider offers it, shortens the reaction to a queue."),
            UseCaseItem(category_id="device", option_id="pc-mac-app", qty=1,
                        rationale="The native app, and a 360 Hz display to show the frames."),
        ],
        outcomes=[
            Stat(label="Click-to-pixel in this mode (NVIDIA's claim)", value="As low as 30 ms"),
            Stat(label="Connection NVIDIA asks for", value="55 Mbit/s"),
            Stat(label="Frame interval", value="2.8 ms at 360 fps, against 8.3 ms at 120"),
            Stat(label="What decides the result", value="Network distance to the data center"),
        ],
    ),
    UseCase(
        id="hotel-wifi-handheld",
        title="A handheld on Wi-Fi that keeps changing",
        summary=(
            "Representative: a traveller with a gaming handheld on hotel "
            "Wi-Fi, where the connection's capacity rises and falls with "
            "every other guest."
        ),
        narrative=[
            (
                "The handheld streams at its screen's resolution and 120 "
                "frames per second. Its own chip is doing video decode, "
                "which it can sustain for hours on battery. The "
                "connection is the unknown. When another guest starts a "
                "download, the capacity available to the stream falls "
                "below its bitrate, and the trace's degrade step plays "
                "out: frames queue, and for about a third of a second "
                "they arrive late."
            ),
            (
                "What the player sees is a short stutter and then a "
                "softer picture. In the trace's arithmetic the stream "
                "takes 12 frames to react, loses 38 frames in all, and "
                "then holds its deadline at a lower bitrate. Had it "
                "refused to step down, 117 of the 120 frames in that second would "
                "have been late and the game three quarters of a second "
                "behind the player's hands. A softer picture is the "
                "cheaper failure. NVIDIA does not publish its adaptation "
                "rules; these numbers are this twin's model."
            ),
        ],
        config=[
            UseCaseItem(category_id="membership", option_id="ultimate", qty=1,
                        rationale="Handheld modes above 60 fps need Ultimate (NVIDIA)."),
            UseCaseItem(category_id="rig", option_id="rtx-4080-class", qty=1,
                        rationale="Away from home the nearest data center may not have a 5080-class rig free; NVIDIA's terms give the next available rig type."),
            UseCaseItem(category_id="stream-mode", option_id="1080p-60", qty=1,
                        rationale="The mode the stream can hold when the hotel's network is busy."),
            UseCaseItem(category_id="network", option_id="wifi-5ghz", qty=1,
                        rationale="The only connection on offer, and the reason the stream must adapt."),
            UseCaseItem(category_id="device", option_id="handheld", qty=1,
                        rationale="Decode only; the battery lasts because the rendering watts are elsewhere."),
            UseCaseItem(category_id="library", option_id="install-to-play", qty=1,
                        rationale="A game outside the ready-to-play list, installed to cloud storage instead of the handheld's small drive."),
            UseCaseItem(category_id="session-limits", option_id="session-length", qty=1,
                        rationale="An evening's play fits inside one session."),
        ],
        outcomes=[
            Stat(label="Frames past deadline in the capacity drop (illustrative)", value="38 of 120, then none"),
            Stat(label="The same second without adapting (illustrative)", value="117 of 120 late, 750 ms behind and growing"),
            Stat(label="Rendering watts drawn from the handheld's battery", value="0 W; the device decodes video"),
            Stat(label="Adaptation rules", value="Not published by NVIDIA"),
        ],
    ),
]
