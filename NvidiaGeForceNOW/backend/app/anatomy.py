"""Map of an NVIDIA GeForce NOW stream, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 60 coordinate space that the frontend renders as SVG.
Geometry is stylized — a mental model of where things are, not a network
diagram or a data-center floorplan (project scope guardrail).

The drawing is a loop. On the left is the player's device: the display at
the top, the GeForce NOW app that decodes the stream under it, a dashed
outline where a gaming graphics card would be, and the mouse, keyboard or
gamepad at the bottom. On the right is one rig in an NVIDIA data center: the
video encoder at the top, the GPU, power and cooling, and at the bottom the
processor that runs the game and the storage the game is installed on. The
network sits between them as two separate regions, because its two
directions carry very different things: a thick downlink across the top for
encoded frames and a thin uplink across the bottom for input.

A click starts bottom left, crosses the uplink, climbs the right side
through the game, the GPU and the encoder, comes back across the downlink
and ends top left as light from the display. The geometry makes the twin's
argument in space: the round trip is one closed path, the network is on it
twice, and the downlink is the largest thing drawn because it is the largest
entry in the budget.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import Photo, SourceLink, StackAnatomy, StackRegion, Stat

# Photographs of real parts, attached to the regions they illustrate. Local
# files under frontend/public/photos, fetched and locked by
# scripts/fetch_images.py (images.json, photos.lock.json); url, caption and
# credit are literals copied from the lock.
PHOTO_SHIELD_TV_2017 = Photo(
    url="/photos/shield-tv-2017-1600.webp",
    caption=(
        "An NVIDIA SHIELD TV (2017) and its remote: one of the devices the "
        "GeForce NOW app runs on. A box this size decodes video and sends "
        "input; the graphics card is in a data centre."
    ),
    credit="Premeditated · CC BY-SA 4.0 · Wikimedia Commons",
)

ANATOMY = StackAnatomy(
    id="geforce-now",
    name="NVIDIA GeForce NOW · one click, one round trip",
    vendor="NVIDIA",
    form_factor="Cloud gaming service: a rented rig in an NVIDIA data center, streamed to a device",
    generation="Ultimate tier on GeForce RTX 5080-class servers (Blackwell), from September 2025",
    year=2026,
    width=100,
    height=60,
    overview=L(
        novice=(
            "GeForce NOW is NVIDIA's cloud gaming service. The game does "
            "not run on your computer, phone or TV. It runs on a powerful "
            "computer, called a rig, in one of NVIDIA's data centers, and "
            "what you get is a live video of it. This map draws that as a "
            "loop. On the left is your device: the screen, the GeForce NOW "
            "app, your mouse or gamepad, and a dashed outline where a "
            "gaming graphics card would be if you had one. On the right is "
            "the rig: the processor that runs the game, the graphics card "
            "(GPU) that draws each picture, and the encoder that squeezes "
            "each picture small enough to send. In the middle is the "
            "internet, drawn as two bands. The thin band at the bottom "
            "carries your clicks to the rig. The thick band at the top "
            "carries the pictures back. Every click has to go all the way "
            "round this loop before you see what it did, and the pictures "
            "arrive 120 times a second, each with a deadline. The time for "
            "one trip round the loop is a budget of a few hundredths of a "
            "second, and the two internet bands spend more than half of it. "
            "That is the price of not owning the graphics card."
        ),
        plain=(
            "GeForce NOW is NVIDIA's cloud gaming service: the game runs "
            "on a rig in an NVIDIA data center and is streamed to the "
            "player as video. The map is a loop. Left is the device: the "
            "display, the GeForce NOW app that decodes the video, the input "
            "devices, and an empty outline where a gaming graphics card "
            "would be. Right is the rig: the processor running the game, "
            "the graphics card (GPU) that renders each frame, the encoder "
            "that compresses it, the game's storage, and power and "
            "cooling. Between them is the network, drawn as two regions: a "
            "thin uplink at the bottom for input and a thick downlink at "
            "the top for video. A click travels up the right side and comes "
            "back as a frame. The time for that round trip is a budget, in "
            "this twin 42.5 thousandths of a second, and the network "
            "spends more than half of it. When the network gets worse, the "
            "stream lowers its picture quality so frames keep arriving on "
            "time."
        ),
        standard=(
            "GeForce NOW is NVIDIA's cloud gaming service: a game runs on "
            "a rig in an NVIDIA data center and reaches the player as an "
            "encoded video stream, while input travels the other way. The "
            "Ultimate tier runs on what NVIDIA calls GeForce RTX "
            "5080-class servers and streams at up to 5K and 120 frames per "
            "second, or up to 360 frames per second at 1080p. This map "
            "draws one stream as a loop. On the left is the device: the "
            "display, the GeForce NOW app that decodes, the input devices, "
            "and a dashed outline where a gaming GPU would be. On the "
            "right is the rig: the data-center network, the encoder, the "
            "GPU, power and cooling, the processor running the game, and "
            "cloud storage holding the install. The network is drawn "
            "twice, because its directions differ by three orders of "
            "magnitude: a thin uplink for input in kilobits per second and "
            "a thick downlink for video in megabits. A click enters bottom "
            "left and returns top left as a photon. That round trip is a "
            "budget: seven stages that sum exactly, 42.5 ms in this twin, "
            "of which the two network crossings are 23.5 ms. NVIDIA "
            "publishes connection requirements and latency claims, not a "
            "stage split, so the split here is illustrative. When the "
            "path's capacity falls, the stream gives up resolution and "
            "bitrate to keep frames inside their deadline."
        ),
        technical=(
            "Device, network, rig, drawn as the input-to-photon loop. "
            "Device: display, the decoding client, HID, and an unlit "
            "placeholder for a local GPU. Network: uplink (input, kbit/s) "
            "and downlink (encoded video, Mbit/s) as separate regions. "
            "Rig: data-center network (NVIDIA names ConnectX-7), encoder, "
            "RTX 5080-class GPU (NVIDIA: 48 GB frame buffer), AMD Zen 5 "
            "CPU, cloud storage, facility. Ledger: input + uplink + render "
            "+ encode + downlink + decode + display = round trip, integer "
            "microseconds, 42,500 in this twin with 23,500 on the network; "
            "the split is illustrative, NVIDIA publishes only the 80 ms "
            "network ceiling and its own latency claims. Bit ledger: "
            "3840 x 2160 x 120 x 24 bit raw against a 42 Mbit/s stream, "
            "about 569:1. On a capacity drop a FIFO queue model counts "
            "late frames until the encoder steps down."
        ),
        expert=(
            "Input-to-photon loop: HID, uplink, sim+render, encode, "
            "downlink, decode, scan-out. 42.5 ms, 23.5 ms network "
            "(illustrative split). 569:1 at 4K120/42 Mbit/s. Rate "
            "adaptation trades resolution for deadline."
        ),
    ),
    regions=[
        # ---- The device ---------------------------------------------------
        StackRegion(
            id="display", kind="display", label="Display", zone="device",
            x=3, y=4, w=22, h=12,
            description=L(
                standard=(
                    "Where the round trip ends: the screen shows the decoded "
                    "frame, and the light leaving it is the photon in "
                    "input-to-photon. A display refreshes at fixed intervals, "
                    "so a decoded frame waits for the next refresh and then for "
                    "the pixels to change. This twin charges 5 ms for that "
                    "(illustrative). A 120 Hz panel is needed to show a 120 "
                    "frames-per-second stream, and a 360 Hz panel to show "
                    "the 360 frames-per-second mode."
                ),
                novice=(
                    "The screen, where the journey of a click ends. It shows "
                    "the picture the device has just unpacked, and the light "
                    "leaving the screen is the last step. A screen redraws "
                    "itself at fixed moments, so a finished picture waits for "
                    "the next redraw and then for the dots on the screen to "
                    "change. This twin allows 5 thousandths of a second for "
                    "that, an illustrative figure. A screen can only show as "
                    "many pictures a second as it can redraw, so the fastest "
                    "modes need a fast screen."
                ),
                expert=(
                    "End of the round trip: the photon in input-to-photon. A "
                    "decoded frame waits for the next refresh and the pixel "
                    "response, 5 ms here (illustrative). 120 Hz for a 120 fps "
                    "stream, 360 Hz for the 360 fps mode."
                ),
            ),
        ),
        StackRegion(
            id="app", kind="decoder", label="GeForce NOW app · decode", zone="device",
            photo=PHOTO_SHIELD_TV_2017,
            x=3, y=18, w=22, h=8,
            description=L(
                standard=(
                    "The GeForce NOW client: a native app on Windows, macOS, "
                    "Linux, handhelds, TVs and phones, or a browser tab. It "
                    "does two jobs. It forwards input to the rig, and it "
                    "receives the video stream and decodes it, normally with "
                    "the device's hardware video decoder. Decoding is a job "
                    "for a media engine, not a gaming GPU, which is why a thin "
                    "laptop such as the one in this repo's DellXPS14 twin can "
                    "show a game it could never render. It holds the current "
                    "frame in memory and none of the game. This twin charges "
                    "3 ms to decode a 4K frame (illustrative)."
                ),
                novice=(
                    "The GeForce NOW program on the player's device. It can be "
                    "an installed app or just a page in a web browser. It does "
                    "two jobs. It sends the player's clicks and key presses to "
                    "the computer in the data centre. And it receives the "
                    "video and unpacks it into pictures, normally with the "
                    "device's own chip for playing video. Playing video is "
                    "easy work compared with drawing a game. That is why a "
                    "thin laptop can show a game it could never run itself. "
                    "The program holds the current picture in memory and no "
                    "part of the game."
                ),
                expert=(
                    "The client: native app or browser tab. Forwards input and "
                    "decodes the stream on the device's hardware video "
                    "decoder, a media-engine job, which is why a thin laptop "
                    "(see the DellXPS14 twin) can show what it cannot render. "
                    "Holds the current frame, none of the game. Decode: 3 ms "
                    "for a 4K frame (illustrative)."
                ),
            ),
        ),
        StackRegion(
            id="gpu-space", kind="ghost", label="Where a gaming GPU would be", zone="device",
            x=3, y=28, w=22, h=13,
            description=L(
                standard=(
                    "The place in the device where a gaming graphics card "
                    "would sit, drawn dashed because the stream does not need "
                    "one. A local gaming PC puts a card such as the one in this "
                    "repo's NvidiaGeForceRTX5090 twin here, with the game "
                    "installed beside it and several hundred watts of heat. In "
                    "this twin the region is never lit: no step of the stream "
                    "uses anything at this spot. What the player gets in "
                    "exchange for the empty space is the network's share of "
                    "the round trip."
                ),
                novice=(
                    "The place inside the device where a graphics card for "
                    "games would go. It is drawn with a dashed outline because "
                    "nothing is needed there. A gaming PC has a powerful card "
                    "in this spot, with the game stored beside it, and the "
                    "card gives off several hundred watts of heat. In this "
                    "twin the spot never lights up, because no step of the "
                    "stream uses it. What the player gets in return for the "
                    "empty space is the time spent crossing the network."
                ),
                expert=(
                    "Where a gaming GPU would sit, dashed because the stream "
                    "needs none (compare the NvidiaGeForceRTX5090 twin). Never "
                    "lit. The price of the empty space is the network's share "
                    "of the round trip."
                ),
            ),
        ),
        StackRegion(
            id="controls", kind="input", label="Mouse, keyboard, gamepad", zone="device",
            x=3, y=45, w=22, h=9,
            description=L(
                standard=(
                    "Where the round trip starts. A click or a stick movement "
                    "is sampled by the device and handed to the GeForce NOW "
                    "app, which sends it to the rig. This twin charges 1 ms "
                    "for sampling and sending (illustrative). Input is tiny: "
                    "tens of kilobits per second against tens of megabits of "
                    "video coming back."
                ),
                novice=(
                    "The mouse, keyboard or game controller, where the journey "
                    "of a click begins. The device notices the click and "
                    "passes it to the GeForce NOW program, which sends it to "
                    "the computer in the data centre. This twin allows one "
                    "thousandth of a second for that, an illustrative figure. "
                    "Input is a tiny amount of data. The video coming back is "
                    "about a thousand times more."
                ),
                expert=(
                    "Start of the round trip: input sampled and sent, 1 ms "
                    "here (illustrative). Tens of kilobits per second up "
                    "against tens of megabits of video down."
                ),
            ),
        ),
        # ---- The network --------------------------------------------------
        StackRegion(
            id="downlink", kind="downlink", label="Downlink · encoded frames", zone="network",
            x=30, y=4, w=28, h=22,
            description=L(
                standard=(
                    "The path from the data center to the device: NVIDIA's "
                    "network, the internet between, the player's internet "
                    "provider, and the home router or Wi-Fi. It carries the "
                    "encoded video, 42 megabits per second in this twin's 4K "
                    "stream at 120 frames per second. NVIDIA asks for a 45 "
                    "megabit connection for that mode. The time to cross has "
                    "three parts: distance (10 ms here), the time to push one "
                    "frame's bits through the path (3.5 ms for 350,000 bits "
                    "at 100 megabits per second), and any time spent waiting "
                    "in a queue when more bits arrive than the path can "
                    "carry. It is the largest single entry in the budget and "
                    "the one the stream adapts to. NVIDIA names Comcast, "
                    "Deutsche Telekom and BT Group as network partners. Its "
                    "press release says Comcast is working through the "
                    "DOCSIS standard, Deutsche Telekom through its 5G "
                    "network, and that BT Group plans to trial L4S; Tom's "
                    "Hardware describes all three as L4S partners."
                ),
                novice=(
                    "The route the video takes from the data centre to the "
                    "device: NVIDIA's network, the internet in between, the "
                    "player's internet provider, and the router or Wi-Fi at "
                    "home. The time to cross it has three parts. One is "
                    "distance. One is the time needed to push all the data of "
                    "one picture through the connection. The last is any time "
                    "spent waiting in a queue, which happens when more data "
                    "arrives than the connection can carry. This is the "
                    "largest single share of the whole delay. It is also the "
                    "part the stream adjusts to when the connection changes."
                ),
                expert=(
                    "Data center to device: 42 Mbit/s for 4K at 120 fps here "
                    "(NVIDIA asks for 45). Crossing time is distance (10 ms), "
                    "serialisation (3.5 ms for 350,000 bits at 100 Mbit/s) and "
                    "queueing. The largest budget entry and the one the stream "
                    "adapts to. Named partners: Comcast (DOCSIS), Deutsche "
                    "Telekom (5G), BT Group (planned L4S trial)."
                ),
            ),
        ),
        StackRegion(
            id="uplink", kind="uplink", label="Uplink · input", zone="network",
            x=30, y=46, w=28, h=6,
            description=L(
                standard=(
                    "The same network in the other direction, drawn thinner "
                    "because it carries about a thousandth as much: input "
                    "events, a few tens of kilobits per second. It costs the "
                    "same distance, 10 ms in this twin. NVIDIA requires less "
                    "than 80 ms of network latency to one of its data centers "
                    "and says most players in supported regions see under "
                    "30 ms. This twin assumes 20 ms, split evenly between the "
                    "two directions (illustrative)."
                ),
                novice=(
                    "The same network in the other direction, from the device "
                    "to the data centre. It is drawn thinner because it "
                    "carries about a thousandth as much data: only the "
                    "player's clicks and key presses. The distance is the "
                    "same, so it takes just as long to cross. NVIDIA requires "
                    "that a signal reach one of its data centres in under 80 "
                    "thousandths of a second, and says most players in the "
                    "regions it serves see under 30. This twin assumes 20, "
                    "half in each direction. That figure is illustrative."
                ),
                expert=(
                    "Input upstream, a few tens of kbit/s, about a thousandth "
                    "of the downlink. Same distance: 10 ms here. NVIDIA "
                    "requires under 80 ms to a data center and says most "
                    "players see under 30; this twin assumes 20 ms split "
                    "evenly (illustrative)."
                ),
            ),
        ),
        # ---- The data center ------------------------------------------------
        StackRegion(
            id="dc-network", kind="edge", label="Data-center network", zone="cloud",
            x=63, y=4, w=6, h=50,
            description=L(
                standard=(
                    "The network inside the NVIDIA data center, which both "
                    "directions pass through: input arrives here and encoded "
                    "frames leave here. NVIDIA says the Blackwell-generation "
                    "rigs are paired with NVIDIA ConnectX-7 networking. "
                    "NVIDIA operates data centers in many regions and assigns "
                    "a session to a nearby one, because distance is latency "
                    "that nothing later in the loop can win back."
                ),
                novice=(
                    "The network inside NVIDIA's data centre. Both directions "
                    "pass through it. Clicks arrive here, and compressed "
                    "pictures leave here. NVIDIA has data centres in many "
                    "regions and gives each session to one near the player. "
                    "Distance costs time, and nothing later in the journey can "
                    "win that time back."
                ),
                expert=(
                    "In-facility network for both directions; ConnectX-7 on "
                    "the Blackwell rigs (NVIDIA). Sessions go to a nearby "
                    "region because distance is latency nothing downstream "
                    "recovers."
                ),
            ),
        ),
        StackRegion(
            id="encoder", kind="encoder", label="Capture and encode", zone="cloud",
            x=71, y=4, w=26, h=10,
            description=L(
                standard=(
                    "The step that makes streaming possible. The finished "
                    "frame is captured and compressed by the GPU's hardware "
                    "video encoder. A 3840 x 2160 frame at 24 bits per pixel "
                    "is about 199 megabits; 120 of them a second is about "
                    "23,888 megabits per second, and the stream is 42. The "
                    "encoder removes all but one part in 569. NVIDIA's "
                    "Cinematic Quality Streaming mode on the Ultimate tier "
                    "uses AV1 encoding with 4:4:4 chroma sampling ("
                    + term("4:4:4 chroma sampling", "colour kept at full resolution, which keeps text sharp")
                    + ") and an AI sharpening filter, and NVIDIA recommends a "
                      "100 megabit connection for it. This twin charges 3 ms "
                      "to encode a 4K frame (illustrative)."
                ),
                novice=(
                    "The step that makes sending a game over the internet "
                    "possible at all. Each finished picture is compressed by a "
                    "part of the graphics processor made for the job, called "
                    "the video encoder. One very sharp 4K picture is about 199 "
                    "megabits of data. At 120 pictures a second that is about "
                    "23,888 megabits every second, and the stream that is "
                    "actually sent is 42. The encoder removes all but one part "
                    "in 569. This twin allows 3 thousandths of a second to "
                    "compress one picture, an illustrative figure."
                ),
                expert=(
                    "Capture and hardware encode: 3840 x 2160 at 24 bpp is "
                    "about 199 Mbit a frame, 23,888 Mbit/s at 120 fps, "
                    "streamed at 42 (569:1). Cinematic Quality Streaming: AV1, "
                    "4:4:4, AI sharpening, 100 Mbit/s recommended (NVIDIA). "
                    "Encode: 3 ms per 4K frame (illustrative)."
                ),
            ),
        ),
        StackRegion(
            id="gpu", kind="gpu", label="RTX 5080-class GPU · render", zone="cloud",
            x=71, y=16, w=26, h=18,
            description=L(
                standard=(
                    "The graphics processor that renders the frame. NVIDIA "
                    "describes the Ultimate tier's servers as GeForce RTX "
                    "5080-class, with 62 teraflops of compute and a 48 GB "
                    "frame buffer, which is three times the memory of the "
                    "desktop GeForce RTX 5080 card; it is a server part with "
                    "that class of performance, not the retail card. "
                    "NVIDIA's membership terms say that when a plan's rig is "
                    "not available the member gets the next available rig "
                    "type; the Ultimate rig before this one was RTX "
                    "4080-class, so that is what this twin takes the "
                    "fallback to be. Rendering costs 7 ms in this twin, a little "
                    "under one frame at 120 frames per second (illustrative). "
                    "NVIDIA Reflex, which removes queueing between the game "
                    "and the GPU, and DLSS frame generation both act here."
                ),
                novice=(
                    "The graphics processor in the data centre that draws each "
                    "picture of the game. NVIDIA describes the machines for "
                    "its top membership level as being in the class of its RTX "
                    "5080 graphics card. They have three times the memory of "
                    "the card sold in shops, so this is a part built for "
                    "servers and not that card. NVIDIA's terms say that when "
                    "this machine is not free a member gets the next type "
                    "available. This twin assumes that means the machine the "
                    "top level used before. Drawing a picture takes 7 "
                    "thousandths of a second in this twin, a little less than "
                    "the time one picture is on screen. That figure is "
                    "illustrative."
                ),
                expert=(
                    "RTX 5080-class: 62 teraflops, 48 GB frame buffer, three "
                    "times the desktop RTX 5080's memory, so a server part. "
                    "Fallback per NVIDIA's terms is the next available rig "
                    "type, taken here to be 4080-class. Render: 7 ms, just "
                    "under a frame at 120 fps (illustrative). Reflex and DLSS "
                    "frame generation act here."
                ),
            ),
        ),
        StackRegion(
            id="facility", kind="facility", label="Power and cooling", zone="cloud",
            x=71, y=36, w=26, h=7,
            description=L(
                standard=(
                    "The data center's power and cooling for the rig. Every "
                    "watt spent rendering the game is drawn here, not at the "
                    "device. NVIDIA publishes no power figure for a GeForce "
                    "NOW session, so the watts in this twin are illustrative: "
                    "300 W for the GPU's share, 90 W for the processor, and a "
                    "cooling overhead."
                ),
                novice=(
                    "The data centre's electricity supply and cooling for the "
                    "computer that runs the game. Every watt spent drawing the "
                    "game is used here and not in the player's device. NVIDIA "
                    "publishes no power figure for a game session, so the "
                    "watts shown in this twin are illustrative."
                ),
                expert=(
                    "Power and cooling for the rig; rendering watts are drawn "
                    "here. NVIDIA publishes no per-session figure. "
                    "Illustrative: 300 W GPU share, 90 W CPU, plus cooling "
                    "overhead."
                ),
            ),
        ),
        StackRegion(
            id="game-cpu", kind="game", label="Game · Zen 5 CPU", zone="cloud",
            x=71, y=45, w=12, h=9,
            description=L(
                standard=(
                    "The processor that runs the game itself: it takes the "
                    "player's input, advances the game's simulation and tells "
                    "the GPU what to draw. NVIDIA says the Blackwell-generation "
                    "rigs use AMD Zen 5 processors. The game is the player's "
                    "own copy from a store such as Steam, Epic Games Store or "
                    "Xbox; GeForce NOW rents the computer, not the game."
                ),
                novice=(
                    "The processor in the data centre that runs the game "
                    "itself. It takes in what the player did, works out what "
                    "happens next in the game's world, and tells the graphics "
                    "processor what to draw. The game is the player's own "
                    "copy, bought from a game store. GeForce NOW rents out the "
                    "computer and not the game."
                ),
                expert=(
                    "Runs the game: input, simulation, draw calls. AMD Zen 5 "
                    "on the Blackwell rigs (NVIDIA). The game is the player's "
                    "own copy from Steam, Epic Games Store or Xbox."
                ),
            ),
        ),
        StackRegion(
            id="game-storage", kind="storage", label="Cloud storage", zone="cloud",
            x=85, y=45, w=12, h=9,
            description=L(
                standard=(
                    "Where the game is installed: storage in the data center. "
                    "Most supported games are kept ready to play. With "
                    "Install-to-Play, added in 2025, paying members install "
                    "other games they own onto cloud storage, which NVIDIA "
                    "says is built on its NVMesh technology; 100 GB of "
                    "single-session storage is included and persistent "
                    "storage is a paid add-on. None of it is downloaded to "
                    "the device."
                ),
                novice=(
                    "Where the game is installed, which is on storage in the "
                    "data centre. NVIDIA keeps most supported games there, "
                    "ready to play. Since 2025, paying members can also "
                    "install other games they own onto this storage. Some "
                    "space is included for the length of a session, and space "
                    "that is kept between sessions costs extra. None of the "
                    "game is ever downloaded to the player's device."
                ),
                expert=(
                    "Data-center storage. Most supported games are ready to "
                    "play; Install-to-Play (2025) adds owned games on cloud "
                    "storage built on NVMesh (NVIDIA). 100 GB single-session "
                    "included, persistent storage a paid add-on. Nothing "
                    "downloads to the device."
                ),
            ),
        ),
    ],
    stats=[
        Stat(label="Service", value="Cloud gaming; the player brings games they own from PC stores"),
        Stat(label="Tiers", value="Free, Performance, Ultimate; Day Pass (NVIDIA)"),
        Stat(label="Ultimate servers (NVIDIA's description)", value="GeForce RTX 5080-class, 62 teraflops, 48 GB frame buffer, AMD Zen 5, ConnectX-7"),
        Stat(label="Ultimate stream (NVIDIA)", value="Up to 5K at 120 fps; up to 360 fps at 1080p"),
        Stat(label="Performance stream (NVIDIA)", value="Up to 1440p at 60 fps"),
        Stat(label="Connection for 4K at 120 fps (NVIDIA)", value="45 Mbit/s"),
        Stat(label="Connection for 1080p at 60 fps (NVIDIA)", value="25 Mbit/s"),
        Stat(label="Network latency required (NVIDIA)", value="Less than 80 ms to an NVIDIA data center"),
        Stat(label="Network latency claimed (NVIDIA)", value="Under 30 ms for most players in supported regions"),
        Stat(label="Click-to-pixel claimed (NVIDIA)", value="As low as 30 ms, at up to 360 fps and 1080p with Reflex; not this trace's mode"),
        Stat(label="Cinematic Quality Streaming (NVIDIA)", value="AV1, 4:4:4 chroma, AI sharpening; 100 Mbit/s recommended"),
        Stat(label="Monthly playtime (NVIDIA)", value="100 hours on Performance and Ultimate; up to 15 unused hours roll over"),
        Stat(label="Stage-by-stage latency", value="Not published by NVIDIA; this twin's split is illustrative"),
        Stat(label="Stream bitrate", value="Not published by NVIDIA; 42 Mbit/s here is illustrative"),
        Stat(label="Power per session", value="Not published by NVIDIA; watts here are illustrative"),
        Stat(label="Adaptation rules", value="Not published by NVIDIA; the queue model is this twin's reading"),
    ],
    sources=[
        SourceLink(
            label="NVIDIA — GeForce NOW system requirements (connection speed per resolution and frame rate, less than 80 ms of network latency, Ethernet or 5 GHz Wi-Fi, per-device modes)",
            url="https://www.nvidia.com/en-us/geforce-now/system-reqs/",
        ),
        SourceLink(
            label="NVIDIA — GeForce NOW premium memberships (Performance, Ultimate, Day Pass; 5K at 120 fps and 360 fps on 50-series servers; DLSS 5 on RTX 5080 rigs; 90 fps on Steam Deck; Install-to-Play)",
            url="https://www.nvidia.com/en-us/geforce-now/premium-memberships/",
        ),
        SourceLink(
            label="NVIDIA — GeForce NOW FAQ (100 hours of monthly playtime, 15-hour rollover, tier resolutions, RTX 5080 rigs for most games based on availability, DLSS 5, storage add-on prices, 100 Mbit/s recommended for Cinematic Quality Streaming)",
            url="https://www.nvidia.com/en-us/geforce-now/faq/",
        ),
        SourceLink(
            label="NVIDIA blog — GeForce NOW Brings RTX 5080 Power to the Ultimate Membership (August 2025: 62 teraflops, 48 GB frame buffer, AMD Zen 5, ConnectX-7, 5K at 120 fps, 360 fps at 1080p, Cinematic Quality Streaming, Install-to-Play, storage, prices)",
            url="https://blogs.nvidia.com/blog/geforce-now-thursday-gamescom-2025",
        ),
        SourceLink(
            label="NVIDIA press release — NVIDIA Blackwell Architecture Comes to GeForce NOW (August 18, 2025: click-to-pixel as low as 30 ms at up to 360 fps and 1080p with Reflex; sub-30 ms network latency for the majority of gamers in supported regions; Comcast, Deutsche Telekom, BT Group and L4S)",
            url="https://nvidianews.nvidia.com/news/nvidia-blackwell-architecture-comes-to-geforce-now",
        ),
        SourceLink(
            label="NVIDIA — GeForce NOW membership terms (rigs by plan, subject to availability; the next available rig type when a plan's rig is not available; session length per plan)",
            url="https://www.nvidia.com/en-us/geforce-now/membership-terms/",
        ),
        SourceLink(
            label="NVIDIA blog — GeForce NOW Performance membership and the 100-hour allowance (November 2024: 15-hour rollover; extra 15 hours for $2.99 or $5.99)",
            url="https://blogs.nvidia.com/blog/geforce-now-thursday-performance-membership/",
        ),
        SourceLink(
            label="Tom's Hardware — Nvidia's GeForce Now gets an RTX 5080 upgrade (the previous Ultimate rig as RTX 4080-class; Comcast, Deutsche Telekom and BT Group as L4S partners)",
            url="https://www.tomshardware.com/video-games/cloud-gaming/nvidias-geforce-now-gets-an-rtx-5080-upgrade-ultimate-subscribers-now-get-blackwell-benefits-in-the-cloud",
        ),
        SourceLink(
            label="9to5Google — GeForce NOW 100-hour limit from January 1, 2026 (quotes NVIDIA's statement; 15-hour blocks; one-hour sessions on the free tier)",
            url="https://9to5google.com/2025/12/23/nvidia-geforce-now-100-hour-limit-2026/",
        ),
        SourceLink(
            label="Neowin — GeForce NOW RTX 5080 server upgrade is complete (November 20, 2025: rollout complete in supported regions; not every game on the new servers yet; read from the Internet Archive copy)",
            url="https://web.archive.org/web/20260109173726/https://www.neowin.net/news/nvidia-geforce-now-rtx-5080-server-upgrade-is-complete-offering-up-to-5k-120fps-streaming/",
        ),
        SourceLink(
            label="PCGamesN — GeForce NOW 100-hour cap (December 2025: six-hour sessions on Performance, eight-hour sessions on Ultimate)",
            url="https://www.pcgamesn.com/nvidia/geforce-now-100-hour-cap-2026",
        ),
        SourceLink(
            label="Wccftech — GeForce NOW RTX Blackwell upgrade hands-on (the Cinematic streaming setting allows up to 60 fps; Custom mode allows 120)",
            url="https://wccftech.com/geforce-now-rtx-blackwell-upgrade-cloud-experience-closer-ever-local/",
        ),
        SourceLink(
            label="Beebom — GeForce NOW powered by RTX 5080 (30 ms click-to-photon in the 360 Hz mode, repeating NVIDIA's figure)",
            url="https://beebom.com/nvidia-geforce-now-powered-by-rtx-5080-supports-low-latency-streaming/",
        ),
    ],
)


STREAM_INTRO_TITLE = L(
    novice="One click, all the way to the data center and back",
    plain="A cloud-gaming stream, followed one click at a time",
    standard="A stream's life: the round trip is the budget",
    technical="Input-to-photon trace: seven stages, a bit ledger, a capacity drop",
    expert="Input-to-photon ledger and rate adaptation",
)

STREAM_INTRO = L(
    novice=(
        "Follow one click in a game that is not running on your computer. "
        "With GeForce NOW the game runs on a rig in an NVIDIA data center "
        "and you watch a live video of it. The click travels to the rig, "
        "the rig works out what happens and draws a new picture, the "
        "picture is squeezed small, sent back, unpacked and shown. Each of "
        "those steps takes a few thousandths of a second, and this page "
        "adds them up as it goes. Watch the round trip counter: it is "
        "exactly the sum of the seven steps above it, and the two trips "
        "across the internet are more than half. Then the connection gets "
        "worse. Some pictures arrive too late, the stream switches to a "
        "smaller picture, and the lateness stops. Two more counters stay "
        "at zero the whole time: game data on your device, and watts spent "
        "drawing the game on your device."
    ),
    plain=(
        "Follow one GeForce NOW session, and inside it one click. A rig is "
        "assigned in an NVIDIA data center and the game starts there. Then "
        "the click is traced through seven stages: input, uplink, render, "
        "encode, downlink, decode and display. Each stage's time is added "
        "to a ledger that sums exactly to the round trip, 42.5 ms, of "
        "which the network is 23.5 ms. A second ledger compares the raw "
        "pixels with the bits actually sent. Then the network's capacity "
        "drops: frames arrive late until the stream lowers its resolution "
        "and bitrate. Game data on the device and rendering watts at the "
        "device stay at zero throughout."
    ),
    standard=(
        "Follow one GeForce NOW session on the Ultimate tier, streamed at "
        "4K and 120 frames per second, and inside it one input-to-photon "
        "round trip. A rig is assigned and the game starts from cloud "
        "storage. A click is then followed through seven stages: sampled "
        "and sent, across the uplink, simulated and rendered, captured and "
        "encoded, across the downlink, decoded, displayed. Each stage adds "
        "integer microseconds to a ledger that sums exactly to the round "
        "trip: 42.5 ms, with 23.5 ms on the network. A bit ledger sets the "
        "raw pixel rate against the encoded stream and computes the "
        "compression ratio. Then the path's capacity falls from 100 to 24 "
        "megabits per second, a queue model counts the frames that miss "
        "their deadline, and the stream steps down to 1080p at 18 megabits "
        "to stop it. NVIDIA's requirements and claims are labelled as "
        "NVIDIA's; the stage split, bitrates, watts and the adaptation "
        "timing are illustrative."
    ),
    technical=(
        "Stream trace, 4K120 on the Ultimate tier. Rig assignment and "
        "launch from cloud storage, then one click through HID sample, "
        "uplink, sim+render, encode, downlink, decode, scan-out: integer "
        "microseconds per stage, summed with no tolerance to 42,500, of "
        "which 23,500 is network. Bit ledger: raw 23,888 Mbit/s against "
        "42 Mbit/s. Then capacity 100 to 24 Mbit/s: a FIFO queue counts 9 "
        "late frames in a 12-frame reaction window and 29 more while the "
        "backlog drains at 1080p and 18 Mbit/s; the unadapted "
        "counterfactual is computed alongside. Device-side game data and "
        "render watts are ledgered and 0 throughout. Split, rates, watts "
        "and reaction time illustrative."
    ),
    expert=(
        "Seven-stage input-to-photon ledger (42.5 ms, 23.5 network), "
        "569:1 bit ledger, then a capacity drop: 38 late frames with "
        "adaptation, a stall without. Device data and render watts 0."
    ),
)
