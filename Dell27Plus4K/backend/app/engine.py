"""Pure link engine for the Dell 27 Plus 4K Monitor (S2725QS).

``simulate()`` is one laptop asking this monitor for 3840 x 2160 at 120 Hz with
10 bits per colour, first on DisplayPort and then on HDMI. No FastAPI, no IO,
no timers, no randomness; the frontend owns the playback clock.

A step authors only what is asked and what is delivered as a *mode*; the
stream rates, shares and lit regions are computed with ``linkfit``. The two
timings used are the guide's 533.25 MHz for 60 Hz on DisplayPort and, because
the guide lists no 120 Hz DisplayPort mode, an estimated CVT reduced-blanking
timing for 120 Hz. Timings of each step and the waking draw are illustrative.
"""

from __future__ import annotations

from . import linkfit
from .catalog import FACTS
from .leveling import L
from .models import FrlRow, LinkState, ModeRow

WIDTH = int(FACTS["width_px"].value)
HEIGHT = int(FACTS["height_px"].value)
MAX_HZ = int(FACTS["max_hz"].value)

DP_4K60_CLOCK_MHZ = float(FACTS["dp_4k60_clock_mhz"].value)
HDMI_4K120_CLOCK_MHZ = float(FACTS["hdmi_4k120_clock_mhz"].value)
#: Estimated: CVT-RB2, about 1,075.8 MHz.
DP_4K120_CLOCK_MHZ = linkfit.pixel_clock_mhz(WIDTH, HEIGHT, 120, "cvt_rb2")
#: Dell's guide for the sibling U3225QE lists this 120 Hz clock. It is not a
#: figure for this monitor; it is shown as what would change the answer.
SIBLING_4K120_CLOCK_MHZ = 1097.75

#: Neither the guide pages read nor the store page states Display Stream
#: Compression for this monitor, so no step uses it.
DSC_STATED = False

OPERATING_W = float(FACTS["operating_watts"].value)
MAX_W = float(FACTS["max_watts"].value)
STANDBY_W = float(FACTS["standby_watts"].value)
#: Electronics awake, panel dark. Illustrative.
WAKING_W = 6.0

_WAKE = ["psu", "controller"]
_DP = ["laptop", "gpu-link", "cable-dp", "dp-in"]
_HDMI = ["laptop", "gpu-link", "cable-hdmi", "hdmi-1"]
_PICTURE = ["scaler", "panel", "backlight"]


def clock_for(hz: int, input_: str) -> float:
    """The pixel clock the trace uses for a refresh rate on an input, MHz."""
    if input_ == "hdmi":
        return HDMI_4K120_CLOCK_MHZ if hz == 120 else HDMI_4K120_CLOCK_MHZ / 2
    return DP_4K60_CLOCK_MHZ if hz == 60 else DP_4K120_CLOCK_MHZ


def _row(mid: str, label: str, hz: int, bits: int, chroma: str, timing: str,
         clock: float | None = None) -> ModeRow:
    clock = clock if clock is not None else linkfit.pixel_clock_mhz(WIDTH, HEIGHT, hz, timing)
    gbps = linkfit.stream_gbps(clock, bits, chroma)
    return ModeRow(
        id=mid,
        label=label,
        active_gbps=round(linkfit.stream_gbps(linkfit.pixel_clock_mhz(WIDTH, HEIGHT, hz, "active"), bits, chroma), 2),
        gbps=round(gbps, 2),
        share_of_dp14=round(linkfit.share(gbps, linkfit.DP14_HBR3_GBPS), 3),
        fits=gbps <= linkfit.DP14_HBR3_GBPS,
        timing=timing,
    )


def mode_table() -> list[ModeRow]:
    """DCI-227's five rows, on the estimated reduced-blanking timing."""
    return [
        _row("60-8", "4K 60 Hz, 8 bits", 60, 8, "rgb", "cvt_rb2"),
        _row("60-10", "4K 60 Hz, 10 bits", 60, 10, "rgb", "cvt_rb2"),
        _row("120-8", "4K 120 Hz, 8 bits", 120, 8, "rgb", "cvt_rb2"),
        _row("120-10", "4K 120 Hz, 10 bits", 120, 10, "rgb", "cvt_rb2"),
        _row("120-10-422", "4K 120 Hz, 10 bits, 4:2:2", 120, 10, "422", "cvt_rb2"),
    ]


