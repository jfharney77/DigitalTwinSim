"""Catalog for the NVIDIA G-SYNC twin — backend data, not frontend code.
G-SYNC is a feature and a certification, not one product, so the categories
are the forms it takes, the parts of the range, and the settings that decide
what happens at its edges. Categories map onto the signal-chain map via
``region_ids`` so the UI can light up where an entry lives. Copy is written
for a technically skilled reader new to variable refresh; vocabulary (VRR,
V-SYNC, scan-out, flip, LFC, overdrive, strobing) is spelled out on first
use. Figures are NVIDIA's or TFTCentral's where labelled; everything else is
illustrative or the twin's reading."""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="forms",
        name="The forms G-SYNC takes",
        blurb=(
            "One name covers three arrangements: a validated standard "
            "display, a display with NVIDIA's own logic in it, and that "
            "logic's newest feature, Pulsar."
        ),
        limits="A monitor is one of these; the GPU driver supports all of them",
        region_ids=["scaler", "module-2013"],
        options=[
            CatalogOption(
                id="gsync-compatible",
                name="G-SYNC Compatible",
                summary="A standard variable-refresh display that NVIDIA has tested. No NVIDIA hardware inside.",
                details=L(
                    standard=(
                        "Introduced with NVIDIA's first driver of 2019. The "
                        "monitor implements the industry's variable refresh "
                        "rate (VRR) standard, and NVIDIA validates that it "
                        "shows no 'blanking, pulsing, flickering, ghosting or "
                        "other artifacts' and that its range is at least 2.4 "
                        "to 1. In the first round of testing NVIDIA reported "
                        "that 28 of 503 monitors passed; 273 failed on range "
                        "alone. NVIDIA's product page describes this tier as "
                        "one that 'doesn't use NVIDIA processors but is "
                        "validated by NVIDIA'. It is now the common case and "
                        "includes televisions: NVIDIA's January 2026 driver "
                        "added 63 displays, among them 2026 TVs from LG and "
                        "Samsung."
                    ),
                    novice=(
                        "This is the most common kind of G-SYNC display, and it "
                        "has no NVIDIA parts inside. The monitor follows the "
                        "industry's own standard for variable refresh rate, VRR, "
                        "in which the screen redraws when a new picture is ready "
                        "and not on a fixed beat. NVIDIA tests such monitors and "
                        "gives its approval to the ones that pass. It checks that "
                        "the picture shows no 'blanking, pulsing, flickering, "
                        "ghosting or other artifacts', and that the fastest rate "
                        "the monitor can redraw at is at least 2.4 times the "
                        "slowest. NVIDIA introduced the scheme with its first "
                        "driver software of 2019. In the first round of testing "
                        "it reported that 28 of 503 monitors passed, and that 273 "
                        "failed on the range of rates alone. NVIDIA's product "
                        "page describes this tier as one that 'doesn't use NVIDIA "
                        "processors but is validated by NVIDIA'. It now includes "
                        "televisions. NVIDIA's January 2026 driver added 63 "
                        "displays, among them 2026 TVs from LG and Samsung."
                    ),
                    expert=(
                        "From NVIDIA's first 2019 driver. A standard VRR display "
                        "validated for no 'blanking, pulsing, flickering, "
                        "ghosting or other artifacts' and a range of at least 2.4 "
                        "to 1. First round: 28 of 503 passed, 273 failed on range "
                        "alone. Per NVIDIA it 'doesn't use NVIDIA processors but "
                        "is validated by NVIDIA'. Now the common case, TVs "
                        "included: the January 2026 driver added 63 displays."
                    ),
                ),
            ),
            CatalogOption(
                id="gsync-processor",
                name="G-SYNC",
                summary="A display with NVIDIA's G-SYNC logic in it: once a module, now part of the scaler.",
                details=L(
                    standard=(
                        "NVIDIA's product page describes this tier as having "
                        "'a NVIDIA G-SYNC processor' with 'a full variable "
                        "refresh rate (VRR) range and variable overdrive'. In "
                        "2019 NVIDIA put the range at 1 Hz to the panel's "
                        "maximum and said these displays pass over 300 tests. "
                        "Until 2024 the processor was a separate module; the "
                        "monitors that went on sale in January 2026 carry the "
                        "same logic inside a MediaTek scaler. TFTCentral's "
                        "review of the ASUS model found a 75 to 360 Hz range "
                        "on the launch firmware and 'the full intended 1 – "
                        "360Hz VRR range' after firmware 1.1.4."
                    ),
                    novice=(
                        "This kind of display has NVIDIA's own circuitry inside "
                        "it. NVIDIA's product page says it has 'a NVIDIA G-SYNC "
                        "processor' with 'a full variable refresh rate (VRR) "
                        "range and variable overdrive'. In 2019 NVIDIA said these "
                        "displays can redraw at any rate from once a second up to "
                        "the panel's fastest, and that they pass more than 300 "
                        "tests. Until 2024 the circuitry was a separate board. "
                        "The monitors that went on sale in January 2026 have the "
                        "same logic built into a chip made by MediaTek. The "
                        "website TFTCentral reviewed the ASUS model. It found "
                        "that the monitor could vary its rate between 75 and 360 "
                        "times a second with the software it launched with, and "
                        "across 'the full intended 1 – 360Hz VRR range' after an "
                        "update numbered 1.1.4."
                    ),
                    expert=(
                        "Per NVIDIA: 'a NVIDIA G-SYNC processor' with 'a full "
                        "variable refresh rate (VRR) range and variable "
                        "overdrive'; in 2019, 1 Hz to panel maximum and over 300 "
                        "tests. A separate module until 2024; the January 2026 "
                        "monitors carry the logic in a MediaTek scaler. "
                        "TFTCentral on the ASUS model: 75 to 360 Hz at launch, "
                        "'the full intended 1 – 360Hz VRR range' after firmware "
                        "1.1.4."
                    ),
                ),
            ),
            CatalogOption(
                id="gsync-ultimate",
                name="G-SYNC ULTIMATE",
                summary="The HDR tier of the module era, still listed by NVIDIA.",
                details=(
                    "Announced in 2019 as the G-SYNC processor plus high "
                    "dynamic range: NVIDIA's wording then was '1000 nits, "
                    "full matrix backlight and DCI-P3 color'. NVIDIA's "
                    "product page still lists the tier, without a "
                    "brightness figure. It adds nothing to the timing "
                    "this twin models and is here so the names are "
                    "complete."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="logic",
        name="Where the G-SYNC logic lives",
        blurb=(
            "The display-side logic has moved from a board of its own "
            "into a chip every monitor already has."
        ),
        limits="One or the other in a given monitor",
        region_ids=["scaler", "module-2013"],
        options=[
            CatalogOption(
                id="mediatek-scaler",
                name="Integrated in a MediaTek scaler",
                summary="Current: G-SYNC as a function of the monitor's own scaler chip.",
                details=L(
                    standard=(
                        "Announced by NVIDIA and MediaTek on 20 August 2024. "
                        "NVIDIA's statement is that integrating 'the full "
                        "suite of NVIDIA G-SYNC technologies' into MediaTek's "
                        "scalers 'eliminates the need for a separate G-SYNC "
                        "module'. The first monitors built this way went on "
                        "sale on 7 January 2026. TFTCentral notes one visible "
                        "consequence: the ASUS model has two HDMI 2.1 ports, "
                        "which earlier module-based monitors did not."
                    ),
                    novice=(
                        "Every monitor contains a chip called a scaler, which "
                        "receives the picture signal and prepares it for the "
                        "screen. MediaTek makes such chips. On 20 August 2024 "
                        "NVIDIA and MediaTek announced that NVIDIA's G-SYNC logic "
                        "would be built into MediaTek's scalers. NVIDIA's "
                        "statement says that integrating 'the full suite of "
                        "NVIDIA G-SYNC technologies' into the scaler 'eliminates "
                        "the need for a separate G-SYNC module'. The first "
                        "monitors made this way went on sale on 7 January 2026. "
                        "TFTCentral points out one result you can see. The ASUS "
                        "model has two HDMI 2.1 sockets, which the earlier "
                        "monitors with a separate board did not."
                    ),
                    expert=(
                        "Announced 20 August 2024: 'the full suite of NVIDIA "
                        "G-SYNC technologies' in MediaTek scalers 'eliminates the "
                        "need for a separate G-SYNC module'. First monitors on "
                        "sale 7 January 2026. One visible consequence per "
                        "TFTCentral: two HDMI 2.1 ports on the ASUS model."
                    ),
                ),
            ),
            CatalogOption(
                id="dedicated-module",
                name="The dedicated module",
                summary="History: the 2013 design, a separate NVIDIA board in place of the scaler.",
                details=L(
                    standard=(
                        "From 2013 a G-SYNC monitor contained an NVIDIA "
                        "module. It gave NVIDIA control of the whole range "
                        "and of overdrive, and TFTCentral describes it as "
                        "expensive. It is drawn dashed on the map and no "
                        "trace step lights it. PC Perspective's 2015 "
                        "measurements describe one thing it did that a "
                        "plain scaler did not: with 'a local frame buffer' "
                        "and its own logic it re-scanned the panel when "
                        "frames came slower than the panel's minimum. "
                        "AnandTech's 2024 article on the module could not "
                        "be read (the site has closed), so nothing else "
                        "about its internals is stated here."
                    ),
                    novice=(
                        "From 2013, a G-SYNC monitor had a separate NVIDIA "
                        "circuit board inside it. The board let NVIDIA control "
                        "the whole range of redraw rates and how hard the pixels "
                        "were driven. TFTCentral describes it as expensive. On "
                        "the map it is drawn with a dashed outline, and no step "
                        "of the trace lights it. Measurements made by the website "
                        "PC Perspective in 2015 describe one thing the board did "
                        "that an ordinary monitor chip did not. It had 'a local "
                        "frame buffer', its own stored copy of the picture, and "
                        "its own logic. When new pictures came more slowly than "
                        "the panel could be left waiting, the board redrew the "
                        "panel by itself. A 2024 article about the board on the "
                        "website AnandTech could not be read, because the site "
                        "has closed. So nothing more about the inside of the "
                        "board is stated here."
                    ),
                    expert=(
                        "The 2013 design: an NVIDIA module in place of the "
                        "scaler, controlling the full range and overdrive; "
                        "expensive per TFTCentral. Dashed on the map, never lit. "
                        "PC Perspective (2015): with 'a local frame buffer' it "
                        "re-scanned the panel itself below the panel's minimum. "
                        "AnandTech's 2024 article was unreadable (site closed), "
                        "so nothing further is stated."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="range",
        name="The refresh range",
        blurb=(
            "The display can wait for the GPU only between two rates: the "
            "fastest the panel can be scanned and the slowest it can be "
            "left."
        ),
        limits="Set by the panel and its electronics, not by a setting",
        region_ids=["panel", "tcon"],
        options=[
            CatalogOption(
                id="ceiling-360",
                name="The ceiling: 360 Hz",
                summary="One scan takes 2.78 ms and cannot be shortened.",
                details=(
                    "The January 2026 Pulsar monitors are 360 Hz panels "
                    "(NVIDIA). In the twin a scan is 200 ticks of "
                    "1/72,000 s, and a frame that arrives sooner than "
                    "that after the last scan started is above the range."
                ),
            ),
            CatalogOption(
                id="floor-48",
                name="The floor: 48 Hz in this twin",
                summary="The twin's pairing. A 48 Hz minimum is what most G-SYNC Compatible monitors list; the Pulsar monitors list 1 Hz.",
                details=(
                    "A 48 Hz minimum is real, on other monitors. NVIDIA's "
                    "G-SYNC monitor list (dated 18 November 2026, read 5 "
                    "December 2026) gives a variable refresh range for "
                    "each model: 1,053 of its 1,258 G-SYNC Compatible "
                    "monitors start at 48 Hz, 20 of them at 48 to 360 Hz, "
                    "and the four 360 Hz Pulsar monitors are listed at 1 "
                    "to 360 Hz. So the twin's panel, Pulsar strobing with a 48 "
                    "Hz minimum, is a pairing no shipped monitor has, "
                    "kept so that one trace can show both edges. "
                    "This is not the January 2026 monitors' figure. "
                    "TFTCentral's review of the ASUS model reports a "
                    "variable refresh range of 75 to 360 Hz on the "
                    "launch firmware and 1 to 360 Hz since firmware "
                    "1.1.4, in line with NVIDIA's 2019 statement that "
                    "displays with its processors run from 1 Hz. That "
                    "is what the monitor accepts from the driver. How "
                    "long the panel inside is physically left between "
                    "scans is not published, and that hold limit is "
                    "what the twin's 48 Hz stands for, so that the "
                    "below-range case can be shown. The 48 is also "
                    "unrelated to the 48 frames-a-second lower limit "
                    "for Pulsar that TFTCentral says NVIDIA considered "
                    "and dropped; Pulsar's lowest setting stays 75."
                ),
            ),
            CatalogOption(
                id="ratio-2-4",
                name="The 2.4 to 1 rule",
                summary="NVIDIA's minimum range for G-SYNC Compatible, for example 60 to 144 Hz.",
                details=L(
                    standard=(
                        "A range whose maximum is at least twice its minimum "
                        "can show any frame slower than the minimum by "
                        "scanning it twice, because twice the frame rate is "
                        "still inside the range. NVIDIA's stated reason for "
                        "the 2.4 to 1 requirement is that the monitor 'can "
                        "operate in VRR at any game frame rate'; it does not "
                        "name frame repetition as the means, and that link "
                        "is the twin's reading."
                    ),
                    novice=(
                        "NVIDIA requires a monitor's fastest redraw rate to be at "
                        "least 2.4 times its slowest, for example 60 to 144 times "
                        "a second. Here is why a ratio of at least two matters. "
                        "Suppose a game is producing pictures more slowly than "
                        "the monitor's slowest rate. The monitor can show each "
                        "picture twice. That doubles the redraw rate, and with a "
                        "ratio of two or more the doubled rate is still within "
                        "what the monitor can do. NVIDIA's stated reason for the "
                        "requirement is that the monitor 'can operate in VRR at "
                        "any game frame rate'. NVIDIA does not say that showing "
                        "pictures twice is how. That connection is this twin's "
                        "own interpretation."
                    ),
                    expert=(
                        "With maximum at least twice minimum, any frame slower "
                        "than the minimum can be scanned twice and stay in range. "
                        "NVIDIA's stated reason for 2.4 to 1 is that the monitor "
                        "'can operate in VRR at any game frame rate'; frame "
                        "repetition as the means is the twin's reading."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="below",
        name="Below the floor",
        blurb=(
            "When a frame takes longer than the panel can be left, the "
            "display scans the previous frame again."
        ),
        limits="Automatic; there is nothing to configure",
        region_ids=["scaler", "panel", "policy"],
        options=[
            CatalogOption(
                id="lfc",
                name="Low framerate compensation",
                summary="Repeat scans of the old frame, placed to stay clear of the next one.",
                details=L(
                    standard=(
                        "Low framerate compensation (LFC) is "
                        + term(
                            "low framerate compensation",
                            "the common name for repeating frames below the "
                            "minimum refresh"
                        )
                        + ". A scan cannot be interrupted, so where the repeats fall "
                        "matters: a new frame that arrives during one waits for "
                        "it. The twin guesses the next frame interval from the "
                        "last and spaces repeats evenly inside it. In the trace "
                        "that makes 13 repeat scans for 8 slow frames, and one "
                        "frame waits 1.39 ms. The rule is the twin's own, and "
                        "NVIDIA publishes none. The one measurement found, PC "
                        "Perspective's of a G-SYNC module in 2015, agrees in part: "
                        "the module paced its repeats 'centered within the "
                        "incoming frames' and tried to avoid 'a frame incoming "
                        "during a redraw'. It disagrees on the count: doubling "
                        "began near 37 frames a second, and on a 30 to 144 Hz "
                        "monitor a frame at 14 frames a second was drawn four "
                        "times where three would fit. On the January 2026 monitors "
                        "TFTCentral reports that since firmware 1.1.4 the driver "
                        "uses no LFC 'at any frame rate'; on the launch firmware "
                        "LFC below 75 frames a second re-armed Pulsar and caused "
                        "ghost images."
                    ),
                    novice=(
                        "A screen cannot be left showing one picture for too "
                        "long. When a game is slow, the display redraws the "
                        "picture it already has. The usual name for this is low "
                        "framerate compensation, or LFC. Once a redraw has begun "
                        "it cannot be stopped partway, so the timing of these "
                        "repeats matters. If a new picture arrives in the middle "
                        "of a repeat, it has to wait. This twin guesses how long "
                        "the next picture will take from how long the last one "
                        "took, and spaces the repeats evenly in between. In the "
                        "trace that gives 13 repeat redraws for 8 slow pictures, "
                        "and one picture waits 1.39 ms. That rule is the twin's "
                        "own invention. NVIDIA publishes none. The only "
                        "measurement found is PC Perspective's, of a monitor with "
                        "NVIDIA's separate board in 2015, and it agrees in part. "
                        "The board placed its repeats 'centered within the "
                        "incoming frames' and tried to avoid 'a frame incoming "
                        "during a redraw'. It disagrees on how many repeats there "
                        "were. Doubling began near 37 pictures a second. On a "
                        "monitor with a range of 30 to 144, a picture at 14 a "
                        "second was drawn four times where three would fit. For "
                        "the January 2026 monitors, TFTCentral reports that since "
                        "update 1.1.4 the driver repeats nothing 'at any frame "
                        "rate'. With the software they launched with, repeating "
                        "below 75 pictures a second set off the backlight pulsing "
                        "again and caused ghost images."
                    ),
                    expert=(
                        "LFC: repeat scans below the minimum refresh. A scan "
                        "cannot be interrupted, so repeat placement matters. The "
                        "twin predicts the next interval from the last and spaces "
                        "repeats evenly: 13 repeats for 8 slow frames, one frame "
                        "waiting 1.39 ms. The rule is the twin's; NVIDIA "
                        "publishes none. PC Perspective (2015, module) agrees on "
                        "pacing ('centered within the incoming frames', avoiding "
                        "'a frame incoming during a redraw') and disagrees on "
                        "count: doubling from about 37 fps, four draws at 14 fps "
                        "on a 30 to 144 Hz monitor. On the 2026 monitors, per "
                        "TFTCentral, no LFC 'at any frame rate' since firmware "
                        "1.1.4; at launch, LFC below 75 fps re-armed Pulsar and "
                        "ghosted."
                    ),
                ),
            ),
            CatalogOption(
                id="forced-repeat",
                name="A forced repeat at the hold limit",
                summary="What happens with no guess: the panel is rescanned when its time runs out.",
                details=L(
                    standard=(
                        "The first slow frame after a run of fast ones has "
                        "no slow history to guess from. The twin's display "
                        "rescans the old frame when the 20.8 ms hold limit "
                        "is reached. In the trace this happens once, on the "
                        "first frame of the below-range step."
                    ),
                    novice=(
                        "The twin's display plans its repeats by guessing from "
                        "the previous picture. The first slow picture after a run "
                        "of fast ones gives it nothing to guess from, because the "
                        "pictures before it were not slow. So the display simply "
                        "holds the old picture as long as it is allowed to, 20.8 "
                        "ms in this twin, and then redraws it. In the trace this "
                        "happens once, on the first picture of the step that goes "
                        "below the range."
                    ),
                    expert=(
                        "The first slow frame has no slow history to predict "
                        "from, so the old frame is rescanned when the 20.8 ms "
                        "hold limit expires. Once in the trace, on the first "
                        "below-range frame."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="above",
        name="Above the ceiling",
        blurb=(
            "When frames come faster than the panel can scan, the display "
            "has nothing to wait for and a driver setting picks the "
            "outcome."
        ),
        limits="One V-SYNC setting; a cap is optional",
        region_ids=["policy", "output"],
        options=[
            CatalogOption(
                id="vsync-on-above",
                name="V-SYNC on",
                summary="The frame waits for the scan to finish. No tear, some delay. The trace uses this.",
                details=L(
                    standard=(
                        "Above the ceiling this is fixed refresh at the "
                        "maximum rate with V-SYNC (vertical synchronisation) "
                        "on. In the trace the sixteen fast frames wait 10.4 "
                        "ms in total, tick for tick what the fixed-refresh "
                        "V-SYNC path waits for the same frames."
                    ),
                    novice=(
                        "When a game produces pictures faster than the screen can "
                        "redraw, one option is to make each new picture wait "
                        "until the redraw in progress has finished. This setting "
                        "is called V-SYNC, short for vertical synchronisation. "
                        "Nothing on screen is torn, but there is a small delay. "
                        "Above the screen's top rate this behaves exactly like an "
                        "ordinary fixed-rate display running flat out with V-SYNC "
                        "on. In the trace the sixteen fast pictures wait 10.4 ms "
                        "in total. That is exactly what the fixed-rate path with "
                        "V-SYNC waits for the same pictures."
                    ),
                    expert=(
                        "Above the ceiling, VRR with V-SYNC on is fixed refresh "
                        "at maximum rate with V-SYNC. The sixteen fast frames "
                        "wait 10.4 ms in total, tick for tick the fixed-refresh "
                        "V-SYNC figure."
                    ),
                ),
            ),
            CatalogOption(
                id="vsync-off-above",
                name="V-SYNC off",
                summary="The frame is shown at once, mid-scan. No delay, and it tears.",
                details=L(
                    standard=(
                        "Every frame that waited in the trace arrived while "
                        "a scan was under way; with V-SYNC off each would be "
                        "switched in at that moment instead. The twin "
                        "reports that count beside the wait. NVIDIA added "
                        "the option in driver 353.06 on 31 May 2015: with "
                        "V-SYNC off, G-SYNC is disabled above the monitor's "
                        "maximum, which in NVIDIA's words will 'reintroduce "
                        "tearing' and improve input latency 'ever so "
                        "slightly'."
                    ),
                    novice=(
                        "The other option above the screen's top rate is to "
                        "switch V-SYNC off. Then a new picture is shown the "
                        "instant it is ready, even if the screen is partway "
                        "through drawing the previous one. The screen then shows "
                        "part of one picture above part of another, which is "
                        "called a tear. Every picture that had to wait in the "
                        "trace arrived while a redraw was under way, so with "
                        "V-SYNC off each of them would have been switched in at "
                        "that moment. The twin reports that count next to the "
                        "waiting time. NVIDIA added this choice in driver version "
                        "353.06 on 31 May 2015. With V-SYNC off, G-SYNC stops "
                        "working above the monitor's top rate, which in NVIDIA's "
                        "words will 'reintroduce tearing' and improve input "
                        "latency 'ever so slightly'."
                    ),
                    expert=(
                        "With V-SYNC off, each frame that waited in the trace "
                        "would be switched in mid-scan; the twin reports that "
                        "count beside the wait. Option added in driver 353.06 (31 "
                        "May 2015): G-SYNC is disabled above the maximum, which "
                        "will 'reintroduce tearing' and improve input latency "
                        "'ever so slightly'."
                    ),
                ),
            ),
            CatalogOption(
                id="frame-cap",
                name="A frame-rate cap under the maximum",
                summary="Keep the game just inside the range so neither happens.",
                details=L(
                    standard=(
                        "A limiter holds the game a few frames a second "
                        "below the panel's maximum, so every frame arrives "
                        "after the previous scan has finished. NVIDIA's "
                        "latency guide describes its own version: with "
                        "G-SYNC, V-SYNC on and Reflex or Ultra Low Latency "
                        "Mode, the driver 'will automatically cap the "
                        "framerate below the refresh rate'. Blur Busters' "
                        "G-SYNC 101 guide is the usual reference for a "
                        "manual cap and for how far below; it refused the "
                        "request again (HTTP 403) and no figure is quoted "
                        "from it. The trace does not include a capped step."
                    ),
                    novice=(
                        "A third way to deal with a game that runs too fast is to "
                        "stop it running too fast. A limiter holds the game to a "
                        "few pictures a second fewer than the screen's top rate. "
                        "Every picture then arrives after the previous redraw has "
                        "finished, and the problem never comes up. NVIDIA's guide "
                        "to reducing delay describes its own version. With "
                        "G-SYNC, V-SYNC on, and either Reflex or Ultra Low "
                        "Latency Mode, the driver 'will automatically cap the "
                        "framerate below the refresh rate'. The usual place to "
                        "read about setting a limit by hand, and how far below "
                        "the top rate to set it, is the Blur Busters website's "
                        "G-SYNC 101 guide. That site refused this twin's request "
                        "for the page again, so no figure from it is quoted. The "
                        "trace does not include a step with a limiter."
                    ),
                    expert=(
                        "A cap a few fps under the maximum keeps every frame "
                        "arriving after the previous scan. NVIDIA's latency "
                        "guide: with G-SYNC, V-SYNC on and Reflex or ULLM the "
                        "driver 'will automatically cap the framerate below the "
                        "refresh rate'. Blur Busters' G-SYNC 101 is the usual "
                        "reference for a manual cap; it returned HTTP 403 again "
                        "and nothing is quoted. No capped step in the trace."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="fixed",
        name="Fixed refresh, for contrast",
        blurb=(
            "The two arrangements variable refresh replaces. The trace "
            "runs both on the same frames."
        ),
        limits="The counterfactuals; not a recommendation",
        region_ids=["framebuffer", "output"],
        options=[
            CatalogOption(
                id="fixed-vsync-off",
                name="Fixed refresh, V-SYNC off",
                summary="Flip the moment a frame is done. 53 of the trace's 68 frames tear at 360 Hz.",
                details=L(
                    standard=(
                        "The scan under way shows the old frame above the "
                        "flip and the new frame below it. The only frames "
                        "that do not tear are those that happen to finish "
                        "exactly as a scan starts."
                    ),
                    novice=(
                        "This is an ordinary fixed-rate screen with V-SYNC off. A "
                        "new picture is switched in the moment it is finished. If "
                        "the screen is partway through a redraw, the part already "
                        "drawn shows the old picture and the rest shows the new "
                        "one, with a visible break between them. The only "
                        "pictures that escape this are the ones that happen to be "
                        "finished at exactly the moment a redraw starts."
                    ),
                    expert=(
                        "Old frame above the flip, new frame below. Only frames "
                        "finishing exactly on a scan start do not tear."
                    ),
                ),
            ),
            CatalogOption(
                id="fixed-vsync-on",
                name="Fixed refresh, V-SYNC on",
                summary="Hold each frame for the next scan. 61.2 ms waited over the trace at 360 Hz.",
                details=L(
                    standard=(
                        "Nothing tears. Each frame waits up to one refresh "
                        "period, the GPU waits with it, and each frame stays "
                        "on screen for a whole number of periods whatever "
                        "its render time, which is seen as stutter. The wait "
                        "shrinks as the refresh rate rises: the same frames "
                        "wait 753 ms in total on a 60 Hz display in this "
                        "model."
                    ),
                    novice=(
                        "This is an ordinary fixed-rate screen with V-SYNC on. "
                        "Nothing is torn. But each finished picture has to wait "
                        "for the next redraw, which can be as long as the gap "
                        "between two redraws, and the graphics processor waits "
                        "along with it. Each picture also stays on screen for a "
                        "whole number of redraws, however long it actually took "
                        "to make. That shows up as uneven, stuttering motion. The "
                        "waiting gets shorter as the screen's rate goes up. In "
                        "this model the same pictures wait 753 ms in total on a "
                        "screen that redraws 60 times a second."
                    ),
                    expert=(
                        "No tearing. Each frame waits up to one refresh period, "
                        "the GPU with it, and is shown for a whole number of "
                        "periods: stutter. The wait shrinks with refresh rate: "
                        "the same frames wait 753 ms in total at 60 Hz in this "
                        "model."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="pulsar",
        name="Backlight strobing",
        blurb=(
            "Pulsing the backlight shortens the time each frame is "
            "visible, which sharpens motion. Pulsar does it at a varying "
            "rate."
        ),
        limits="Pulsar needs a Pulsar monitor and, per TFTCentral, a GeForce GPU",
        region_ids=["backlight", "scaler"],
        options=[
            CatalogOption(
                id="pulsar-strobe",
                name="G-SYNC Pulsar",
                summary="Variable-frequency strobing together with variable refresh. On sale since January 2026.",
                details=L(
                    standard=(
                        "NVIDIA describes a backlight in several horizontal "
                        "sections pulsed in a rolling scan from top to "
                        "bottom, each pulse lasting 25% of the frame time. "
                        "TFTCentral counts ten sections and reports that "
                        "pulse width and amplitude are adjusted, with an "
                        "extra compensation pulse during rapid changes, to "
                        "keep brightness steady. By default it works from 90 "
                        "frames a second to the maximum (NVIDIA). TFTCentral "
                        "describes the same setting as the rate Pulsar turns "
                        "off at, so that at 90 it is active from 91, and "
                        "reports that it can be lowered to 75 and no "
                        "further. NVIDIA's 'over 1,000 Hz' effective motion "
                        "clarity is its own claim. NVIDIA has updated the "
                        "monitors' firmware since launch: 1.1.4 added a "
                        "fixed 60 Hz strobing mode, and 1.1.8 was the "
                        "newest version in the text of its update page in "
                        "November 2026 (trade press reports a 1.1.10 from "
                        "September 2026, seen only in search excerpts). The "
                        "twin models only the duty: on-time is a quarter of "
                        "each strobed interval, and it strobes at exactly "
                        "90 frames a second, following NVIDIA's wording."
                    ),
                    novice=(
                        "A liquid-crystal screen has a light behind it. If that "
                        "light flashes briefly for each picture, where normally "
                        "it would stay on, each picture is visible for less time "
                        "and moving things look sharper. Pulsar does this while "
                        "the rate of pictures is changing. NVIDIA describes the "
                        "light as divided into several horizontal strips that "
                        "flash one after another from top to bottom, each flash "
                        "lasting 25% of the time a picture is on screen. "
                        "TFTCentral counts ten strips. It reports that the length "
                        "and strength of the flashes are adjusted, with an extra "
                        "flash during sudden changes, to keep the brightness "
                        "steady. By default it works from 90 pictures a second up "
                        "to the monitor's top rate, according to NVIDIA. "
                        "TFTCentral describes the same setting as the rate at "
                        "which Pulsar switches off, so that at 90 it is active "
                        "from 91, and reports that the setting can be lowered to "
                        "75 and no further. NVIDIA's figure of 'over 1,000 Hz' "
                        "effective motion clarity is its own claim. NVIDIA has "
                        "updated the monitors' built-in software since launch. "
                        "Version 1.1.4 added a mode that flashes at a fixed 60 "
                        "times a second. Version 1.1.8 was the newest named in "
                        "the text of NVIDIA's update page in November 2026. The "
                        "trade press reports a 1.1.10 from September 2026, which "
                        "this twin saw only in search excerpts. The twin models "
                        "one thing only: the light is on for a quarter of each "
                        "interval. It flashes at exactly 90 pictures a second, "
                        "following NVIDIA's wording."
                    ),
                    expert=(
                        "Per NVIDIA: a sectioned backlight pulsed in a rolling "
                        "scan top to bottom, each pulse 25% of frame time. "
                        "TFTCentral: ten sections, pulse width and amplitude "
                        "adjusted with a compensation pulse to hold brightness. "
                        "Default 90 fps to maximum (NVIDIA); TFTCentral reads the "
                        "setting as the cut-off (active from 91), adjustable down "
                        "to 75. 'Over 1,000 Hz' is NVIDIA's claim. Firmware: "
                        "1.1.4 added fixed 60 Hz strobing; 1.1.8 newest on "
                        "NVIDIA's page in November 2026 (a 1.1.10 from September "
                        "2026 seen only in search excerpts). The twin models only "
                        "the 25% duty and strobes at exactly 90."
                    ),
                ),
            ),
            CatalogOption(
                id="ulmb-2",
                name="ULMB 2, at a fixed rate",
                summary="The predecessor: strobing at a fixed refresh rate, without variable refresh.",
                details=L(
                    standard=(
                        "Ultra Low Motion Blur (ULMB) dates from 2014 and "
                        "ULMB 2 from 2023, per TFTCentral. Both strobe at "
                        "fixed refresh rates, so choosing them meant giving "
                        "up variable refresh. Pulsar's point is that the "
                        "choice is no longer needed."
                    ),
                    novice=(
                        "Flashing the backlight to sharpen motion is not new. "
                        "NVIDIA's earlier versions were Ultra Low Motion Blur, or "
                        "ULMB, from 2014, and ULMB 2, from 2023, according to "
                        "TFTCentral. Both only work when the screen redraws at a "
                        "fixed rate. So a player who chose them had to give up "
                        "variable refresh. The point of Pulsar is that the player "
                        "no longer has to choose."
                    ),
                    expert=(
                        "ULMB (2014) and ULMB 2 (2023), per TFTCentral, strobe at "
                        "fixed refresh only, so they excluded VRR. Pulsar removes "
                        "the choice."
                    ),
                ),
            ),
            CatalogOption(
                id="ambient-adaptive",
                name="Ambient Adaptive Technology",
                summary="A light sensor that adjusts brightness and colour temperature to the room.",
                details=(
                    "Included on every Pulsar monitor launched in "
                    "January 2026 (NVIDIA). It is unrelated to frame "
                    "timing and is not modelled or drawn."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="overdrive",
        name="Overdrive",
        blurb=(
            "A liquid-crystal pixel is pushed harder than its target to "
            "get there in time. How hard depends on how long the frame "
            "lasts."
        ),
        limits="Handled by the display; not modelled in the trace",
        region_ids=["scaler", "tcon"],
        options=[
            CatalogOption(
                id="variable-overdrive",
                name="Variable overdrive",
                summary="The push is retuned as the frame time changes. Part of the G-SYNC tier.",
                details=L(
                    standard=(
                        "With a fixed refresh one overdrive setting can be "
                        "tuned for one frame time. With variable refresh the "
                        "frame time changes constantly, and a fixed setting "
                        "overshoots at some rates and falls short at others. "
                        "NVIDIA lists variable overdrive as part of the "
                        "G-SYNC tier; TFTCentral reports that Pulsar also "
                        "varies it by screen position."
                    ),
                    novice=(
                        "The pixels in a liquid-crystal screen are slow to "
                        "change. To get one to its new shade in time, the screen "
                        "pushes it harder than the shade strictly needs. This is "
                        "called overdrive. How hard to push depends on how long "
                        "the picture will be on screen. On a fixed-rate screen "
                        "that time is always the same, so one setting can be "
                        "tuned to fit. With variable refresh the time changes "
                        "constantly. A single setting then pushes too hard at "
                        "some rates and not hard enough at others. NVIDIA lists "
                        "variable overdrive, which adjusts the push as the time "
                        "changes, as part of its G-SYNC tier. TFTCentral reports "
                        "that Pulsar also varies it according to position on the "
                        "screen."
                    ),
                    expert=(
                        "One overdrive setting fits one frame time; under VRR a "
                        "fixed setting overshoots at some rates and undershoots "
                        "at others. Variable overdrive is part of the G-SYNC tier "
                        "per NVIDIA; per TFTCentral, Pulsar also varies it by "
                        "screen position."
                    ),
                ),
            ),
            CatalogOption(
                id="fixed-overdrive",
                name="A single overdrive setting",
                summary="What a display without variable overdrive uses across its whole range.",
                details=(
                    "Not excluded by G-SYNC Compatible validation as far "
                    "as the sources opened here say; the validation "
                    "tests for visible artifacts."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="link",
        name="The connection",
        blurb=(
            "Variable refresh is carried by the video link: the source "
            "varies the idle gap between frames."
        ),
        limits="One cable per display",
        region_ids=["cable", "output"],
        options=[
            CatalogOption(
                id="displayport",
                name="DisplayPort",
                summary="The link G-SYNC has used since 2013, and the one Adaptive-Sync is defined on.",
                details=(
                    "The GPU's output stretches vertical blanking, "
                    + term(
                        "vertical blanking",
                        "the gap between the last line of one frame and the first "
                        "of the next"
                    )
                    + ", until the next frame is ready. This is a general "
                    "description of how variable refresh is signalled, not a "
                    "quotation from a source opened for this twin. VESA's 2014 "
                    "announcement, which added Adaptive-Sync to DisplayPort 1.2a, "
                    "says only that it lets the display 'dynamically match a GPU's "
                    "rendering rate, on a frame-by-frame basis'."
                ),
            ),
            CatalogOption(
                id="hdmi",
                name="HDMI",
                summary="HDMI 2.1 carries variable refresh too; it is how validated televisions connect.",
                details=(
                    "NVIDIA's validated list includes televisions, and "
                    "TFTCentral notes that the scaler-integrated ASUS "
                    "Pulsar monitor has two HDMI 2.1 ports, limited to "
                    "120 Hz when it was reviewed. The HDMI body's page "
                    "describes the feature as the source 'waiting until "
                    "the next frame is ready to transport it'."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="source",
        name="The GPU side",
        blurb=(
            "Frames come from a game at uneven intervals. That unevenness "
            "is the whole reason for the feature."
        ),
        limits="The trace uses one fixed list of 68 render times",
        region_ids=["game", "framebuffer"],
        options=[
            CatalogOption(
                id="uneven-frames",
                name="Uneven render times",
                summary="Each frame takes as long as its contents need. Illustrative figures.",
                details=(
                    "The trace's frames run from 1.67 ms to 40 ms. They "
                    "are chosen to sit inside the range, below it and "
                    "above it in turn, and are not measurements of any "
                    "game."
                ),
            ),
            CatalogOption(
                id="geforce-gpu",
                name="A GeForce GPU",
                summary="G-SYNC is a feature of NVIDIA's GeForce drivers.",
                details=(
                    "G-SYNC Compatible support began with the GTX "
                    "10-series in 2019 (NVIDIA). TFTCentral reports that "
                    "Pulsar currently works only with GeForce GPUs, and "
                    "that plain variable refresh on the Pulsar monitor "
                    "also works from an AMD GPU. A G-SYNC Compatible "
                    "monitor is a standard variable-refresh display and "
                    "is not tied to NVIDIA in the other direction."
                ),
            ),
        ],
    ),
]
