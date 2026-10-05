"""Pure day engine for the Dell XPS 14 (2026).

``simulate()`` returns the deterministic trace of one laptop day on battery:
lid, boot, idle, a video call, a compile burst, streaming playback, and an
overnight Modern Standby. Same purity rule as every twin in this repo: no
FastAPI, no IO, no timers, no randomness — the frontend owns the playback
clock.

The arithmetic is genuine even though the watts are illustrative. Each step
is a stretch of time with a constant package and platform draw; the battery
ledger subtracts ``(package + platform) x duration`` from a 70 Wh pack (the
Dell figure), and the runtime shown at every step is the charge left
divided by the draw right now. ``tests/test_engine.py`` recomputes both.

The one idea is ``p_cores_awake``: zero in every light phase. The low-power
island (four LP E-cores off the ring bus) carries idle, the call and the
playback while the P-cores, E-cores, ring and L3 are power-gated; the big
cores wake for the boot and for the compile burst, and nowhere else. The
unique longest dwell is the PL2 burst: the honest cost of the day, where one
minute spends what a quarter of an hour of idle does.
"""

from __future__ import annotations

from .leveling import L
from .models import DayState

#: The pack, in watt-hours (Dell spec page: 70 Wh, 3-cell).
BATTERY_WH_FULL = 70.0

#: The twin's stated ceiling for package power in a light phase. Illustrative:
#: a stretch run by the island should keep the SoC package under this.
LIGHT_PACKAGE_CEILING_W = 5.0

#: Phases in which only light work runs. P-cores must be asleep in all of them.
LIGHT_PHASES = ("idle", "call", "settle", "standby")

#: Phases that are bursts: every cluster may be awake.
BURST_PHASES = ("boot", "burst")

PCORES = [f"pcore-{i}" for i in range(1, 5)]
ECLUSTERS = ["ecluster-a", "ecluster-b"]
FANS = ["fan-a", "fan-b"]
BIG_CORES = PCORES + ECLUSTERS + ["ring-l3"]


