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

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="membership",
        name="Membership tier",
        blurb=L(
            standard=(
                "The tier decides which rig a session gets, how soon, for how "
                "long, and what the stream may reach. It does not include "
                "games: the player brings their own from PC stores."
            ),
            novice=(
                "GeForce NOW is sold as a monthly membership at several "
                "levels, called tiers. The tier decides how powerful a "
                "computer you are given in NVIDIA's data centre, how soon you "
                "get it, how long you may keep it, and how sharp and smooth "
                "the picture sent to you may be. Games are not included. You "
                "play games you have already bought from ordinary PC game "
                "stores."
            ),
            expert=(
                "The tier sets the rig, the queue, the session length and the "
                "stream ceiling. No games included: bring your own from PC "
                "stores."
            ),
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
                details=L(
                    standard=(
                        "The middle tier, $9.99 a month in the United States "
                        "at the August 2025 announcement. NVIDIA states up to "
                        "1440p at 60 frames per second; press coverage "
                        "reports six-hour sessions. At 60 frames per second a "
                        "frame interval is 16.7 ms, twice this trace's, so "
                        "the render and display entries of the ledger grow."
                    ),
                    novice=(
                        "The middle level. NVIDIA says it sends a picture of "
                        "up to 1440p, sharper than ordinary high definition, "
                        "at 60 frames a second. At 60 frames a second a new "
                        "picture is due every 16.7 thousandths of a second, "
                        "twice as long as in this twin's trace. So the two "
                        "waiting times that depend on the frame rate, the wait "
                        "to draw the picture and the wait to show it, both get "
                        "longer."
                    ),
                    expert=(
                        "$9.99 a month in the US at the August 2025 "
                        "announcement. Up to 1440p at 60 fps (NVIDIA); "
                        "six-hour sessions as reported. A 16.7 ms frame "
                        "interval, twice the trace's, lengthens the render and "
                        "display entries."
                    ),
                ),
            ),
            CatalogOption(
                id="free",
                name="Free",
                summary="A basic rig, a queue, advertising, short sessions.",
                details=L(
                    standard=(
                        "NVIDIA describes free members as getting basic rigs "
                        "whose performance varies with the game and server "
                        "availability. Press coverage reports one-hour "
                        "sessions, advertising and a queue behind paying "
                        "members. The round trip has the same seven stages; "
                        "the queue comes before the first of them."
                    ),
                    novice=(
                        "The level that costs nothing. NVIDIA says free "
                        "members get basic computers whose performance depends "
                        "on the game and on what is available. Press reports "
                        "say sessions last one hour, advertising is shown, and "
                        "free members wait in a queue behind paying ones. A "
                        "click still makes the same seven-stage journey to the "
                        "data centre and back. The queue comes before the "
                        "first stage."
                    ),
                    expert=(
                        "Basic rigs, variable performance (NVIDIA). As "
                        "reported: one-hour sessions, advertising, a queue "
                        "behind paying members. Same seven stages; the queue "
                        "precedes them."
                    ),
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
        blurb=L(
            standard=(
                term("rig", "The computer the game actually runs on")
                + ". The player does not pick it directly; the tier and what "
                  "is free nearby do."
            ),
            novice=(
                "The rig is the computer in NVIDIA's data centre that the game "
                "really runs on. The player does not choose it directly. The "
                "membership level, and which machines are free in a nearby "
                "data centre, decide it."
            ),
            expert=(
                "The computer the game runs on. Assigned by tier and nearby "
                "availability, not picked."
            ),
        ),
        limits="NVIDIA publishes the class of the rig, not its power draw or how many sessions share a server",
        region_ids=["gpu", "game-cpu", "dc-network", "facility"],
        options=[
            CatalogOption(
                id="rtx-5080-class",
                name="GeForce RTX 5080-class rig (Blackwell)",
                summary="62 teraflops, 48 GB frame buffer, AMD Zen 5, ConnectX-7 (NVIDIA).",
                details=L(
                    standard=(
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
                    novice=(
                        "The computer that the top membership level has used "
                        "since September 2025. NVIDIA says top-level members "
                        "get it for most games, when one is free. NVIDIA "
                        "describes it as being in the class of its RTX 5080 "
                        "graphics card. It has 48 GB of graphics memory, where "
                        "the card sold in shops has 16 GB, which shows that it "
                        "is a part built for servers and not the shop card. In "
                        "the trace it draws one very sharp 4K picture in 7 "
                        "thousandths of a second. That figure is illustrative."
                    ),
                    expert=(
                        "Ultimate's rig since September 2025, rollout reported "
                        "complete in November 2025; most games, subject to "
                        "availability (NVIDIA). \"5080-class\": the 48 GB frame "
                        "buffer marks a server part, not the 16 GB retail "
                        "card. DLSS 5, where supported, is Ultimate-only on "
                        "these rigs. Renders a 4K frame in 7 ms in the trace "
                        "(illustrative)."
                    ),
                ),
            ),
            CatalogOption(
                id="rtx-4080-class",
                name="GeForce RTX 4080-class rig",
                summary="The previous Ultimate rig; taken here to be the fallback when no 5080-class rig is free.",
                details=L(
                    standard=(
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
                    novice=(
                        "NVIDIA's terms say that when the computer that goes "
                        "with your membership is not free, you get the next "
                        "type that is. NVIDIA promises the newest computer for "
                        "most games, not for all. It does not say what the "
                        "substitute is. Before September 2025 the top level "
                        "used a computer in the class of the older RTX 4080 "
                        "graphics card, and this twin assumes that is the "
                        "substitute. That is the twin's own reading. A slower "
                        "graphics processor makes one stage of the click's "
                        "journey longer, the drawing of the picture. It does "
                        "nothing to the time spent crossing the network."
                    ),
                    expert=(
                        "NVIDIA's terms give the next available rig type when "
                        "a plan's rig is not free, and do not name it. The "
                        "pre-September 2025 Ultimate rig was 4080-class (Tom's "
                        "Hardware); treating it as the fallback is this twin's "
                        "reading. It lengthens render only; the network's 23.5 "
                        "ms is untouched."
                    ),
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
        blurb=L(
            standard=(
                "The mode sets both ledgers at once. Pixels and frame rate "
                "set the raw bit rate the encoder starts from, and the frame "
                "rate sets how often a deadline comes round."
            ),
            novice=(
                "The mode is how sharp the picture is and how many pictures "
                "arrive each second. It sets two things at once. More dots in "
                "each picture and more pictures a second mean more data for "
                "the encoder, the part that compresses the video, to squeeze "
                "down. And more pictures a second means the deadline for the "
                "next one comes round sooner."
            ),
            expert=(
                "The mode sets both ledgers: pixels and frame rate set the raw "
                "bit rate, and frame rate sets the deadline interval."
            ),
        ),
        limits="NVIDIA states a minimum connection for each mode; the stream's own bitrate is not published",
        region_ids=["encoder", "downlink", "display"],
        options=[
            CatalogOption(
                id="4k-120",
                name="4K at 120 fps",
                summary="NVIDIA asks for 45 Mbit/s. The trace's mode.",
                details=L(
                    standard=(
                        "3840 x 2160 at 120 frames per second: 23,888 megabits "
                        "per second raw at 24 bits per pixel. The trace "
                        "streams it at 42 megabits per second (illustrative), "
                        "about 569 to 1, with a deadline every 8.3 ms."
                    ),
                    novice=(
                        "A very sharp picture, 3840 dots across and 2160 down, "
                        "sent 120 times a second. Sent without compression, "
                        "that would be nearly 24,000 megabits a second, far "
                        "more than any home connection carries. The trace "
                        "sends it at 42 megabits a second by compressing it to "
                        "about one part in 569. A new picture has to arrive "
                        "every 8.3 thousandths of a second. The 42 megabit "
                        "figure is illustrative."
                    ),
                    expert=(
                        "3840 x 2160 at 120 fps: 23,888 Mbit/s raw at 24 bpp. "
                        "The trace streams 42 Mbit/s (illustrative), about "
                        "569:1, with an 8.3 ms deadline."
                    ),
                ),
            ),
            CatalogOption(
                id="1080p-360",
                name="1080p at 360 fps (or 1440p at 240)",
                summary="NVIDIA asks for 55 Mbit/s. The competitive mode.",
                details=L(
                    standard=(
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
                    novice=(
                        "A less sharp picture sent three times as often, for "
                        "players of fast competitive games. A new picture "
                        "comes every 2.8 thousandths of a second, so the waits "
                        "to draw it and to show it get shorter. NVIDIA "
                        "combines this mode with its Reflex feature and claims "
                        "that as little as 30 thousandths of a second can pass "
                        "between a click and the picture changing. The mode "
                        "needs a screen that can show 360 pictures a second. "
                        "As everything else gets quicker, the time spent "
                        "crossing the network becomes a bigger part of the "
                        "total, not a smaller one."
                    ),
                    expert=(
                        "Frame interval 2.8 ms: render and display waits "
                        "shrink. With Reflex NVIDIA claims click-to-pixel as "
                        "low as 30 ms. (Requirements page: 55 Mbit/s; FAQ: 48 "
                        "for 1080p at 360.) Needs a 360 Hz display. The "
                        "network's share of the round trip grows."
                    ),
                ),
            ),
            CatalogOption(
                id="5k-120",
                name="5K at 120 fps",
                summary="NVIDIA asks for 65 Mbit/s. The Ultimate tier's ceiling.",
                details=L(
                    standard=(
                        "NVIDIA says DLSS 4 with Multi Frame Generation makes "
                        "this mode possible. Frame generation raises the "
                        "frames shown without raising how often the game "
                        "samples input, so it helps the picture more than the "
                        "round trip."
                    ),
                    novice=(
                        "The sharpest picture the service offers. NVIDIA says "
                        "a feature called frame generation makes it possible, "
                        "in which extra pictures are generated in addition to "
                        "the ones the game really draws. That raises the "
                        "number of pictures you see. It does not make the game "
                        "check your mouse and keyboard any more often. So it "
                        "improves how the picture looks more than it shortens "
                        "the wait after a click."
                    ),
                    expert=(
                        "Enabled by DLSS 4 Multi Frame Generation (NVIDIA). "
                        "Generated frames raise frames shown, not the input "
                        "sampling rate: better picture, little help to the "
                        "round trip."
                    ),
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
        blurb=L(
            standard=(
                "What the encoder is allowed to spend. More bits buy a "
                "cleaner picture and ask more of the downlink."
            ),
            novice=(
                "How much data the encoder, the part that compresses the "
                "video, is allowed to use for each picture. More data gives a "
                "cleaner picture and needs a faster connection to deliver it "
                "in time."
            ),
            expert=(
                "The encoder's bit budget. More bits, cleaner picture, more "
                "asked of the downlink."
            ),
        ),
        limits="An encoded frame must still fit through the path before its deadline",
        region_ids=["encoder", "app"],
        options=[
            CatalogOption(
                id="balanced-stream",
                name="Standard stream",
                summary="The trace's stream: 42 Mbit/s at 4K and 120 fps (illustrative).",
                details=L(
                    standard=(
                        "A conventional game stream: "
                        + term("4:2:0 chroma sampling", "colour stored at reduced resolution")
                        + " (4:2:0 chroma sampling), which video codecs assume "
                          "and which softens small coloured text slightly. The "
                          "compression ratio of about 569 to 1 is computed "
                          "against 24-bit raw pixels."
                    ),
                    novice=(
                        "An ordinary game stream. To save data, it stores "
                        "colour less finely than brightness, which video "
                        "compression normally does. The eye mostly does not "
                        "notice, though small coloured text looks slightly "
                        "soft. The compression figure of about 569 to 1 "
                        "compares the stream with the same pictures sent "
                        "uncompressed."
                    ),
                    expert=(
                        "4:2:0 chroma, as video codecs assume; slightly soft "
                        "small coloured text. About 569:1 against 24-bit raw."
                    ),
                ),
            ),
            CatalogOption(
                id="cinematic-quality",
                name="Cinematic Quality Streaming",
                summary="AV1, 4:4:4 chroma, AI sharpening; 100 Mbit/s recommended (NVIDIA).",
                details=L(
                    standard=(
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
                    novice=(
                        "A mode for the top membership level that favours "
                        "picture quality. It keeps colour at full detail, "
                        "which makes text and fine lines sharper, and that "
                        "takes more data. NVIDIA recommends a 100 megabit "
                        "connection for it. One hands-on report says the "
                        "setting is limited to 60 pictures a second. NVIDIA's "
                        "own pages do not state that limit. If the report is "
                        "right, the mode gives up how often a new picture "
                        "arrives in exchange for how good each one looks."
                    ),
                    expert=(
                        "Ultimate, with the Blackwell rigs: AV1, 4:4:4 chroma, "
                        "AI sharpening; 100 Mbit/s recommended (NVIDIA). "
                        "Wccftech reports a 60 fps cap on the Cinematic "
                        "setting, with a custom mode keeping 120; NVIDIA does "
                        "not state it. Deadline frequency traded for picture."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="network",
        name="The player's connection",
        blurb=L(
            standard=(
                "The part of the loop NVIDIA does not own, and the largest "
                "entry in the budget. It is crossed twice per round trip."
            ),
            novice=(
                "The player's own internet connection. It is the one part of "
                "the journey that NVIDIA does not own, and it takes the "
                "largest share of the time. Every click crosses it twice, once "
                "on the way to the data centre and once as the picture comes "
                "back."
            ),
            expert=(
                "The part NVIDIA does not own and the largest budget entry, "
                "crossed twice per round trip."
            ),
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
                details=L(
                    standard=(
                        "Wi-Fi's capacity changes from moment to moment. The "
                        "trace's drop from 100 to 24 megabits per second is "
                        "the kind of change a weak signal or a shared channel "
                        "produces, and the adaptation that follows is what "
                        "the player sees as a briefly softer picture."
                    ),
                    novice=(
                        "How much a Wi-Fi connection can carry changes from "
                        "one moment to the next. In the trace the connection "
                        "falls from 100 megabits a second to 24. A weak "
                        "signal, or neighbours using the same radio channel, "
                        "causes that kind of change. The stream then adjusts "
                        "by sending less data, and the player sees a picture "
                        "that is softer for a short while."
                    ),
                    expert=(
                        "Capacity varies moment to moment. The trace's 100 to "
                        "24 Mbit/s drop is what a weak signal or shared "
                        "channel produces; the adaptation shows as a briefly "
                        "softer picture."
                    ),
                ),
            ),
            CatalogOption(
                id="l4s-isp",
                name="A provider with low-latency delivery",
                summary="NVIDIA names Comcast, Deutsche Telekom and BT Group as partners, and L4S for BT's planned trial.",
                details=L(
                    standard=(
                        "L4S (Low Latency, Low Loss, Scalable throughput) "
                        "lets the network mark packets as soon as a queue "
                        "starts to form, so a sender can slow down before "
                        "frames are late. In this twin's terms it would "
                        "shorten the 12-frame reaction window. The twin does "
                        "not model it; the window is illustrative."
                    ),
                    novice=(
                        "Some internet providers are adding a way to warn a "
                        "sender early. When data starts to pile up in a queue "
                        "somewhere on the route, the network marks the data "
                        "passing through, and the sender can slow down before "
                        "any pictures arrive late. The method is called L4S. "
                        "In this twin it would shorten the time the stream "
                        "takes to react to a slower connection, which is 12 "
                        "pictures long. The twin does not model L4S, and that "
                        "reaction time is illustrative."
                    ),
                    expert=(
                        "L4S marks packets as a queue starts to form, so the "
                        "sender backs off before frames are late. It would "
                        "shorten this twin's 12-frame reaction window. Not "
                        "modelled; the window is illustrative."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="device",
        name="Client device",
        blurb=L(
            standard=(
                "Anything with a screen, input and a video decoder. It sets "
                "the last two entries of the ledger and caps the mode."
            ),
            novice=(
                "Whatever the player holds or sits at. It needs a screen, a "
                "way to give input and the ability to play video. It is "
                "responsible for the last two stages of the click's journey, "
                "and it limits how sharp and smooth a picture can be used."
            ),
            expert=(
                "Anything with a screen, input and a video decoder. Sets the "
                "last two ledger entries and caps the mode."
            ),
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
                details=L(
                    standard=(
                        "NVIDIA lists 4K at 60 on SHIELD TV and 4K at up to "
                        "120 on supported smart TVs. A television's picture "
                        "processing can add tens of milliseconds to the "
                        "display entry unless its game mode is on; that "
                        "delay is the TV's and is not in this trace."
                    ),
                    novice=(
                        "A television, or NVIDIA's SHIELD TV box connected to "
                        "one. Televisions process the picture to make it look "
                        "better, and that can add tens of thousandths of a "
                        "second before it appears, unless the television's "
                        "game mode is switched on. That delay belongs to the "
                        "television and is not counted in this twin's trace."
                    ),
                    expert=(
                        "4K at 60 on SHIELD TV, up to 4K at 120 on supported "
                        "smart TVs (NVIDIA). TV picture processing can add "
                        "tens of milliseconds to display outside game mode; "
                        "not in this trace."
                    ),
                ),
            ),
            CatalogOption(
                id="handheld",
                name="Gaming handheld",
                summary="1440p-class at 90 or 120 fps on Ultimate (NVIDIA); up to 90 fps on Steam Deck.",
                details=L(
                    standard=(
                        "A handheld streams a game its own chip could not "
                        "run, and decoding video uses far less battery than "
                        "rendering. It is nearly always on Wi-Fi, so the "
                        "trace's degrade and adapt steps are its ordinary "
                        "life."
                    ),
                    novice=(
                        "A handheld games console shows a game that its own "
                        "chip could not run, because the game runs somewhere "
                        "else. Playing video takes far less battery than "
                        "drawing a game. A handheld is nearly always on Wi-Fi. "
                        "For a handheld, the parts of the trace where the "
                        "connection worsens and the stream adjusts are "
                        "everyday events."
                    ),
                    expert=(
                        "Streams what its own chip could not render; decode "
                        "costs far less battery than rendering. Nearly always "
                        "on Wi-Fi, so the trace's degrade and adapt steps are "
                        "routine."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="latency-features",
        name="Latency features",
        blurb=L(
            standard=(
                "What NVIDIA does to the entries of the ledger it controls. "
                "None of them moves the data center closer."
            ),
            novice=(
                "What NVIDIA does to shorten the stages of the journey that it "
                "controls. None of these features brings the data centre any "
                "closer to the player."
            ),
            expert=(
                "Act on the entries NVIDIA controls. None moves the data "
                "center closer."
            ),
        ),
        limits="They act on render and display waits; the network's entries are unchanged",
        region_ids=["gpu", "game-cpu", "display"],
        options=[
            CatalogOption(
                id="reflex",
                name="NVIDIA Reflex in the cloud",
                summary="Removes queueing between the game and the GPU.",
                details=L(
                    standard=(
                        "Reflex makes the game sample input as late as "
                        "possible before rendering, so a click does not wait "
                        "behind a frame already in progress. It shortens the "
                        "render entry. This repo's NvidiaReflex twin is about "
                        "that stage on its own."
                    ),
                    novice=(
                        "Normally a click can arrive while the game is "
                        "part-way through preparing a picture, and it then "
                        "waits its turn. Reflex makes the game read the mouse "
                        "and keyboard at the last possible moment before it "
                        "draws, so the click does not wait behind a picture "
                        "already under way. It shortens the drawing stage of "
                        "the journey. The NvidiaReflex twin in this project is "
                        "about that stage alone."
                    ),
                    expert=(
                        "Just-in-time input sampling: no click queues behind a "
                        "frame in progress. Shortens the render entry. See the "
                        "NvidiaReflex twin."
                    ),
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
        blurb=L(
            standard=(
                "GeForce NOW rents a computer, not games. The player links "
                "store accounts and plays what they already own, if the "
                "publisher has opted in."
            ),
            novice=(
                "GeForce NOW rents you a computer. It does not rent or sell "
                "games. You connect your accounts at game stores and play what "
                "you already own, provided the game's publisher has agreed to "
                "let it be played this way."
            ),
            expert=(
                "A rented computer, not games. Link store accounts and play "
                "what you own, if the publisher has opted in."
            ),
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
                details=L(
                    standard=(
                        "Added in 2025; NVIDIA said it roughly doubled the "
                        "playable library to over 4,500 games, with more than "
                        "2,200 Steam titles opted in. Without a storage "
                        "add-on the install lasts for the session."
                    ),
                    novice=(
                        "Added in 2025. Paying members can install other games "
                        "they own onto storage in the data centre, beyond the "
                        "ones NVIDIA keeps ready. NVIDIA said this roughly "
                        "doubled the number of playable games. Some storage is "
                        "included, and unless the member pays for more, what "
                        "was installed is kept only until the session ends."
                    ),
                    expert=(
                        "Added in 2025; NVIDIA: library roughly doubled to "
                        "over 4,500 games, more than 2,200 Steam titles opted "
                        "in. 100 GB single-session storage included; without "
                        "the add-on the install lasts the session."
                    ),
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
        blurb=L(
            standard=(
                "A rented rig is shared over time, so the service rations "
                "it: per session and per month."
            ),
            novice=(
                "The rented computers are shared, with different players using "
                "them at different times. So the service limits how long one "
                "sitting may last and how many hours a member may play in a "
                "month."
            ),
            expert=(
                "A shared rig is rationed: per session and per month."
            ),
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
                details=L(
                    standard=(
                        "When a session reaches its limit it ends and the "
                        "rig is released, as in the trace's last step. "
                        "NVIDIA's terms point to a plan table for the "
                        "figures, which this twin could not read; its FAQ "
                        "says only that Ultimate has the longest sessions. "
                        "The hours are from 9to5Google (free) and PCGamesN "
                        "(paid tiers)."
                    ),
                    novice=(
                        "When a sitting reaches its time limit, it ends and "
                        "the computer is given back for someone else to use, "
                        "as in the last step of the trace. NVIDIA's own FAQ "
                        "says only that the top level has the longest "
                        "sessions. The hours quoted in this twin come from "
                        "press reports."
                    ),
                    expert=(
                        "At the limit the session ends and the rig is "
                        "released, as in the trace's last step. NVIDIA's plan "
                        "table could not be read; hours are from 9to5Google "
                        "(free) and PCGamesN (paid)."
                    ),
                ),
            ),
        ],
    ),
]
