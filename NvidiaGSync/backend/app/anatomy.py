"""Signal-chain map for NVIDIA G-SYNC variable refresh, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 64 coordinate space that the frontend renders as SVG.
Geometry is stylized: a mental model of who decides when a scan starts, not a
board layout (project scope guardrail).

The drawing makes the twin's argument in space. The map reads left to right
in signal order: the game and the GPU that renders it, the frame buffers, the
GPU's display output, the cable, the monitor's scaler, its timing controller
and the panel. There is exactly one region of kind ``timing``, the thing that
starts a scan-out, and it sits on the GPU's side of the cable. Nothing on the
monitor's side is a clock: with variable refresh the display starts its scan
when the GPU sends a frame. The dedicated G-SYNC module of 2013 is drawn
dashed above the scaler that has absorbed its job, as history, and no trace
step lights it. The panel is the largest region, and the backlight that
G-SYNC Pulsar strobes lies directly under it at the same width.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import ChainAnatomy, ChainRegion, SourceLink, Stat

#: Region ids on the GPU's side of the cable, and on the monitor's.
SOURCE_SIDE = ["game", "framebuffer", "output", "policy"]
DISPLAY_SIDE = ["scaler", "module-2013", "tcon", "panel", "backlight"]
#: The signal path, in order.
SIGNAL_ORDER = ["game", "framebuffer", "output", "cable", "scaler", "tcon", "panel"]

ANATOMY = ChainAnatomy(
    id="nvidia-gsync",
    name="NVIDIA G-SYNC · variable refresh rate",
    vendor="NVIDIA · monitors by Acer, AOC, ASUS, MSI and others",
    form_factor="A GPU feature and a display certification, not one device",
    generation="G-SYNC in the display scaler (MediaTek), with G-SYNC Pulsar",
    year=2026,
    width=100,
    height=64,
    overview=L(
        novice=(
            "G-SYNC is NVIDIA's name for a way of connecting a graphics "
            "card to a monitor. A monitor normally redraws its picture to "
            "a steady beat of its own, and a game finishes its pictures, "
            "called frames, whenever they happen to be done. When the two "
            "disagree, either a new frame is shown partway through a "
            "redraw, which leaves a visible break across the screen called "
            "a tear, or the frame waits for the next beat, which makes the "
            "game feel late and uneven. G-SYNC removes the monitor's beat. "
            "The monitor waits, and starts redrawing when the graphics "
            "card sends a frame. The map above shows the path a frame "
            "takes, left to right, and where the decision to start a "
            "redraw is made: on the graphics card's side of the cable. "
            "G-SYNC first went on sale in 2013 as an extra circuit board "
            "built into certain monitors. Today most monitors do it "
            "through a shared industry standard, and NVIDIA's own "
            "additions live inside a chip the monitor already has. The "
            "newest addition, G-SYNC Pulsar, has been on sale since "
            "January 2026. It has limits at both ends of the monitor's "
            "speed range, and this twin shows those too. The frame times "
            "used here are illustrative, and so is the slow limit of 48 "
            "redraws a second: a reviewer reports that the 2026 monitors "
            "themselves accept anything down to one frame a second."
        ),
        plain=(
            "G-SYNC is NVIDIA's variable refresh rate (VRR) technology. A "
            "fixed-refresh display scans out on its own clock, so a frame "
            "that finishes mid-scan either tears (it is shown at once) or "
            "waits for the next refresh (it is late, and motion "
            "stutters). With variable refresh the display starts its scan "
            "when the frame arrives. The map shows the signal chain left "
            "to right, with the one thing that starts a scan on the GPU's "
            "side of the cable. G-SYNC launched in 2013 as a dedicated "
            "module inside the monitor. Since 2019 most G-SYNC monitors "
            "are 'G-SYNC Compatible': standard variable-refresh displays "
            "that NVIDIA has tested. Since 2024 NVIDIA's own display "
            "logic has been built into MediaTek scaler chips, and the "
            "first such monitors, with G-SYNC Pulsar backlight strobing, "
            "went on sale in January 2026. The idea holds only inside "
            "the panel's refresh range: below it the display repeats "
            "frames, and above it the old trade returns. Frame times and "
            "the 48 Hz floor here are illustrative: TFTCentral reports "
            "that the 2026 monitors offer a 1 to 360 Hz range, and how "
            "long their panels are left between scans is not published."
        ),
        standard=(
            "G-SYNC is NVIDIA's variable refresh rate (VRR) technology, "
            "and this twin's one idea is the sentence that defines it: the "
            "display waits for the GPU. A fixed-refresh display scans out "
            "on its own clock, so a frame that finishes mid-scan either "
            "tears, if it is shown at once, or waits for the next refresh, "
            "which adds delay and makes motion uneven. With variable "
            "refresh the GPU starts each scan-out when a frame is ready "
            "and the display follows, so the map draws exactly one thing "
            "that starts a scan and puts it on the GPU's side of the "
            "cable. What G-SYNC is has changed three times. In 2013 it "
            "was a dedicated module fitted inside the monitor. In 2019 "
            "NVIDIA added G-SYNC Compatible, a validation of standard "
            "Adaptive-Sync displays with no NVIDIA hardware in them, "
            "requiring a refresh range of at least 2.4 to 1. In August "
            "2024 NVIDIA and MediaTek announced that the G-SYNC logic "
            "would be integrated into MediaTek's display scalers, "
            "removing the separate module; the first such monitors went "
            "on sale on 7 January 2026 with G-SYNC Pulsar, which strobes "
            "the backlight in step with the varying frame rate. The idea "
            "is true only inside the panel's refresh range. Below the "
            "minimum the display must re-scan the old frame (low "
            "framerate compensation); above the maximum a frame arrives "
            "mid-scan and must wait or tear. Frame times, the 48 Hz "
            "floor and the repeat-placement rule are illustrative. The "
            "floor is not a figure for the 2026 monitors: TFTCentral "
            "reports that since firmware 1.1.4 they offer the driver 1 "
            "to 360 Hz and use no low framerate compensation at any "
            "frame rate, and the hold time of the panel inside is not "
            "published. PC Perspective's 2015 measurements of a "
            "module-based monitor show the module, not the GPU, placing "
            "the repeat scans, and more of them than the twin's rule."
        ),
        technical=(
            "NVIDIA G-SYNC: VRR, scan-out started by the source on frame "
            "completion, sink follows within its range. Three forms: "
            "dedicated module (2013; NVIDIA's 2019 wording: 1 Hz to panel "
            "maximum, variable overdrive, over 300 tests); G-SYNC "
            "Compatible (2019; validated Adaptive-Sync, range >= 2.4:1, "
            "no NVIDIA hardware); G-SYNC in MediaTek scalers (announced "
            "August 2024, first monitors 7 January 2026: 27-inch 2560 x "
            "1440 IPS, 360 Hz, G-SYNC Pulsar, from $599). Pulsar: "
            "variable-frequency backlight strobing, 25% pulse, default "
            "window 90 fps to maximum. Twin: 72,000 ticks/s, scan 200 "
            "ticks, hold 1,500 ticks (48 Hz, illustrative; the shipped "
            "monitors report 1 to 360 Hz since firmware 1.1.4 per "
            "TFTCentral, panel hold time unpublished); tornFrames "
            "and msWaitedForRefresh = 0 for in-range frames, computed; "
            "LFC below the floor, V-SYNC behaviour above the ceiling."
        ),
        expert=(
            "VRR: source-timed scan-out, sink follows in range. Module "
            "(2013), Compatible (2019, >= 2.4:1), scaler-integrated with "
            "Pulsar (January 2026). In-range: 0 torn, 0 waited. LFC "
            "below, V-SYNC or tearing above."
        ),
    ),
    regions=[
        ChainRegion(
            id="game", kind="render", label="Game · GPU render",
            x=4, y=20, w=12, h=24,
            description=L(
                standard=(
                    "The game and the graphics processor (GPU) that renders "
                    "it. Each frame takes as long as its contents demand: an "
                    "explosion, a new area loading or a busy scene takes "
                    "longer than an empty corridor. So frames finish at "
                    "uneven moments that have nothing to do with any display "
                    "clock. In the trace this is a fixed list of 68 render "
                    "times, the same list for all three presentations. The "
                    "times are illustrative. The DellAlienwareArea51 twin in "
                    "this repository is the kind of desktop that sits here; "
                    "it models the tower's airflow, not its frame times."
                ),
                novice=(
                    "The game, and the graphics processor, or GPU, that draws its "
                    "pictures. Each picture is called a frame. A frame takes as "
                    "long to draw as what is in it demands. An explosion, a new "
                    "area loading or a crowded scene takes longer than an empty "
                    "corridor. So frames are finished at uneven moments, and "
                    "those moments have nothing to do with the steady beat of any "
                    "screen. In the trace this is a fixed list of 68 drawing "
                    "times, and the same list is used for all three ways of "
                    "showing them. The times are examples. The "
                    "DellAlienwareArea51 twin in this repository is the kind of "
                    "desktop computer that would sit here. It models how air "
                    "moves through the case, not how long frames take."
                ),
                expert=(
                    "Game and GPU. Render time follows scene content, so frames "
                    "finish at uneven moments unrelated to any display clock. In "
                    "the trace: one fixed list of 68 illustrative render times "
                    "across all three presentations. DellAlienwareArea51 is the "
                    "kind of desktop that sits here."
                ),
            ),
        ),
        ChainRegion(
            id="framebuffer", kind="buffer", label="Frame buffers",
            x=18, y=20, w=10, h=24,
            description=L(
                standard=(
                    "Two buffers in the GPU's memory. The front buffer is the "
                    "frame being sent to the display; the back buffer is the "
                    "one being drawn. When a frame is finished the two are "
                    "swapped, which is called a flip. Everything in this twin "
                    "is about when the flip is allowed to happen. Flip "
                    "mid-scan and the display shows part of each frame: a "
                    "tear. Hold the flip for the next scan and the finished "
                    "frame waits, and the GPU, with nowhere to draw, waits "
                    "too."
                ),
                novice=(
                    "Two areas in the graphics processor's memory, each holding "
                    "one picture. The front one holds the picture being sent to "
                    "the screen. The back one holds the picture being drawn. When "
                    "a picture is finished the two swap roles, and that swap is "
                    "called a flip. Everything in this twin comes down to when "
                    "the flip is allowed to happen. If it happens while the "
                    "screen is partway through drawing, the screen shows part of "
                    "each picture, with a visible break called a tear. If the "
                    "flip is held back until the next redraw, the finished "
                    "picture waits. The graphics processor has nowhere to draw "
                    "the next one, so it waits too."
                ),
                expert=(
                    "Front buffer (being sent) and back buffer (being drawn); the "
                    "swap is a flip. The twin is about when the flip may happen: "
                    "mid-scan it tears, held for the next scan the frame waits "
                    "and the GPU with it."
                ),
            ),
        ),
        ChainRegion(
            id="output", kind="timing", label="Display output · starts the scan",
            x=30, y=20, w=10, h=24,
            description=L(
                standard=(
                    "The GPU's display output, and the only region on the map "
                    "that starts a scan-out. A video signal is a stream of "
                    "lines followed by an idle gap called vertical blanking. "
                    "On a fixed refresh the gap has a fixed length, so scans "
                    "start on a fixed beat. With variable refresh the output "
                    "stretches the gap until the next frame is ready and "
                    "then begins sending it, and the display starts its scan "
                    "when the lines arrive. That is why this region is on "
                    "the GPU's side of the cable: the display waits for the "
                    "GPU. The gap may not be shorter than the panel's "
                    "fastest scan allows or longer than its slowest. The "
                    "blanking mechanism is described from general knowledge: "
                    "VESA's public page says the display matches the GPU's "
                    "rendering rate frame by frame, HDMI's says the source "
                    "waits until the next frame is ready to send it, and "
                    "neither describes the signalling."
                ),
                novice=(
                    "The socket where the picture leaves the graphics processor. "
                    "It is the only block on the map that starts a redraw of the "
                    "screen. A video signal is a stream of lines, one picture's "
                    "worth, followed by an idle gap called vertical blanking. On "
                    "a fixed-rate screen the gap is always the same length, so "
                    "redraws start on a steady beat. With variable refresh, the "
                    "output makes the gap longer until the next picture is ready, "
                    "and then begins sending it. The screen starts drawing when "
                    "the lines arrive. That is why this block is on the "
                    "computer's side of the cable: the screen waits for the "
                    "graphics processor. The gap has limits. It cannot be shorter "
                    "than the panel's fastest redraw allows, or longer than its "
                    "slowest. This account of the gap comes from general "
                    "knowledge. The public page of VESA, the standards body, says "
                    "only that the display matches the GPU's rendering rate frame "
                    "by frame. The HDMI body's page says the source waits until "
                    "the next frame is ready to send it. Neither describes the "
                    "signalling."
                ),
                expert=(
                    "The GPU output: the only region that starts a scan-out. "
                    "Under VRR it stretches vertical blanking until the next "
                    "frame is ready, then sends; the display scans as lines "
                    "arrive. Hence the GPU's side of the cable. The gap is "
                    "bounded by the panel's fastest and slowest scan. Blanking "
                    "mechanism from general knowledge: VESA's and HDMI's public "
                    "pages describe the behaviour, not the signalling."
                ),
            ),
        ),
        ChainRegion(
            id="policy", kind="policy", label="Driver settings",
            x=18, y=6, w=22, h=10,
            description=L(
                standard=(
                    "The choices made in NVIDIA's driver, drawn above the "
                    "buffers and output they govern. G-SYNC on or off. What "
                    "to do when frames come faster than the panel's maximum: "
                    "V-SYNC on, so each frame waits for the scan to finish, "
                    "or V-SYNC off, so it is shown at once and tears. And a "
                    "frame-rate cap, which keeps a game just under the "
                    "maximum so the question does not arise. The trace "
                    "lights this region on the two steps outside the panel's "
                    "range, where a setting decides the outcome. The V-SYNC "
                    "choice above the range dates from NVIDIA's driver "
                    "353.06 of 31 May 2015: with 'Vertical sync' set to Off, "
                    "G-SYNC is disabled once the frame rate exceeds the "
                    "monitor's maximum, which NVIDIA said would 'reintroduce "
                    "tearing' and improve input latency 'ever so slightly'. "
                    "NVIDIA's latency guide adds that V-SYNC on together "
                    "with Reflex or Ultra Low Latency Mode caps the frame "
                    "rate below the refresh rate automatically."
                ),
                novice=(
                    "The settings chosen in NVIDIA's driver software, drawn above "
                    "the parts they control. There are three. G-SYNC can be on or "
                    "off. When pictures come faster than the screen's top rate, "
                    "V-SYNC can be on, so each picture waits for the redraw to "
                    "finish, or off, so each is shown at once and tears. And a "
                    "limit can be set that keeps the game just under the top "
                    "rate, so the question never comes up. The trace lights this "
                    "block on the two steps that go outside the panel's range, "
                    "where a setting decides what happens. The V-SYNC choice "
                    "above the range dates from NVIDIA's driver version 353.06 of "
                    "31 May 2015. With 'Vertical sync' set to Off, G-SYNC stops "
                    "working once the game runs faster than the monitor's top "
                    "rate. NVIDIA said this would 'reintroduce tearing' and "
                    "improve input latency 'ever so slightly'. NVIDIA's guide to "
                    "reducing delay adds that V-SYNC on, together with Reflex or "
                    "Ultra Low Latency Mode, limits the frame rate to below the "
                    "refresh rate automatically."
                ),
                expert=(
                    "Driver policy: G-SYNC on or off; above the maximum, V-SYNC "
                    "on (wait) or off (tear); and a frame cap that avoids the "
                    "question. Lit on the two out-of-range steps. The above-range "
                    "V-SYNC choice dates from driver 353.06 (31 May 2015): off "
                    "disables G-SYNC above the maximum, to 'reintroduce tearing' "
                    "and improve input latency 'ever so slightly'. V-SYNC on with "
                    "Reflex or ULLM caps below refresh automatically."
                ),
            ),
        ),
        ChainRegion(
            id="cable", kind="link", label="DisplayPort · HDMI",
            x=42, y=28, w=10, h=8,
            description=L(
                standard=(
                    "The cable. It carries pixels one line at a time, and "
                    "the blanking gap between frames, in one direction. "
                    "Variable refresh is carried by DisplayPort Adaptive-Sync "
                    "(added to DisplayPort 1.2a in May 2014, VESA) and by "
                    "HDMI's variable refresh rate feature; both work by "
                    "letting the source vary the gap, which is general "
                    "knowledge and not stated on either body's public page. "
                    "On the ASUS Pulsar monitor TFTCentral found 360 Hz over "
                    "DisplayPort and 120 Hz at most over HDMI. The cable is "
                    "the boundary on this map: everything left of it is the "
                    "computer, everything right of it is the monitor."
                ),
                novice=(
                    "The cable. It carries the picture one line at a time, and "
                    "the idle gap between pictures, in one direction only. Two "
                    "standards carry variable refresh. One is DisplayPort "
                    "Adaptive-Sync, added to DisplayPort version 1.2a in May 2014 "
                    "according to VESA. The other is the variable refresh rate "
                    "feature of HDMI. Both work by letting the sending end change "
                    "the length of the gap. That is general knowledge, and "
                    "neither body's public page states it. On the ASUS Pulsar "
                    "monitor, TFTCentral found 360 redraws a second over "
                    "DisplayPort and at most 120 over HDMI. On this map the cable "
                    "is the dividing line. Everything to its left is the computer "
                    "and everything to its right is the monitor."
                ),
                expert=(
                    "The cable: lines and blanking, one direction. VRR is carried "
                    "by DisplayPort Adaptive-Sync (DP 1.2a, May 2014, VESA) and "
                    "HDMI VRR, both by a source-varied gap (general knowledge, "
                    "not on either body's public page). TFTCentral on the ASUS "
                    "Pulsar: 360 Hz over DisplayPort, 120 Hz at most over HDMI. "
                    "The map's boundary between computer and monitor."
                ),
            ),
        ),
        ChainRegion(
            id="module-2013", kind="history", label="G-SYNC module · 2013",
            x=54, y=6, w=10, h=10,
            description=L(
                standard=(
                    "History, drawn dashed. When G-SYNC launched in 2013 a "
                    "monitor needed a dedicated NVIDIA circuit board in "
                    "place of its ordinary scaler. NVIDIA described monitors "
                    "with its processor as covering 1 Hz to the panel's "
                    "maximum, with variable overdrive, after more than 300 "
                    "tests. In 2015 PC Perspective measured what that meant "
                    "at low frame rates: the module, with a frame buffer of "
                    "its own, re-scanned the panel itself when frames came "
                    "slower than the panel's minimum. On those monitors a "
                    "repeat scan was started on the monitor's side of the "
                    "cable. The module was expensive, as TFTCentral notes, "
                    "and in August 2024 NVIDIA and MediaTek announced that "
                    "its functions would be built into MediaTek's scaler "
                    "chips, which 'eliminates the need for a separate G-SYNC "
                    "module'. No trace step lights this region. Monitors "
                    "with the module still exist and still work."
                ),
                novice=(
                    "This block is history, and is drawn with a dashed outline. "
                    "When G-SYNC first appeared in 2013, a monitor needed a "
                    "special NVIDIA circuit board in place of its ordinary scaler "
                    "chip. NVIDIA described monitors with its processor as able "
                    "to redraw at any rate from once a second up to the panel's "
                    "fastest, with variable overdrive, after more than 300 tests. "
                    "In 2015 the website PC Perspective measured what that meant "
                    "when a game ran slowly. The board kept its own stored copy "
                    "of the picture. When new pictures came more slowly than the "
                    "panel could be left waiting, the board redrew the panel by "
                    "itself. So on those monitors, a repeat redraw was started on "
                    "the monitor's side of the cable. The board was expensive, as "
                    "TFTCentral notes. In August 2024 NVIDIA and MediaTek "
                    "announced that its functions would be built into MediaTek's "
                    "scaler chips, which 'eliminates the need for a separate "
                    "G-SYNC module'. No step of the trace lights this block. "
                    "Monitors with the board still exist and still work."
                ),
                expert=(
                    "History, dashed. The 2013 module replaced the scaler; NVIDIA "
                    "described 1 Hz to maximum with variable overdrive after 300+ "
                    "tests. PC Perspective (2015): with its own frame buffer, the "
                    "module re-scanned the panel below the minimum, so repeats "
                    "started on the monitor's side. Expensive (TFTCentral); in "
                    "August 2024 its functions moved into MediaTek scalers, which "
                    "'eliminates the need for a separate G-SYNC module'. Never "
                    "lit. Module monitors still work."
                ),
            ),
        ),
        ChainRegion(
            id="scaler", kind="scaler", label="Scaler · G-SYNC logic",
            x=54, y=20, w=10, h=24,
            description=L(
                standard=(
                    "The monitor's scaler: "
                    + term(
                        "scaler",
                        "the chip that receives the video signal and prepares it "
                        "for the panel"
                    )
                    + (
                        ". In the monitors that went on sale in January 2026 it is "
                        "a MediaTek scaler with NVIDIA's G-SYNC logic inside it. "
                        "That logic includes variable overdrive, which "
                        + term(
                            "variable overdrive",
                            "adjusts how hard each pixel is driven as the frame "
                            "time changes"
                        )
                        + ", and the timing for G-SYNC Pulsar. In a G-SYNC "
                        "Compatible monitor the scaler is an ordinary one that "
                        "supports Adaptive-Sync and has passed NVIDIA's "
                        "validation. Inside the panel's range the scaler does not "
                        "decide when a frame starts; it follows the signal. At low "
                        "frame rates that is less certain. TFTCentral reports that "
                        "these monitors offer the driver a 1 to 360 Hz range since "
                        "firmware 1.1.4 and that the driver no longer repeats "
                        "frames for them; whether the scaler then re-scans the "
                        "panel by itself, as the 2013 module was measured doing, "
                        "is not published."
                    )
                ),
                novice=(
                    "The monitor's scaler, the chip that receives the picture "
                    "signal and gets it ready for the panel. In the monitors that "
                    "went on sale in January 2026 it is made by MediaTek and has "
                    "NVIDIA's G-SYNC logic inside it. That logic includes "
                    "variable overdrive, which changes how hard each pixel is "
                    "pushed as the time between pictures changes, and the timing "
                    "for G-SYNC Pulsar. In a G-SYNC Compatible monitor the scaler "
                    "is an ordinary one that supports the Adaptive-Sync standard "
                    "and has passed NVIDIA's tests. Within the panel's range, the "
                    "scaler does not decide when a picture starts. It follows the "
                    "signal. When a game runs slowly, that is less certain. "
                    "TFTCentral reports that since update 1.1.4 these monitors "
                    "tell the driver they can redraw at any rate from 1 to 360 "
                    "times a second, and that the driver no longer repeats "
                    "pictures for them. Whether the scaler then redraws the panel "
                    "by itself, as the 2013 board was measured doing, has not "
                    "been published."
                ),
                expert=(
                    "The scaler. On the January 2026 monitors, a MediaTek part "
                    "with G-SYNC logic inside: variable overdrive and Pulsar "
                    "timing. On G-SYNC Compatible monitors, an ordinary "
                    "Adaptive-Sync scaler that passed validation. In range it "
                    "follows the signal. At low rates this is less certain: since "
                    "firmware 1.1.4 the monitors offer 1 to 360 Hz and the driver "
                    "no longer repeats frames (TFTCentral); whether the scaler "
                    "re-scans by itself is unpublished."
                ),
            ),
        ),
        ChainRegion(
            id="tcon", kind="tcon", label="Timing controller",
            x=66, y=20, w=8, h=24,
            description=L(
                standard=(
                    "The timing controller and the drivers along the panel's "
                    "edge. It writes each frame into the panel line by line, "
                    "top to bottom. A full pass is one scan, and it takes a "
                    "fixed time whatever the frame rate: 2.78 ms at 360 Hz. "
                    "That fixed time is the ceiling of the range. A frame "
                    "that arrives before the pass has finished cannot be "
                    "started; it waits, or it replaces the rest of the pass "
                    "and tears."
                ),
                novice=(
                    "The timing controller, together with the driver circuits "
                    "along the edge of the panel. It writes each picture into the "
                    "panel one line at a time, from top to bottom. One complete "
                    "pass is called a scan. A scan takes the same time whatever "
                    "rate the game is running at: 2.78 ms on a 360 Hz panel. That "
                    "fixed time sets the top of the range. A picture that arrives "
                    "before the pass has finished cannot be started. Either it "
                    "waits, or it takes over for the rest of the pass and the "
                    "screen tears."
                ),
                expert=(
                    "Timing controller and edge drivers: write each frame line by "
                    "line, top to bottom. One scan takes a fixed 2.78 ms at 360 "
                    "Hz, which is the range's ceiling. A frame arriving mid-pass "
                    "waits or tears."
                ),
            ),
        ),
        ChainRegion(
            id="panel", kind="panel", label="LCD panel",
            x=76, y=6, w=20, h=44,
            description=L(
                standard=(
                    "The liquid-crystal panel. The monitors NVIDIA launched "
                    "G-SYNC Pulsar on are 27-inch, 2560 x 1440 IPS panels "
                    "with a 360 Hz maximum. Between scans each pixel holds "
                    "its value, but not indefinitely: left too long the "
                    "picture drifts and flickers, so the panel has a minimum "
                    "refresh rate as well as a maximum. The twin uses 48 Hz "
                    "as an illustrative floor. It is not these monitors' "
                    "figure: TFTCentral's review of the ASUS model gives a "
                    "variable refresh range of 1 to 360 Hz since firmware "
                    "1.1.4 (75 to 360 Hz on the launch firmware), which is "
                    "what the monitor accepts, and no source gives how long "
                    "the panel itself is left between scans. Those two rates "
                    "are the range inside which "
                    "the display can wait for the GPU. Two other display twins "
                    "in this repository look at different questions: "
                    "DellAlienwareOLED39 at a panel whose pixels make their "
                    "own light, and DellUltraSharp52 at one panel shared by "
                    "four computers."
                ),
                novice=(
                    "The liquid-crystal panel, the screen itself. The monitors "
                    "NVIDIA launched G-SYNC Pulsar on have 27-inch panels of the "
                    "IPS type, 2560 by 1440 pixels, that can redraw up to 360 "
                    "times a second. Between redraws each pixel holds its shade, "
                    "but not for ever. Left too long, the picture drifts and "
                    "flickers. So a panel has a slowest rate as well as a "
                    "fastest. The twin uses 48 redraws a second as an example of "
                    "the slowest. That is not the figure for these monitors. "
                    "TFTCentral's review of the ASUS model gives a range of 1 to "
                    "360 since update 1.1.4, and 75 to 360 with the software it "
                    "launched with. That range is what the monitor will accept "
                    "from the computer. No source says how long the panel itself "
                    "is left between redraws. The slowest and fastest rates mark "
                    "out the range within which the screen can wait for the "
                    "graphics processor. Two other display twins in this "
                    "repository look at different questions. DellAlienwareOLED39 "
                    "covers a panel whose pixels make their own light, and "
                    "DellUltraSharp52 covers one panel shared by four computers."
                ),
                expert=(
                    "The LCD panel: 27-inch 2560 x 1440 IPS, 360 Hz maximum on "
                    "the Pulsar launch monitors. Pixels hold between scans but "
                    "drift if left, so there is a minimum too. The twin's 48 Hz "
                    "floor is illustrative and not these monitors' figure: "
                    "TFTCentral gives 1 to 360 Hz since firmware 1.1.4 (75 to 360 "
                    "at launch) as the accepted range, and the panel's own hold "
                    "time is unpublished. See DellAlienwareOLED39 and "
                    "DellUltraSharp52 for other display questions."
                ),
            ),
        ),
        ChainRegion(
            id="backlight", kind="backlight", label="Backlight · Pulsar strobe",
            x=76, y=52, w=20, h=6,
            description=L(
                standard=(
                    "The backlight behind the panel, drawn under it at the "
                    "same width. Normally it is lit all the time. With "
                    "G-SYNC Pulsar it is dark for most of each frame and "
                    "pulses once the frame has been written: NVIDIA "
                    "describes several horizontal sections pulsed one after "
                    "another from top to bottom, each pulse lasting 25% of "
                    "the frame time, and TFTCentral counts ten sections. "
                    "Because the frame time changes every frame, the pulse "
                    "timing and brightness have to change with it. By "
                    "default it works from 90 frames a second to the "
                    "monitor's maximum (NVIDIA); TFTCentral reports a "
                    "setting that lowers the cut-off to 75. The trace lights "
                    "this region only on "
                    "the Pulsar step. PhysicsDisplay models what a backlight "
                    "costs in watts; DellAlienwareOLED39 models a panel that "
                    "has no backlight to strobe."
                ),
                novice=(
                    "The light behind the panel, drawn beneath it at the same "
                    "width. Normally it is on all the time. With G-SYNC Pulsar it "
                    "is dark for most of the time each picture is on screen, and "
                    "flashes once the picture has been written. NVIDIA describes "
                    "several horizontal strips that flash one after another from "
                    "top to bottom, each flash lasting 25% of the time between "
                    "pictures. TFTCentral counts ten strips. Because the time "
                    "between pictures changes with every picture, the timing and "
                    "brightness of the flashes have to change with it. By default "
                    "it works from 90 pictures a second up to the monitor's top "
                    "rate, according to NVIDIA. TFTCentral reports a setting that "
                    "lowers that starting point to 75. The trace lights this "
                    "block only on the Pulsar step. PhysicsDisplay models what a "
                    "backlight costs in watts. DellAlienwareOLED39 models a panel "
                    "with no backlight to flash."
                ),
                expert=(
                    "The backlight. Under Pulsar it is dark for most of each "
                    "frame and pulses after the write: sections pulsed top to "
                    "bottom, each for 25% of frame time (NVIDIA), ten sections "
                    "(TFTCentral), with timing and brightness tracking the "
                    "varying frame time. Default 90 fps to maximum (NVIDIA); "
                    "cut-off adjustable to 75 (TFTCentral). Lit only on the "
                    "Pulsar step. See PhysicsDisplay and DellAlienwareOLED39."
                ),
            ),
        ),
    ],
    stats=[
        Stat(label="What it is", value="Variable refresh rate: the display starts its scan when the GPU's frame arrives"),
        Stat(label="First shipped", value="2013, as a dedicated module inside the monitor (NVIDIA)"),
        Stat(label="G-SYNC Compatible", value="Since January 2019: validated Adaptive-Sync displays, no NVIDIA hardware (NVIDIA)"),
        Stat(label="Compatible range requirement", value="At least 2.4 to 1, for example 60 to 144 Hz (NVIDIA, 2019)"),
        Stat(label="Scaler integration", value="Announced 20 August 2024 with MediaTek; removes the separate module (NVIDIA)"),
        Stat(label="G-SYNC Pulsar", value="On sale since 7 January 2026 from Acer, AOC, ASUS and MSI, from $599 (NVIDIA)"),
        Stat(label="Pulsar launch monitors", value="27-inch, 2560 x 1440 IPS, 360 Hz, 500 nits peak HDR (NVIDIA)"),
        Stat(label="Pulsar pulse", value="25% of the frame time, rolling top to bottom (NVIDIA)"),
        Stat(label="Pulsar default window", value="90 frames a second to the monitor's maximum (NVIDIA)"),
        Stat(label="Pulsar firmware", value="NVIDIA's update page lists 1.1.4, 1.1.6 and 1.1.8 (read 27 November 2026); trade press reports 1.1.10 from September 2026 (search excerpts only)"),
        Stat(label="Motion clarity", value="'Over 1,000 Hz' effective: NVIDIA's claim"),
        Stat(label="Variable refresh range, Pulsar monitors", value="1 to 360 Hz since firmware 1.1.4; 75 to 360 Hz at launch (TFTCentral, ASUS model)"),
        Stat(label="Panel hold limit", value="Not published; the twin uses 48 Hz, illustrative"),
        Stat(label="Where a 48 Hz minimum is real", value="1,053 of 1,258 G-SYNC Compatible monitors in NVIDIA's list, 20 of them 48 to 360 Hz; the four 360 Hz Pulsar monitors are listed at 1 to 360 Hz, and a fifth Pulsar model, the 5K AOC AGP327KG, is listed only as 144Hz (NVIDIA, list dated 18 November 2026)"),
        Stat(label="Frame times in the trace", value="Illustrative"),
    ],
    sources=[
        SourceLink(
            label="NVIDIA — G-SYNC Pulsar gaming monitors available January 7, 2026 (models, 360 Hz, $599, 25% pulse, 90 FPS default floor, MediaTek scalers)",
            url="https://www.nvidia.com/en-us/geforce/news/g-sync-pulsar-gaming-monitors-available-january-7-2026/",
        ),
        SourceLink(
            label="NVIDIA Blog — NVIDIA, MediaTek to bring G-SYNC display technologies to more gamers (20 August 2024: G-SYNC in the scaler, no separate module)",
            url="https://blogs.nvidia.com/blog/mediatek-g-sync-displays/",
        ),
        SourceLink(
            label="NVIDIA — G-SYNC monitors product page (the tiers as NVIDIA describes them today; Pulsar as variable-frequency backlight strobing)",
            url="https://www.nvidia.com/en-us/geforce/products/g-sync-monitors/",
        ),
        SourceLink(
            label="NVIDIA — G-SYNC Compatible monitors (20 March 2019: 2.4:1 range requirement, 1 Hz to maximum for G-SYNC processors, over 300 tests, G-SYNC since 2013)",
            url="https://www.nvidia.com/en-us/geforce/news/g-sync-ces-2019-announcements/",
        ),
        SourceLink(
            label="NVIDIA — G-SYNC Compatible testing, phase 1 (27 May 2019: 503 monitors tested, 28 passed, 273 failed on range)",
            url="https://www.nvidia.com/en-us/geforce/news/g-sync-compatible-validation/",
        ),
        SourceLink(
            label="TFTCentral — NVIDIA G-SYNC Pulsar explored (ten backlight segments, compensation pulse, 90 fps default and 75 fps setting, variable overdrive, module moved to MediaTek scalers)",
            url="https://tftcentral.co.uk/articles/nvidia-g-sync-pulsar-explored-a-new-standard-for-monitor-motion-blur-reduction",
        ),
        SourceLink(
            label="TFTCentral — ASUS ROG Strix Pulsar XG27AQNGV review (13 March 2026: variable refresh range 1 to 360 Hz after firmware 1.1.4, 75 to 360 Hz with LFC below before it; 2x HDMI 2.1; $650)",
            url="https://tftcentral.co.uk/reviews/asus-rog-strix-pulsar-xg27aqngv",
        ),
        SourceLink(
            label="NVIDIA — G-SYNC Pulsar monitor firmware update (versions 1.1.4, 1.1.6 and 1.1.8 and what each changes; the four supported monitors)",
            url="https://www.nvidia.com/en-us/geforce/products/g-sync-monitors/update/",
        ),
        SourceLink(
            label="NVIDIA — G-SYNC gets even better (31 May 2015: driver 353.06 lets V-SYNC off disable G-SYNC above the maximum refresh rate; 'no minimum refresh rate')",
            url="https://www.nvidia.com/en-us/geforce/news/g-sync-gets-even-better/",
        ),
        SourceLink(
            label="NVIDIA — How to reduce lag: a guide to better system latency (1 October 2020: V-SYNC on with Reflex or Ultra Low Latency Mode caps the frame rate below the refresh rate)",
            url="https://www.nvidia.com/en-us/geforce/guides/system-latency-optimization-guide/",
        ),
        SourceLink(
            label="PC Perspective — Dissecting G-Sync and FreeSync (27 March 2015: the module re-scans the panel below its minimum; measured frame doubling and quadrupling; repeats centred between frames)",
            url="https://pcper.com/2015/03/dissecting-g-sync-and-freesync-how-the-technologies-differ/",
        ),
        SourceLink(
            label="NVIDIA, G-SYNC monitor list (variable refresh range per model; list dated 18 November 2026: 48 Hz minimum on 1,053 of 1,258 G-SYNC Compatible monitors, 1 to 360 Hz on the four 360 Hz Pulsar monitors)",
            url="https://www.nvidia.com/en-us/geforce/products/g-sync-monitors/specs/",
        ),
        SourceLink(
            label="VESA — Adaptive-Sync added to the DisplayPort 1.2a standard (12 May 2014)",
            url="https://vesa.org/featured-articles/vesa-adds-adaptive-sync-to-popular-displayport-video-standard/",
        ),
        SourceLink(
            label="HDMI Licensing Administrator — Variable Refresh Rate (the source waits until the next frame is ready to send it)",
            url="https://www.hdmi.org/spec21sub/variablerefreshrate",
        ),
    ],
)


FRAMES_INTRO_TITLE = L(
    novice="Sixty-eight frames, shown three ways",
    plain="One list of frames, three ways to show it",
    standard="The display waits for the GPU",
    technical="G-SYNC frame trace: fixed tearing, fixed V-SYNC, variable refresh",
    expert="G-SYNC frame trace",
)

FRAMES_INTRO = L(
    novice=(
        "A game finishes its pictures, called frames, at uneven moments. A "
        "monitor normally redraws to a steady beat. This page takes one "
        "list of 68 frames and shows what happens to them three ways. "
        "First, the monitor keeps its beat and each frame is shown the "
        "instant it is ready, which cuts the picture in two: watch the "
        "torn-frames counter. Second, each frame waits for the monitor's "
        "next beat: watch the milliseconds-waited counter. Third, the "
        "monitor drops its beat and waits for the frame, which is what "
        "G-SYNC does: both counters stay at zero. Then come the two "
        "places where that stops working, frames that are too slow and "
        "frames that are too fast, and last the newest feature, a "
        "backlight that flashes in step with the frames. One thing to "
        "know first: the monitor on this page is made up for the lesson. "
        "It can redraw as fast as 360 times a second, like the January 2026 "
        "G-SYNC Pulsar monitors, and no slower than 48 times a second, "
        "which is the slowest rate NVIDIA lists for most G-SYNC "
        "Compatible monitors (1,053 of 1,258). No monitor you can buy has "
        "both. NVIDIA lists the real Pulsar monitors as going all the way "
        "down to 1 redraw a second, so the too-slow part of this page "
        "does not happen on them."
    ),
    plain=(
        "One list of 68 frames with uneven render times, presented three "
        "ways. On a fixed refresh with V-SYNC off, a frame is shown the "
        "moment it finishes and tears if a scan is under way. On a fixed "
        "refresh with V-SYNC on, it waits for the next refresh. With "
        "variable refresh, which is what G-SYNC is, the display starts "
        "its scan when the frame arrives. Watch torn frames and "
        "milliseconds waited: both are zero for every frame inside the "
        "panel's range on the variable-refresh path, and not zero on the "
        "other two. The trace then leaves the range at both ends and "
        "finishes with G-SYNC Pulsar. Frame times are illustrative, and "
        "so is the panel: a 360 Hz ceiling like the January 2026 Pulsar monitors "
        "with the 48 Hz minimum NVIDIA lists for most G-SYNC Compatible "
        "monitors (1,053 of 1,258). The Pulsar monitors themselves are "
        "listed at 1 to 360 Hz, so the below-range step is not what they "
        "do."
    ),
    standard=(
        "One list of 68 frames with uneven render times, presented three "
        "ways by one model. On a fixed 360 Hz refresh with V-SYNC off, a "
        "finished frame is switched in at once and tears if a scan is "
        "under way. With V-SYNC on, it waits for the next scan. With "
        "variable refresh, the display starts its scan when the frame "
        "arrives. The two hero counters, torn frames and milliseconds "
        "waited for a refresh, are computed for frames inside the panel's "
        "range on the variable-refresh path and are zero on every step; "
        "the fixed-refresh columns beside them are not. The trace then "
        "shows the honest edges: below the panel's minimum the display "
        "repeats frames, and above its maximum the old trade returns. It "
        "ends with G-SYNC Pulsar strobing the backlight per frame. Time "
        "is kept in ticks of 1/72,000 s and every time ledger sums "
        "exactly. Frame times are illustrative. The panel is the twin's "
        "own: the 360 Hz ceiling of the January 2026 Pulsar monitors with a 48 Hz "
        "minimum, which NVIDIA's monitor list gives for 1,053 of its "
        "1,258 G-SYNC Compatible monitors, 20 of them 48 to 360 Hz. It is "
        "not the Pulsar monitors, which NVIDIA lists at 1 to 360 Hz."
    ),
    technical=(
        "68 frames, fixed render times, three presentations: fixed 360 Hz "
        "V-SYNC off (tears counted), fixed 360 Hz V-SYNC on (wait "
        "summed), VRR 48 to 360 Hz (scan on arrival). tornFrames and "
        "msWaitedForRefresh cover in-range frames on the VRR path: 0 "
        "throughout. Below range: LFC repeats. Above: V-SYNC wait or "
        "tear. Pulsar: 25% backlight duty per frame at 90 fps and above. "
        "Integer ticks of 1/72,000 s; elapsed = render + wait on every "
        "path. Panel is the twin's: 48 Hz minimum as on 1,053 of 1,258 "
        "G-SYNC Compatible listings (NVIDIA), not the Pulsar monitors' "
        "listed 1 to 360 Hz."
    ),
    expert=(
        "68 frames; fixed tear, fixed V-SYNC, VRR. In-range VRR: 0 torn, "
        "0 waited. LFC below, V-SYNC above, Pulsar last. Twin's panel: "
        "48 to 360 Hz; Pulsar monitors list 1 to 360 Hz."
    ),
)
