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
                details=(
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
            ),
            CatalogOption(
                id="gsync-processor",
                name="G-SYNC",
                summary="A display with NVIDIA's G-SYNC logic in it: once a module, now part of the scaler.",
                details=(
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
                details=(
                    "Announced by NVIDIA and MediaTek on 20 August 2024. "
                    "NVIDIA's statement is that integrating 'the full "
                    "suite of NVIDIA G-SYNC technologies' into MediaTek's "
                    "scalers 'eliminates the need for a separate G-SYNC "
                    "module'. The first monitors built this way went on "
                    "sale on 7 January 2026. TFTCentral notes one visible "
                    "consequence: the ASUS model has two HDMI 2.1 ports, "
                    "which earlier module-based monitors did not."
                ),
            ),
            CatalogOption(
                id="dedicated-module",
                name="The dedicated module",
                summary="History: the 2013 design, a separate NVIDIA board in place of the scaler.",
                details=(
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
                summary="Illustrative. The longest the panel is left between scans, 20.8 ms.",
                details=(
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
                details=(
                    "A range whose maximum is at least twice its minimum "
                    "can show any frame slower than the minimum by "
                    "scanning it twice, because twice the frame rate is "
                    "still inside the range. NVIDIA's stated reason for "
                    "the 2.4 to 1 requirement is that the monitor 'can "
                    "operate in VRR at any game frame rate'; it does not "
                    "name frame repetition as the means, and that link "
                    "is the twin's reading."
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
                details=(
                    "Low framerate compensation (LFC) is the common name "
                    "for repeating frames below the minimum refresh. A "
                    "scan cannot be interrupted, so where the repeats "
                    "fall matters: a new frame that arrives during one "
                    "waits for it. The twin guesses the next frame "
                    "interval from the last and spaces repeats evenly "
                    "inside it. In the trace that makes 13 repeat scans "
                    "for 8 slow frames, and one frame waits 1.39 ms. The "
                    "rule is the twin's own, and NVIDIA publishes none. "
                    "The one measurement found, PC Perspective's of a "
                    "G-SYNC module in 2015, agrees in part: the module "
                    "paced its repeats 'centered within the incoming "
                    "frames' and tried to avoid 'a frame incoming during "
                    "a redraw'. It disagrees on the count: doubling "
                    "began near 37 frames a second, and on a 30 to 144 "
                    "Hz monitor a frame at 14 frames a second was drawn "
                    "four times where three would fit. On the January "
                    "2026 monitors TFTCentral reports that since "
                    "firmware 1.1.4 the driver uses no LFC 'at any "
                    "frame rate'; on the launch firmware LFC below 75 "
                    "frames a second re-armed Pulsar and caused ghost "
                    "images."
                ),
            ),
            CatalogOption(
                id="forced-repeat",
                name="A forced repeat at the hold limit",
                summary="What happens with no guess: the panel is rescanned when its time runs out.",
                details=(
                    "The first slow frame after a run of fast ones has "
                    "no slow history to guess from. The twin's display "
                    "rescans the old frame when the 20.8 ms hold limit "
                    "is reached. In the trace this happens once, on the "
                    "first frame of the below-range step."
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
                details=(
                    "Above the ceiling this is fixed refresh at the "
                    "maximum rate with V-SYNC (vertical synchronisation) "
                    "on. In the trace the sixteen fast frames wait 10.4 "
                    "ms in total, tick for tick what the fixed-refresh "
                    "V-SYNC path waits for the same frames."
                ),
            ),
            CatalogOption(
                id="vsync-off-above",
                name="V-SYNC off",
                summary="The frame is shown at once, mid-scan. No delay, and it tears.",
                details=(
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
            ),
            CatalogOption(
                id="frame-cap",
                name="A frame-rate cap under the maximum",
                summary="Keep the game just inside the range so neither happens.",
                details=(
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
                details=(
                    "The scan under way shows the old frame above the "
                    "flip and the new frame below it. The only frames "
                    "that do not tear are those that happen to finish "
                    "exactly as a scan starts."
                ),
            ),
            CatalogOption(
                id="fixed-vsync-on",
                name="Fixed refresh, V-SYNC on",
                summary="Hold each frame for the next scan. 61.2 ms waited over the trace at 360 Hz.",
                details=(
                    "Nothing tears. Each frame waits up to one refresh "
                    "period, the GPU waits with it, and each frame stays "
                    "on screen for a whole number of periods whatever "
                    "its render time, which is seen as stutter. The wait "
                    "shrinks as the refresh rate rises: the same frames "
                    "wait 753 ms in total on a 60 Hz display in this "
                    "model."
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
                details=(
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
            ),
            CatalogOption(
                id="ulmb-2",
                name="ULMB 2, at a fixed rate",
                summary="The predecessor: strobing at a fixed refresh rate, without variable refresh.",
                details=(
                    "Ultra Low Motion Blur (ULMB) dates from 2014 and "
                    "ULMB 2 from 2023, per TFTCentral. Both strobe at "
                    "fixed refresh rates, so choosing them meant giving "
                    "up variable refresh. Pulsar's point is that the "
                    "choice is no longer needed."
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
                details=(
                    "With a fixed refresh one overdrive setting can be "
                    "tuned for one frame time. With variable refresh the "
                    "frame time changes constantly, and a fixed setting "
                    "overshoots at some rates and falls short at others. "
                    "NVIDIA lists variable overdrive as part of the "
                    "G-SYNC tier; TFTCentral reports that Pulsar also "
                    "varies it by screen position."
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
                    "The GPU's output stretches vertical blanking, the "
                    "gap between the last line of one frame and the "
                    "first of the next, until the next frame is ready. "
                    "This is a general description of how variable "
                    "refresh is signalled, not a quotation from a source "
                    "opened for this twin. VESA's 2014 announcement, "
                    "which added Adaptive-Sync to DisplayPort 1.2a, says "
                    "only that it lets the display 'dynamically match a "
                    "GPU's rendering rate, on a frame-by-frame basis'."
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