def timing_table() -> list[ModeRow]:
    """120 Hz at 8 bits under three pixel clocks: the answer depends on a
    timing Dell does not publish for DisplayPort."""
    return [
        _row("rb2", "8 bits, estimated reduced blanking (1,075.8 MHz)", 120, 8, "rgb", "cvt_rb2"),
        _row("sibling", "8 bits, the U3225QE guide's clock (1,097.75 MHz)", 120, 8, "rgb",
             "another model's", SIBLING_4K120_CLOCK_MHZ),
        _row("cta", "8 bits, the CTA-861 clock (1,188 MHz)", 120, 8, "rgb", "cta861"),
    ]


def max_clock_8bit_mhz() -> float:
    """The highest pixel clock at which 8-bit RGB still fits HBR3."""
    return round(linkfit.DP14_HBR3_GBPS * 1000 / linkfit.bits_per_pixel(8), 1)


def frl_table() -> list[FrlRow]:
    """The HDMI 120 Hz mode against each FRL rate, by pixel clock x bits. FRL
    does not send blanking as it stands, so this arithmetic is conservative;
    no row establishes what this monitor trains to."""
    rows = []
    for lanes, rate in linkfit.FRL_RATES:
        payload = linkfit.link_gbps("hdmi21", (lanes, rate))
        rows.append(
            FrlRow(
                label=f"{lanes} lanes x {rate} Gb/s",
                payload_gbps=round(payload, 2),
                fits_8=linkfit.stream_gbps(HDMI_4K120_CLOCK_MHZ, 8) <= payload,
                fits_10=linkfit.stream_gbps(HDMI_4K120_CLOCK_MHZ, 10) <= payload,
            )
        )
    return rows


