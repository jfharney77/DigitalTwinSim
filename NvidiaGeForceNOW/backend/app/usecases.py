"""Use-case build sheets for the GeForce NOW twin — backend data.
Every ``category_id``/``option_id`` must resolve against catalog.py
(enforced in tests/test_catalog.py). All three players are representative,
not sourced customers, and each says so in its summary. Millisecond and
megabit figures are this twin's illustrative arithmetic unless labelled as
NVIDIA's requirement or as press reporting."""

from __future__ import annotations

from .leveling import L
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
            L(
                standard=(
                    "The desktop has integrated graphics. It can decode 4K "
                    "video and that is all the game will ask of it. The game "
                    "runs on an RTX 5080-class rig in an NVIDIA data center "
                    "about 20 ms away by network, and arrives as a 42 megabit "
                    "per second stream at 120 frames per second."
                ),
                novice=(
                    "The desktop computer has only the basic graphics built "
                    "into its processor. It can play very sharp 4K video, and "
                    "that is all it will be asked to do. The game itself runs "
                    "on a powerful computer in an NVIDIA data centre. A signal "
                    "takes about 20 thousandths of a second to get there and "
                    "back. The game arrives as video, 120 pictures a second."
                ),
                expert=(
                    "Integrated graphics that can decode 4K, which is all that "
                    "is asked. The game runs on an RTX 5080-class rig about 20 "
                    "ms away and arrives as a 42 Mbit/s stream at 120 fps."
                ),
            ),
            L(
                standard=(
                    "Every click costs 42.5 ms from press to picture in this "
                    "twin's ledger, against 13 ms if the same GPU were in the "
                    "desktop. The difference, 29.5 ms, is the price of not "
                    "buying the card, and 23.5 ms of it is the network. For a "
                    "story-driven game that is hard to notice. The player "
                    "installed nothing: the 148 GB of game is in the data "
                    "center, and so are the 487 W it takes to draw it."
                ),
                novice=(
                    "In this twin's accounting, 42.5 thousandths of a second "
                    "pass between pressing a button and seeing the result. "
                    "With the same graphics processor inside the desktop it "
                    "would be 13. The difference, 29.5, is what the player "
                    "pays for not buying the graphics card, and most of it is "
                    "time spent crossing the network. In a game that is mainly "
                    "about its story, that is hard to notice. The player "
                    "installed nothing. The 148 GB game is in the data centre. "
                    "So are the 487 watts of electricity it takes to draw it."
                ),
                expert=(
                    "42.5 ms click to photon against 13 ms locally. The 29.5 "
                    "ms difference is the price of not buying the card, 23.5 "
                    "ms of it network. Nothing installed: the 148 GB and the "
                    "487 W are in the data center."
                ),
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
            L(
                standard=(
                    "In a shooter the round trip is the game. The player "
                    "gives up resolution for frame rate: 1080p at 360 frames "
                    "per second. A frame interval falls from 8.3 ms to 2.8, "
                    "so the waits to render and to display shrink, and Reflex "
                    "stops a click from queueing behind a frame already "
                    "being drawn. NVIDIA claims click-to-pixel times as low "
                    "as 30 ms in this mode, and separately that most players "
                    "see under 30 ms of network latency."
                ),
                novice=(
                    "In a shooting game the delay between a click and the "
                    "picture changing decides who wins. So this player gives "
                    "up sharpness to get more pictures a second: ordinary high "
                    "definition, 360 times a second. A new picture then comes "
                    "every 2.8 thousandths of a second where the trace has "
                    "8.3, so the waits to draw and to show each one shrink. "
                    "NVIDIA's Reflex feature stops a click from waiting behind "
                    "a picture that is already being drawn. NVIDIA claims the "
                    "whole delay can be as low as 30 thousandths of a second "
                    "in this mode."
                ),
                expert=(
                    "The round trip is the game: 1080p at 360 fps, frame "
                    "interval 2.8 ms against 8.3, plus Reflex. NVIDIA claims "
                    "click-to-pixel as low as 30 ms, and separately that most "
                    "players see under 30 ms of network latency."
                ),
            ),
            L(
                standard=(
                    "The lesson of the ledger is sharper here than in the 4K "
                    "case. Every entry NVIDIA controls has been cut, so the "
                    "network's two crossings are a larger share of what is "
                    "left. A player 10 ms from the data center gets the "
                    "headline figure. A player 60 ms away, still inside "
                    "NVIDIA's 80 ms requirement, cannot, and no setting will "
                    "change that. NVIDIA asks for a 55 megabit connection for "
                    "this mode."
                ),
                novice=(
                    "The accounting teaches its lesson more sharply here than "
                    "in the 4K case. Every stage that NVIDIA controls has been "
                    "made shorter. The two trips across the network are "
                    "therefore a bigger part of what is left. A player whose "
                    "connection is very close to the data centre gets the "
                    "figure NVIDIA advertises. A player much further away, "
                    "though still within the distance NVIDIA allows, cannot "
                    "get it, and no setting will change that."
                ),
                expert=(
                    "Every entry NVIDIA controls is cut, so the two network "
                    "crossings dominate. At 10 ms from the data center the "
                    "headline figure is reachable; at 60 ms, inside the 80 ms "
                    "requirement, it is not. The mode asks for 55 Mbit/s."
                ),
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
            L(
                standard=(
                    "The handheld streams at its screen's resolution and 120 "
                    "frames per second. Its own chip is doing video decode, "
                    "which it can sustain for hours on battery. The "
                    "connection is the unknown. When another guest starts a "
                    "download, the capacity available to the stream falls "
                    "below its bitrate, and the trace's degrade step plays "
                    "out: frames queue, and for about a third of a second "
                    "they arrive late."
                ),
                novice=(
                    "The handheld console is only playing video, which its "
                    "chip can do for hours on its battery. The unknown is the "
                    "hotel's Wi-Fi. When another guest starts a large "
                    "download, the connection can no longer carry all the data "
                    "the video needs. Then the part of the trace where the "
                    "connection worsens plays out. Pictures pile up waiting to "
                    "be sent, and for about a third of a second they arrive "
                    "late."
                ),
                expert=(
                    "Decode only, sustainable for hours on battery. When "
                    "capacity falls below the stream's bitrate the trace's "
                    "degrade step plays out: frames queue and arrive late for "
                    "about a third of a second."
                ),
            ),
            L(
                standard=(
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
                novice=(
                    "The player sees a brief stutter, and then a picture that "
                    "is a little softer. By the trace's arithmetic the stream "
                    "takes 12 pictures to notice the problem and loses 38 "
                    "pictures altogether. After that it keeps to its schedule "
                    "by sending less data. If it had refused to send less, 117 "
                    "of the 120 pictures in that second would have been late, "
                    "and the game would have ended up three quarters of a "
                    "second behind the player's hands. A softer picture is the "
                    "less harmful way to fail. NVIDIA does not publish how its "
                    "stream really adjusts. These numbers come from this "
                    "twin's own model."
                ),
                expert=(
                    "A stutter, then a softer picture: 12 frames to react, 38 "
                    "lost, then on deadline at a lower bitrate. Without "
                    "stepping down, 117 of 120 frames late and the game 0.75 s "
                    "behind. NVIDIA's adaptation rules are unpublished; the "
                    "numbers are this twin's model."
                ),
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
