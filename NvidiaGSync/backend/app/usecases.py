"""Use cases for the NVIDIA G-SYNC twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). All three are representative: none describes a named
customer. Figures in the outcomes are the twin's arithmetic on illustrative
frame times unless they are labelled as NVIDIA's."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="competitive-shooter-360",
        title="A competitive shooter on a 360 Hz Pulsar monitor",
        summary=(
            "Representative. High, uneven frame rates that sometimes run "
            "past the panel's maximum: the case for a cap and for Pulsar."
        ),
        narrative=[
            L(
                standard=(
                    "This player's game runs between 200 and 400 frames a "
                    "second depending on the scene. Most frames land inside "
                    "the monitor's range, where the display starts its scan "
                    "when the frame arrives: nothing tears and nothing waits. "
                    "The trouble is the top end. A frame that finishes in "
                    "under 2.78 ms arrives while the previous scan is still "
                    "under way, and then the monitor has nothing to wait for."
                ),
                novice=(
                    "This player's game produces between 200 and 400 pictures a "
                    "second, depending on what is happening in it. Most of them "
                    "fall within what the monitor can keep up with. For those, "
                    "the screen begins drawing when the picture arrives, so "
                    "nothing is torn and nothing waits. The trouble is at the "
                    "fast end. A picture that is finished in less than 2.78 ms "
                    "arrives while the screen is still drawing the one before. At "
                    "that point the monitor has nothing to wait for."
                ),
                expert=(
                    "200 to 400 fps by scene. In range, the scan starts on frame "
                    "arrival: no tear, no wait. Above it, a frame done in under "
                    "2.78 ms arrives mid-scan and the display has nothing to wait "
                    "for."
                ),
            ),
            L(
                standard=(
                    "So the player caps the frame rate a little below 360. "
                    "Every frame now arrives after the last scan has "
                    "finished and the game stays inside the range. With the "
                    "frame rate held above 90, G-SYNC Pulsar can strobe the "
                    "backlight for every frame, lit for a quarter of each "
                    "frame time, which is the reason to buy this monitor "
                    "instead of an ordinary 360 Hz one."
                ),
                novice=(
                    "So the player sets a limit that holds the game a little "
                    "below 360 pictures a second. Now every picture arrives after "
                    "the previous one has been fully drawn, and the game stays "
                    "within the monitor's range. With the rate kept above 90, "
                    "G-SYNC Pulsar can flash the backlight for every picture, lit "
                    "for a quarter of the time each one is on screen. That "
                    "feature is the reason to buy this monitor and not an "
                    "ordinary 360 Hz one."
                ),
                expert=(
                    "A cap just under 360 keeps every frame arriving after the "
                    "last scan. Held above 90 fps, Pulsar strobes every frame at "
                    "a 25% duty: the reason to buy this monitor over a plain 360 "
                    "Hz one."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="forms", option_id="gsync-processor", qty=1,
                        rationale="Pulsar is part of the G-SYNC tier, not of G-SYNC Compatible."),
            UseCaseItem(category_id="logic", option_id="mediatek-scaler", qty=1,
                        rationale="The January 2026 Pulsar monitors carry G-SYNC in the scaler."),
            UseCaseItem(category_id="range", option_id="ceiling-360", qty=1,
                        rationale="A 2.78 ms scan sets how fast a frame may usefully arrive."),
            UseCaseItem(category_id="above", option_id="frame-cap", qty=1,
                        rationale="Keeps every frame inside the range, where it neither tears nor waits."),
            UseCaseItem(category_id="pulsar", option_id="pulsar-strobe", qty=1,
                        rationale="Strobes with variable refresh from 90 frames a second upward."),
        ],
        outcomes=[
            Stat(label="Frames inside the range", value="0 torn, 0 ms waited (the twin's hero counters)"),
            Stat(label="Sixteen uncapped frames above 360 a second", value="10.4 ms waited, or 16 tears (illustrative frame times)"),
            Stat(label="Backlight on-time with Pulsar", value="25% of each frame time (NVIDIA)"),
            Stat(label="Pulsar window", value="90 frames a second to the maximum, by default (NVIDIA)"),
        ],
    ),
    UseCase(
        id="heavy-game-near-the-floor",
        title="A demanding single-player game at 30 to 60 frames a second",
        summary=(
            "Representative. Frame rates around and below the panel's "
            "minimum, where the display has to repeat frames."
        ),
        narrative=[
            L(
                standard=(
                    "This player turns the settings up and accepts a low "
                    "frame rate. Above the panel's minimum refresh the "
                    "display simply waits for each frame, and a game that "
                    "wanders between 50 and 60 frames a second looks even, "
                    "where on a fixed 60 Hz display with V-SYNC it would "
                    "alternate between frames held for one refresh and "
                    "frames held for two."
                ),
                novice=(
                    "This player turns the picture quality up and accepts that "
                    "the game will run slowly. As long as the game stays above "
                    "the slowest rate the panel can manage, the screen simply "
                    "waits for each picture. A game that drifts between 50 and 60 "
                    "pictures a second then looks even. On a fixed 60 Hz screen "
                    "with V-SYNC it would not. Some pictures would stay up for "
                    "one redraw and some for two, turn and turn about."
                ),
                expert=(
                    "High settings, low frame rate. Above the panel minimum the "
                    "display waits for each frame, so 50 to 60 fps looks even "
                    "where fixed 60 Hz with V-SYNC alternates one-refresh and "
                    "two-refresh holds."
                ),
            ),
            L(
                standard=(
                    "Below the minimum the display cannot wait any longer "
                    "and scans the previous frame again. That keeps the "
                    "panel refreshed and usually goes unnoticed, but a scan "
                    "cannot be interrupted, so a new frame that arrives "
                    "during a repeat waits for it. In the twin's eight slow "
                    "frames that happens once, for 1.39 ms. Pulsar is off "
                    "here: by default it works from 90 frames a second."
                ),
                novice=(
                    "Below the panel's slowest rate, the screen cannot wait any "
                    "longer, so it draws the previous picture again. That keeps "
                    "the panel fresh and usually nobody notices. But a redraw "
                    "cannot be stopped once it has begun. If a new picture "
                    "arrives during a repeat, it has to wait for the repeat to "
                    "finish. Among the twin's eight slow pictures that happens "
                    "once, for 1.39 ms. Pulsar is off here, because by default it "
                    "works only from 90 pictures a second upward."
                ),
                expert=(
                    "Below the minimum the previous frame is rescanned. A scan "
                    "cannot be interrupted, so a frame arriving during a repeat "
                    "waits: once in the twin's eight slow frames, for 1.39 ms. "
                    "Pulsar is off below its 90 fps default."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="range", option_id="floor-48", qty=1,
                        rationale="The floor decides where waiting stops and repeating starts. 48 Hz is illustrative."),
            UseCaseItem(category_id="below", option_id="lfc", qty=1,
                        rationale="Repeat scans keep the panel refreshed when a frame is late."),
            UseCaseItem(category_id="below", option_id="forced-repeat", qty=1,
                        rationale="The first slow frame after fast ones has no history to guess from."),
            UseCaseItem(category_id="overdrive", option_id="variable-overdrive", qty=1,
                        rationale="Frame times vary widely here, which is where one overdrive setting fits worst."),
            UseCaseItem(category_id="source", option_id="uneven-frames", qty=1,
                        rationale="Heavy scenes make the slowest and least even frames."),
        ],
        outcomes=[
            Stat(label="Eight frames at 25 to 44 a second", value="13 repeat scans (the twin's rule, illustrative)"),
            Stat(label="Frames that met a repeat scan", value="1, waiting 1.39 ms"),
            Stat(label="Longest possible wait below the floor", value="One scan: 2.78 ms at 360 Hz"),
            Stat(label="Pulsar", value="Off below 90 frames a second by default (NVIDIA)"),
        ],
    ),
    UseCase(
        id="compatible-60-to-144",
        title="A G-SYNC Compatible monitor with a 60 to 144 Hz range",
        summary=(
            "Representative. The range NVIDIA gives as its own example of "
            "the minimum it will validate."
        ),
        narrative=[
            L(
                standard=(
                    "Most monitors that carry a G-SYNC badge are this kind: "
                    "a standard variable-refresh display with no NVIDIA "
                    "hardware in it, which NVIDIA has tested for artifacts "
                    "and for range. NVIDIA's example of an acceptable range "
                    "is 60 to 144 Hz, a ratio of 2.4 to 1. Inside that range "
                    "the idea is exactly the one in the trace: the display "
                    "waits for the GPU."
                ),
                novice=(
                    "Most monitors with a G-SYNC label are of this kind. They are "
                    "ordinary variable-refresh displays with no NVIDIA parts in "
                    "them, which NVIDIA has tested for picture faults and for "
                    "their range of rates. NVIDIA's own example of an acceptable "
                    "range is 60 to 144 redraws a second, a ratio of 2.4 to 1. "
                    "Within that range, the idea is exactly the one the trace "
                    "shows. The screen waits for the graphics processor."
                ),
                expert=(
                    "The common case: a standard VRR display without NVIDIA "
                    "hardware, validated for artifacts and range. NVIDIA's "
                    "example is 60 to 144 Hz, 2.4 to 1. In range, the display "
                    "waits for the GPU."
                ),
            ),
            L(
                standard=(
                    "The range is narrower than the trace's, so the edges "
                    "are closer. A frame slower than 60 a second has to be "
                    "shown twice, and 2.4 to 1 is wide enough that twice any "
                    "rate below 60 still fits under 144. A frame faster than "
                    "144 a second meets the ceiling. The twin's engine takes "
                    "the scan time and the hold time as parameters, and its "
                    "tests run this range as well as the 48 to 360 Hz one."
                ),
                novice=(
                    "This range is narrower than the one in the trace, so a game "
                    "reaches its edges sooner. A picture that comes more slowly "
                    "than 60 a second has to be shown twice. A ratio of 2.4 to 1 "
                    "is wide enough that double any rate below 60 is still under "
                    "144. A picture that comes faster than 144 a second runs into "
                    "the upper limit. The twin's engine can be given any drawing "
                    "time and any holding time, and its tests run this range as "
                    "well as the 48 to 360 one."
                ),
                expert=(
                    "Narrower range, closer edges. Below 60 fps each frame is "
                    "shown twice, and 2.4 to 1 keeps twice any sub-60 rate under "
                    "144. Above 144 the ceiling applies. Scan and hold times are "
                    "engine parameters, and the tests run this range too."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="forms", option_id="gsync-compatible", qty=1,
                        rationale="Validated by NVIDIA, built on the standard, no NVIDIA processor."),
            UseCaseItem(category_id="range", option_id="ratio-2-4", qty=1,
                        rationale="60 to 144 Hz is NVIDIA's own example of the minimum ratio."),
            UseCaseItem(category_id="below", option_id="lfc", qty=1,
                        rationale="Below 60 a second each frame is scanned twice, which still fits under 144 Hz."),
            UseCaseItem(category_id="above", option_id="vsync-on-above", qty=1,
                        rationale="Above 144 a second the frame waits for the scan to end."),
            UseCaseItem(category_id="link", option_id="displayport", qty=1,
                        rationale="The link the variable-refresh standard is defined on."),
        ],
        outcomes=[
            Stat(label="Range", value="60 to 144 Hz, 2.4 to 1 (NVIDIA's example)"),
            Stat(label="Frames inside the range", value="0 torn, 0 ms waited"),
            Stat(label="First validation round, 2019", value="28 of 503 monitors passed; 273 failed on range (NVIDIA)"),
            Stat(label="NVIDIA hardware in the monitor", value="None"),
        ],
    ),
]