def _steps() -> list[dict]:
    return [
        dict(
            phase="unplugged", label="Monitor on mains, no computer",
            description=L(
                standard=(
                    "The monitor is in standby, drawing 0.4 W (Dell's store "
                    "page; the user's guide says 0.3 W). Its panel can show "
                    "3840 x 2160 at 120 Hz, but no cable is connected, so "
                    "nothing is being asked of it yet."
                ),
                novice=(
                    "The screen is plugged into the wall and asleep, using less "
                    "than half a watt. It is able to show a very sharp picture, "
                    "3,840 dots by 2,160, redrawn 120 times a second. Whether "
                    "you get that depends on what comes down the cable, and "
                    "there is no cable yet."
                ),
                expert="Standby 0.4 W (store page; guide 0.3 W). No source.",
            ),
            input="none", hz=0, bits=0, got_hz=0, got_bits=0, link=False,
            watts=STANDBY_W, duration=1000, cost=1, lit=["psu"],
        ),
        dict(
            phase="hotplug", label="A laptop plugs in by DisplayPort",
            description=L(
                standard=(
                    "The DisplayPort cable goes in and the monitor signals "
                    "hot-plug. Its electronics wake; the panel is still dark."
                ),
                novice=(
                    "A laptop is connected with a DisplayPort cable. The screen "
                    "notices something has been plugged in and wakes up. The "
                    "picture has not started."
                ),
                expert="HPD asserted on DP.",
            ),
            input="displayport", hz=0, bits=0, got_hz=0, got_bits=0, link=False,
            watts=WAKING_W, duration=200, cost=1, lit=_WAKE + _DP,
        ),
        dict(
            phase="edid", label="The laptop reads what the monitor offers",
            description=L(
                standard=(
                    "The laptop reads the monitor's EDID, its list of modes: "
                    "up to 3840 x 2160 at 120 Hz. Dell's user's guide lists the "
                    "60 Hz DisplayPort timing, 533.25 MHz, and no 120 Hz one, "
                    "so this twin estimates the 120 Hz timing."
                ),
                novice=(
                    "The laptop asks the screen what it can do and reads the "
                    "answer, a small list stored in the screen. The list goes "
                    "up to the full sharpness at 120 pictures a second. Dell's "
                    "guide gives the exact timing for 60 a second on this "
                    "socket but not for 120, so for 120 this page uses a "
                    "worked estimate and says so."
                ),
                expert="EDID: max 4K120. DP preset list has 4K60 533.25 MHz only; 120 Hz timing estimated (CVT-RB2).",
            ),
            input="displayport", hz=0, bits=0, got_hz=0, got_bits=0, link=False,
            watts=WAKING_W, duration=300, cost=2, lit=_WAKE + _DP,
        ),
        dict(
            phase="train", label="The link trains at HBR3: 25.92 Gb/s",
            description=L(
                standard=(
                    "Laptop and monitor train four DisplayPort lanes at 8.1 "
                    "Gb/s each, the fastest rate of DisplayPort 1.4. After its "
                    "coding the cable carries 25.92 Gb/s of picture. Every mode "
                    "from here has to fit inside that number."
                ),
                novice=(
                    "The two ends test the cable and settle on the fastest "
                    "speed DisplayPort 1.4 has. That leaves 25.92 gigabits "
                    "every second for the picture. This is the size of the "
                    "pipe, and nothing the screen can do makes it bigger."
                ),
                expert="4 x 8.1 Gb/s, 8b/10b: 25.92 Gb/s payload.",
            ),
            input="displayport", hz=0, bits=0, got_hz=0, got_bits=0, link=True,
            watts=WAKING_W, duration=500, cost=2, lit=_WAKE + _DP,
        ),
        dict(
            phase="request", label="The laptop asks for 4K, 120 Hz, 10 bits",
            description=L(
                standard=(
                    "The laptop wants both headline figures at once: 120 Hz, "
                    "and the 10 bits per colour behind 1.07 billion colours. "
                    "That stream is 32.27 Gb/s with reduced blanking "
                    "(estimated timing), and 29.86 even counting visible pixels "
                    "alone."
                ),
                novice=(
                    "The laptop asks for everything on the box together: 120 "
                    "pictures a second, and the fine colour that gives 1.07 "
                    "billion shades. That would need about 32 gigabits every "
                    "second. Even if the pauses between pictures cost nothing, "
                    "it would still need nearly 30."
                ),
                expert="4K120 RGB 10 bpc: 32.27 Gb/s (CVT-RB2 est.), 29.86 active.",
            ),
            input="displayport", hz=120, bits=10, got_hz=0, got_bits=0, link=True,
            watts=WAKING_W, duration=200, cost=2, lit=_WAKE + _DP,
        ),
        dict(
            phase="refuse", label="It does not fit: 124.5% of the link",
            description=L(
                standard=(
                    "32.27 Gb/s is 124.5% of 25.92, so this mode cannot be "
                    "sent. Display Stream Compression could close the gap, but "
                    "neither the user's guide pages read nor Dell's page says "
                    "this monitor accepts it, so the twin does not assume it."
                ),
                novice=(
                    "The request is about a quarter bigger than the pipe, so it "
                    "cannot be sent. There is a way of squeezing a picture that "
                    "would help, called Display Stream Compression, but Dell "
                    "does not say this screen can unpack it. This page does not "
                    "pretend that it can."
                ),
                expert="124.5% of HBR3. DSC not stated; not assumed.",
            ),
            input="displayport", hz=120, bits=10, got_hz=0, got_bits=0, link=True,
            watts=WAKING_W, duration=100, cost=3, lit=_WAKE + _DP,
        ),
        dict(
            phase="eight_bit", label="Fallback: 120 Hz at 8 bits, with 0.4% to spare",
            description=L(
                standard=(
                    "The laptop drops to 8 bits per colour and keeps 120 Hz: "
                    "25.82 Gb/s, 99.6% of the link. The picture appears. The "
                    "margin is 0.10 Gb/s and rests on the estimated timing: a "
                    "120 Hz pixel clock above 1,080 MHz would not fit."
                ),
                novice=(
                    "The laptop gives up some colour fineness and keeps the 120 "
                    "pictures a second. Now it needs 25.82 of the 25.92 "
                    "gigabits, which only just fits, and the screen lights up. "
                    "Because the fit is so tight, it depends on a timing detail "
                    "Dell does not publish for this socket."
                ),
                expert="8 bpc 120 Hz: 25.82/25.92, 99.6%. Fits only if the 120 Hz clock is <= 1,080 MHz.",
            ),
            input="displayport", hz=120, bits=10, got_hz=120, got_bits=8, link=True,
            watts=OPERATING_W, duration=1500, cost=5, lit=_WAKE + _DP + _PICTURE + ["speaker-l", "speaker-r"],
        ),
        dict(
            phase="sixty_hz", label="Or 10 bits at 60 Hz: 62% of the link",
            description=L(
                standard=(
                    "The reader wants the depth for a photo, so picks 60 Hz. "
                    "With the guide's 533.25 MHz timing, 10 bits needs 16.00 "
                    "Gb/s, 62% of the link. The laptop now sends 10 bits per "
                    "colour. Whether the panel shows them natively or by "
                    "dithering is not published."
                ),
                novice=(
                    "If fine colour matters more than smooth motion, for "
                    "example when editing a photo, you choose 60 pictures a "
                    "second. Then the fine colour fits easily, using about 16 "
                    "gigabits a second. The laptop is now sending it. Dell does "
                    "not say whether the screen itself shows every one of those "
                    "shades or blends between nearer ones."
                ),
                expert="4K60 10 bpc at 533.25 MHz: 16.00 Gb/s, 62%. Panel native/FRC unpublished.",
            ),
            input="displayport", hz=60, bits=10, got_hz=60, got_bits=10, link=True,
            watts=OPERATING_W, duration=1500, cost=3, lit=_WAKE + _DP + _PICTURE + ["speaker-l", "speaker-r"],
        ),
        dict(
            phase="hdmi_plug", label="The same laptop, now by HDMI",
            description=L(
                standard=(
                    "The reader moves to HDMI and asks for 120 Hz and 10 bits "
                    "again. Dell's guide lists a 120 Hz HDMI mode at 1,188 MHz, "
                    "a fuller raster than the DisplayPort estimate: by pixel "
                    "clock times bits, 28.51 Gb/s at 8 bits and 35.64 at 10."
                ),
                novice=(
                    "Now the laptop is connected with an HDMI cable instead, "
                    "and asks for everything again. For this socket Dell's "
                    "guide does give the 120-a-second timing. Counting it "
                    "simply, the fine colour would need 35.64 gigabits every "
                    "second."
                ),
                expert="HDMI 4K120 1,188 MHz (guide): 28.51 / 35.64 Gb/s at 8 / 10 bpc.",
            ),
            input="hdmi", hz=120, bits=10, got_hz=0, got_bits=0, link=False,
            watts=WAKING_W, duration=800, cost=2, lit=_WAKE + _HDMI,
        ),
        dict(
            phase="hdmi_rate", label="120 Hz arrives; the depth depends on a rate Dell does not give",
            description=L(
                standard=(
                    "The 120 Hz picture appears. HDMI 2.1's Fixed Rate Link "
                    "runs at up to 48 Gb/s, 42.67 of payload, which would carry "
                    "10 bits. A monitor may train to less, and neither the "
                    "guide nor the store page says which rate this one uses. So "
                    "the colour depth over HDMI is left open here."
                ),
                novice=(
                    "The picture appears, redrawn 120 times a second. HDMI 2.1 "
                    "comes in several speeds. At the fastest, the fine colour "
                    "fits with room to spare; at slower ones it may not. Dell "
                    "does not say which speed this screen uses, so this page "
                    "does not claim how fine the colour is. Your computer's "
                    "display settings will show what it agreed."
                ),
                expert="FRL rate unpublished (4x12: 42.67 Gb/s would carry 10 bpc). Depth at 120 Hz not established.",
            ),
            input="hdmi", hz=120, bits=10, got_hz=120, got_bits=0, link=False,
            established=False,
            watts=OPERATING_W, duration=1500, cost=3, lit=_WAKE + _HDMI + _PICTURE + ["speaker-l", "speaker-r"],
        ),
    ]


def simulate() -> list[LinkState]:
    """The two connections as pure data."""
    states: list[LinkState] = []
    elapsed = 0
    for i, s in enumerate(_steps()):
        elapsed += s["duration"]
        payload = linkfit.DP14_HBR3_GBPS if s["link"] else 0.0
        needed = sent = 0.0
        if s["hz"]:
            needed = linkfit.stream_gbps(clock_for(s["hz"], s["input"]), s["bits"])
        if s["got_bits"]:
            sent = linkfit.stream_gbps(clock_for(s["got_hz"], s["input"]), s["got_bits"])
            needed = sent
        states.append(
            LinkState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=list(s["lit"]),
                input=s["input"],
                requested_refresh_hz=s["hz"],
                requested_bits=s["bits"],
                chroma="rgb",
                gbps_needed=round(needed, 2),
                link_gbps=payload,
                share_of_link=round(needed / payload, 3) if payload else 0.0,
                refresh_hz_delivered=s["got_hz"],
                colour_depth_bits_delivered=s["got_bits"],
                depth_established=s.get("established", True),
                gbps_delivered=round(sent, 2),
                wall_watts=s["watts"],
                elapsed_ms=elapsed,
                cycle_cost=s["cost"],
            )
        )
    return states