def _steps() -> list[dict]:
    """The day as a list of stretches, before the ledger is run over it."""
    return [
        dict(
            phase="lid",
            label="Lid opens — the embedded controller wakes the SoC",
            description=L(
                novice=(
                    "The lid lifts. A tiny always-on chip inside the laptop, "
                    "called the embedded controller, notices through a "
                    "magnet sensor and starts switching on the power supplies "
                    "to the main processor, one section at a time. Nothing "
                    "is computing yet. The battery is full: 70 watt-hours, "
                    "which means it could supply one watt for seventy hours, "
                    "or seventy watts for one hour. How long this day lasts "
                    "depends entirely on how many watts the laptop asks for, "
                    "and that depends on which of the processor's cores are "
                    "awake."
                ),
                plain=(
                    "The lid opens. The embedded controller (EC), a small "
                    "always-on microcontroller, sees the lid sensor and "
                    "starts bringing up the SoC's power rails. No core is "
                    "running yet. The pack is full at 70 Wh: one watt for "
                    "seventy hours, or seventy watts for one. Every number "
                    "that follows is a question of how many watts are drawn, "
                    "and that is a question of which cores are awake."
                ),
                standard=(
                    "The lid opens. The embedded controller (EC), the small "
                    "always-on microcontroller that watches the lid, "
                    "keyboard, battery and fans, sees the hinge sensor and "
                    "sequences the voltage regulators that feed the SoC's "
                    "separate power domains. No core runs yet. The 70 Wh "
                    "pack is full, and the whole day is spent against it: "
                    "runtime is watt-hours divided by watts, so the "
                    "question this twin follows is which clusters are "
                    "awake, because that decides the watts."
                ),
                technical=(
                    "Lid sensor to EC; EC sequences the SoC rails. No cores "
                    "executing. Pack at 70.0 Wh (Dell, 3-cell). Runtime = "
                    "Wh / W at every step; the draw is set by which power "
                    "domains are ungated."
                ),
                expert=(
                    "Lid; EC sequences rails. No cores. 70.0 Wh. Runtime = "
                    "Wh / W."
                ),
            ),
            active_regions=["ec", "battery"],
            p=0, e=0, lp=0, fg="none",
            package=0.6, platform=1.2, duration=3, cost=1,
        ),
        dict(
            phase="boot",
            label="Boot and sign-in — a short burst on every cluster",
            description=L(
                novice=(
                    "Starting up is hard work done in a hurry, so for these "
                    "twenty seconds everything wakes: the four big cores, "
                    "the eight middle cores, the four small ones, the "
                    "graphics section that draws the first picture, the "
                    "memory, the storage and both fans. The processor draws "
                    "about thirty watts here (an illustrative figure). At "
                    "that rate the full battery would last only about two "
                    "hours, which is why a laptop cannot live like this. "
                    "Boot is a burst, and bursts are allowed to be "
                    "expensive as long as they are short."
                ),
                plain=(
                    "Boot and sign-in are a burst: firmware, Windows and the "
                    "login all want to finish fast, so every cluster wakes. "
                    "P-cores, E-cores, the island, the ring and its L3, the "
                    "graphics tile for the first frame, memory, SSD, fans. "
                    "The package runs around 30 W here (illustrative), and "
                    "at that draw the pack would last about two hours. That "
                    "is fine for twenty seconds. A burst is allowed to be "
                    "expensive because it is short."
                ),
                standard=(
                    "Firmware, Windows and the sign-in are a burst of work "
                    "that should finish quickly, so every cluster wakes: "
                    "the four P-cores, both E-core clusters, the ring bus "
                    "and its L3, the low-power island, the Arc graphics tile "
                    "for the first frames, the memory, the SSD and both "
                    "fans. The package draws around 30 W (illustrative), and "
                    "the runtime figure shows what that would mean if it "
                    "lasted: about two hours on a full pack. It does not "
                    "last. This twin counts boot as a burst, alongside the "
                    "compile later on, because the P-cores really are awake "
                    "for it; the claim being tested is that they are asleep "
                    "for everything light, not that they never run."
                ),
                technical=(
                    "Boot + sign-in: all clusters ungated, ring and L3 on, "
                    "graphics tile up for first scan-out, fans spun. "
                    "Package ~30 W, system ~35 W (illustrative): runtime "
                    "at this draw ~2 h. Counted as a burst phase; the "
                    "tested claim is P-cores gated in light phases, not "
                    "never."
                ),
                expert=(
                    "Boot: all clusters, ~30 W pkg (illustr.), ~2 h at this "
                    "draw. A burst phase by definition."
                ),
            ),
            active_regions=[
                *PCORES, *ECLUSTERS, "ring-l3", "lp-island", "msc", "gpu-tile",
                "media", "pct", "lpddr5x", "panel", "ec", "battery", *FANS,
            ],
            p=4, e=8, lp=4, fg="p-cores",
            package=30.0, platform=5.0, duration=20, cost=2,
        ),
        dict(
            phase="idle",
            label="Desktop idle — the big cores sleep",
            description=L(
                novice=(
                    "Now the long, quiet part of the day begins. Reading a "
                    "page, a cursor blinking in a document, a clock ticking "
                    "in the corner: this is light work, and four small cores "
                    "in their own corner of the chip, the low-power island, "
                    "carry all of it. The big cores are not just idling; "
                    "their power is switched off completely, along with the "
                    "shared highway and cache they sit on. The island can "
                    "manage without that highway because it has its own "
                    "route to memory. The processor now draws less than one "
                    "watt, and the screen uses more than the chip does. At "
                    "this rate the battery would last about twenty hours."
                ),
                plain=(
                    "Idle desktop: reading, typing, a clock ticking. The "
                    "low-power island's four LP E-cores carry all of it, and "
                    "the P-cores and E-cores are power-gated, meaning their "
                    "supply is switched off, not merely slowed down. So are "
                    "the ring bus and the L3 they share, because the island "
                    "is not on the ring: it reaches memory through the "
                    "memory-side cache instead. Package power falls below "
                    "one watt, the panel now outdraws the processor, and "
                    "runtime at this rate is about twenty hours. P-cores "
                    "awake: zero."
                ),
                standard=(
                    "The long part of the day, and the twin's one idea. The "
                    "desktop is idle: a page being read, a cursor blinking. "
                    "Thread Director (Intel's hardware scheduler hint) "
                    "places new work on the low-power island first, and "
                    "this work never outgrows it, so the four LP E-cores "
                    "carry the whole desktop while the P-cores, the E-cores, "
                    "the ring bus and the 18 MB L3 are power-gated — their "
                    "rails switched off, drawing nothing. That is possible "
                    "only because the island is not on the ring; it reaches "
                    "memory through the memory-side cache. Package power "
                    "falls to about 0.7 W (illustrative), the panel and the "
                    "rest of the platform now outdraw the SoC, and runtime "
                    "at this draw is about twenty hours. P-cores awake: 0."
                ),
                technical=(
                    "Idle on the LP island (2 of 4 LP E active); P, E, ring "
                    "and L3 power-gated — possible because the island is "
                    "off the ring and reaches DRAM via the memory-side "
                    "cache. Package ~0.7 W, system ~3.2 W (illustrative); "
                    "platform > package. Runtime ~21 h at this draw. "
                    "pCoresAwake = 0, asserted."
                ),
                expert=(
                    "Idle on the island; P/E/ring/L3 gated. ~0.7 W pkg, "
                    "~3.2 W system (illustr.), ~21 h. pCoresAwake = 0."
                ),
            ),
            active_regions=["lp-island", "msc", "media", "lpddr5x", "panel", "battery"],
            p=0, e=0, lp=2, fg="lp-island",
            package=0.7, platform=2.5, duration=1800, cost=3,
        ),
        dict(
            phase="call",
            label="Video call — the island and the NPU carry it",
            description=L(
                novice=(
                    "A video call starts, and it lasts forty-five minutes. "
                    "It feels like heavy work, but it is mostly handled by "
                    "special-purpose parts of the chip. The camera picture "
                    "is cleaned up by an image processor, the video is "
                    "squeezed and unsqueezed by a video engine, and the "
                    "blurred background comes from the NPU, a small "
                    "section of the chip built for running AI models "
                    "cheaply. The four small cores just coordinate. The big "
                    "cores stay switched off for the whole call. Power "
                    "roughly doubles compared with idle, mostly because of "
                    "the camera, the Wi-Fi and the brighter screen, and the "
                    "battery would still last around ten hours at this rate."
                ),
                plain=(
                    "A 45-minute video call. Most of it is fixed-function "
                    "work: the image signal processor cleans up the webcam "
                    "feed, the media engine encodes and decodes the video, "
                    "and the NPU (neural processing unit, 50 TOPS) runs the "
                    "background blur and noise suppression. The four LP "
                    "E-cores coordinate; the P-cores and E-cores stay gated "
                    "the whole call. Package power rises to under 3 W and "
                    "the system to about 6 W with camera, Wi-Fi and screen "
                    "(illustrative), and runtime at this rate is about ten "
                    "hours. P-cores awake: still zero."
                ),
                standard=(
                    "A 45-minute video call, the heaviest thing a light day "
                    "does, and still island work. Most of it runs on "
                    "fixed-function blocks on the compute tile: the image "
                    "signal processor (ISP) turns the webcam's raw sensor "
                    "data into a picture, the media engine encodes the "
                    "outgoing stream and decodes the incoming ones, and "
                    "NPU 5 (50 TOPS INT8, per Intel) runs the background "
                    "blur, framing and noise suppression. All four LP "
                    "E-cores wake to coordinate; the P-cores, E-cores, ring "
                    "and L3 stay gated for the whole call, and so does the "
                    "graphics tile. Package power sits around 2.8 W and the "
                    "system around 6.4 W with camera, Wi-Fi and panel "
                    "(illustrative), comfortably under the twin's 5 W "
                    "light-phase package ceiling. Runtime at this draw: "
                    "about ten hours."
                ),
                technical=(
                    "Call on the island (4/4 LP E) + NPU effects + ISP + "
                    "media encode/decode; P/E/ring/L3 and the graphics tile "
                    "gated. Package ~2.8 W < 5 W ceiling; system ~6.4 W "
                    "(illustrative). Runtime ~10 h. pCoresAwake = 0."
                ),
                expert=(
                    "Call: LP island + NPU + ISP + media. ~2.8 W pkg, "
                    "~6.4 W system, ~10 h. pCoresAwake = 0."
                ),
            ),
            active_regions=[
                "lp-island", "msc", "npu", "media", "pct", "lpddr5x", "panel",
                "battery",
            ],
            p=0, e=0, lp=4, fg="lp-island",
            package=2.8, platform=3.6, duration=2700, cost=3,
        ),
        dict(
            phase="burst",
            label="Compile at PL2 — the P-cores wake",
            description=L(
                novice=(
                    "Now some genuinely hard work: building a large program "
                    "from its source code. This is more than the small "
                    "cores can handle, so the chip escalates: first the "
                    "eight middle cores wake, then the four big ones, along "
                    "with the shared highway and cache they need, and both "
                    "fans spin up. For roughly the first half minute the "
                    "chip is allowed to run above its long-term power limit, "
                    "about forty watts here (an illustrative figure). Look "
                    "at the battery estimate: at this rate the whole pack "
                    "would be gone in under an hour and a half. Each minute "
                    "of this spends about as much battery as a quarter of "
                    "an hour of idle. This is the expensive part of the day, "
                    "and it is why the big cores must not stay awake."
                ),
                plain=(
                    "A compile, which outgrows the island. Thread Director "
                    "escalates: the E-cores wake, then the P-cores, with the "
                    "ring and the L3 they need, and both fans spin up. For "
                    "the first stretch the chip runs at PL2, the short-term "
                    "power limit, around 40 W here (illustrative; Intel "
                    "rates the 358H up to 80 W, and a 14.6 mm chassis runs "
                    "lower). The runtime figure falls to under an hour and "
                    "a half: one minute here costs about what fourteen "
                    "minutes of idle cost. This is the day's expensive "
                    "stretch."
                ),
                standard=(
                    "The honest cost of the day. A compile outgrows the "
                    "island, so Thread Director escalates the work to the "
                    "E-cores and then the P-cores; the ring and the 18 MB "
                    "L3 wake with them, and both fans spin up. For its "
                    "first stretch the package runs at PL2, the short-term "
                    "power limit a chip may hold for tens of seconds: about "
                    "40 W here, an illustrative figure (Intel rates the X7 "
                    "358H at 25 W base and up to 80 W maximum turbo; how "
                    "far a 14.6 mm chassis goes toward that is Dell's "
                    "tuning). The runtime figure collapses to under an hour "
                    "and a half, and one minute of this spends what about "
                    "fourteen minutes of idle spend. That is exactly why "
                    "the big cores wake only for a burst: they finish the "
                    "work fast, and every minute they are not awake is "
                    "where the battery life comes from."
                ),
                technical=(
                    "Compile escalates LP → E → P (Thread Director); ring, "
                    "L3 and fans on. PL2 ~40 W package, ~45.5 W system "
                    "(illustrative; ARK: 25 W PBP, 80 W MTP). Runtime < 1.5 "
                    "h at this draw; one minute here ≈ 14 minutes of idle. "
                    "Max dwell: the day's honest cost."
                ),
                expert=(
                    "PL2 burst, P+E+ring+L3 up, ~40 W pkg (illustr.). "
                    "< 1.5 h at this draw; 1 min ≈ 14 min idle. Max dwell."
                ),
            ),
            active_regions=[
                *PCORES, *ECLUSTERS, "ring-l3", "lp-island", "msc", "lpddr5x",
                "panel", "ec", "battery", *FANS,
            ],
            p=4, e=8, lp=4, fg="p-cores",
            package=40.0, platform=5.5, duration=28, cost=5,
        ),
        dict(
            phase="burst",
            label="PL2 fades to base power — the compile finishes",
            description=L(
                novice=(
                    "After about half a minute the chip's short-term power "
                    "allowance runs out and it settles to its long-term "
                    "limit of twenty-five watts, which Intel calls base "
                    "power. The compile keeps going a bit more slowly, and "
                    "the fans keep spinning. A few minutes later the work "
                    "is done. The whole burst, just over three "
                    "minutes of hard work, took more battery than the first "
                    "half hour of idle did."
                ),
                plain=(
                    "After the PL2 window the package settles to PL1, the "
                    "sustained limit, set here at the 358H's 25 W base "
                    "power (Intel). The compile finishes a little slower "
                    "and the fans keep spinning. The whole burst lasts "
                    "just over three minutes and draws more energy "
                    "from the pack than the half hour of idle before it."
                ),
                standard=(
                    "The PL2 window closes and the package settles to PL1, "
                    "the sustained limit, set here at the 358H's 25 W "
                    "processor base power (Intel). The compile runs on at "
                    "that rate with the fans still spinning, and finishes. "
                    "Add up the two burst steps: just over three "
                    "minutes of work took more watt-hours out of the pack "
                    "than the entire half hour of idle did. That is the "
                    "ledger's lesson, and the reason the next step matters "
                    "as much as this one: how fast the big cores go back "
                    "to sleep."
                ),
                technical=(
                    "PL2 → PL1 at 25 W (ARK PBP). ~3.3 min of burst in "
                    "total, more Wh than the 30 min idle stretch. Fans on. "
                    "The ledger rewards returning to the island quickly."
                ),
                expert=(
                    "PL1 25 W. Burst total > 30 min idle in Wh. Race back "
                    "to the island."
                ),
            ),
            active_regions=[
                *PCORES, *ECLUSTERS, "ring-l3", "lp-island", "msc", "lpddr5x",
                "panel", "ec", "battery", *FANS,
            ],
            p=4, e=8, lp=4, fg="p-cores",
            package=25.0, platform=5.0, duration=170, cost=3,
        ),
        dict(
            phase="settle",
            label="Back to the island — streaming playback",
            description=L(
                novice=(
                    "The work is done, so the big cores switch off again "
                    "and the fans stop. The rest of the evening is a "
                    "streamed film. The video engine decodes it and the "
                    "display engine sends it to the screen, both special-"
                    "purpose parts that sip power, while two of the small "
                    "cores keep the stream flowing. At this rate the "
                    "battery would last about eighteen hours. Dell says "
                    "this laptop can stream Netflix for up to 27 hours; that "
                    "is Dell's own claim, measured on a model with a "
                    "different processor and a plain LCD screen, and "
                    "seventy watt-hours spread over 27 hours works out to "
                    "an average of about two and a half watts."
                ),
                plain=(
                    "The burst is over, so the P-cores, E-cores, ring and "
                    "L3 gate again and the fans stop. The evening is a "
                    "streamed film: the media engine decodes, the display "
                    "engine scans out, two LP E-cores keep the stream fed. "
                    "System draw is about 3.4 W (illustrative), about "
                    "eighteen hours at this rate. Dell claims up to 27 hours "
                    "of Netflix streaming, tested on a Core Ultra 7 355 "
                    "with the 2K LCD at 250 nits; 70 Wh over 27 hours "
                    "implies an average of about 2.6 W."
                ),
                standard=(
                    "The compile is done, and the big cores go back to "
                    "sleep: P-cores, E-cores, ring and L3 gated, fans "
                    "stopped. The evening is streaming playback, the "
                    "island's other native workload: the media engine "
                    "decodes the video, the display engine scans it out to "
                    "the panel, and two LP E-cores keep the network stream "
                    "flowing. The system draws about 3.4 W (illustrative), "
                    "about eighteen hours at this rate. Dell claims up to "
                    "27 hours of Netflix streaming, tested on a Core Ultra 7 "
                    "355 with the 2K LCD at 250 nits and wireless on; run "
                    "the same arithmetic backwards and 70 Wh over 27 hours "
                    "is an average of about 2.6 W, which is the regime this "
                    "step lives in."
                ),
                technical=(
                    "Back on the island: P/E/ring/L3 gated, fans off. "
                    "Playback via media decode + display engine, 2/4 LP E. "
                    "~1.0 W package, ~3.4 W system (illustrative), ~18 h. "
                    "Dell's claim, 27 h Netflix (355, 2K LCD, 250 nits), "
                    "implies ~2.6 W average."
                ),
                expert=(
                    "Island playback, ~3.4 W, ~18 h. Dell's 27 h claim "
                    "⇒ ~2.6 W avg (355, LCD)."
                ),
            ),
            active_regions=["lp-island", "msc", "media", "pct", "lpddr5x", "panel", "battery"],
            p=0, e=0, lp=2, fg="lp-island",
            package=1.0, platform=2.4, duration=1200, cost=2,
        ),
        dict(
            phase="standby",
            label="Lid closed — Modern Standby overnight",
            description=L(
                novice=(
                    "The lid closes for the night. The screen goes dark and "
                    "almost everything switches off, but not quite "
                    "everything: the Wi-Fi stays connected, and every so "
                    "often one small core on the island wakes for a moment "
                    "to fetch mail or updates, then sleeps again. Windows "
                    "calls this Modern Standby. The whole laptop now draws "
                    "a small fraction of a watt, so eight hours of it use "
                    "only a little of the battery. Look back over the day: "
                    "the big cores were awake for the start-up and the "
                    "compile, a few minutes in all, and asleep for "
                    "everything else."
                ),
                plain=(
                    "Lid shut: Modern Standby, the phone-like sleep where "
                    "Wi-Fi stays associated and one LP E-core wakes "
                    "occasionally to sync mail and updates. The panel is "
                    "off and the draw falls to about 0.15 W (illustrative), "
                    "so eight hours cost around one watt-hour. Over the "
                    "whole day the P-cores were awake for the boot and the "
                    "compile, a few minutes, and gated for everything else."
                ),
                standard=(
                    "The lid closes and the laptop enters Modern Standby, "
                    "Windows' phone-like sleep: the panel is off, the "
                    "platform controller keeps the Wi-Fi associated, and "
                    "one LP E-core wakes now and then to sync mail and "
                    "updates before the island drops back into its deepest "
                    "state. The system draws around 0.15 W (illustrative), "
                    "so eight hours cost about one watt-hour. Read the "
                    "counters back over the day: the P-cores were awake for "
                    "the boot and the compile, under four minutes in all, "
                    "and gated for everything else, which is most of the "
                    "reason the pack still holds most of its charge."
                ),
                technical=(
                    "Modern Standby: panel off, Wi-Fi associated on the "
                    "platform tile, 1 LP E for periodic sync. ~0.15 W "
                    "system (illustrative), ~1.2 Wh over 8 h. P-cores: "
                    "boot + burst only, < 4 min of the day."
                ),
                expert=(
                    "Modern Standby ~0.15 W (illustr.), ~1.2 Wh / 8 h. "
                    "P-cores awake < 4 min all day."
                ),
            ),
            active_regions=["lp-island", "pct", "lpddr5x", "ec", "battery"],
            p=0, e=0, lp=1, fg="none",
            package=0.05, platform=0.10, duration=28_800, cost=2,
        ),
    ]


def simulate() -> list[DayState]:
    """The laptop's day as pure data, with the battery ledger run over it."""
    states: list[DayState] = []
    remaining = BATTERY_WH_FULL
    elapsed = 0
    for i, s in enumerate(_steps()):
        system = s["package"] + s["platform"]
        remaining -= system * s["duration"] / 3600.0
        states.append(
            DayState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=s["active_regions"],
                p_cores_awake=s["p"],
                e_cores_awake=s["e"],
                lp_cores_awake=s["lp"],
                foreground_cluster=s["fg"],
                package_watts=s["package"],
                platform_watts=s["platform"],
                system_watts=round(system, 3),
                battery_wh_remaining=round(remaining, 3),
                hours_remaining=round(remaining / system, 2),
                elapsed_seconds=elapsed,
                duration_seconds=s["duration"],
                cycle_cost=s["cost"],
            )
        )
        elapsed += s["duration"]
    return states
