"""Pure link engine for the Alienware 25 320Hz Gaming Monitor (AW2525HM).

``simulate()`` is one PC asking this monitor for its 320 Hz, first over HDMI
and then over DisplayPort. No FastAPI, no IO, no timers, no randomness; the
frontend owns the playback clock.

A step authors only the port, what is asked and which timing is carried. The
pixel clock, the share of the port, the line time and the time to draw the top
half of the screen are computed by ``twinkit.displaytiming``.

**Every timing here is an estimate.** Dell's page gives the two refresh rates
(255 Hz on HDMI, 320 Hz on DisplayPort) and says the HDMI ports run in TMDS
mode; its timing tables are in a user's guide that could not be read. So the
twin uses VESA's reduced-blanking rule where a mode fits under it, and for
255 Hz on HDMI, which does not, the longest blank the port's 600 MHz ceiling
leaves. Durations of the steps and the waking draw are illustrative.
"""

from __future__ import annotations

from twinkit import displaytiming as dt
from twinkit.displaytiming import DP14_HBR3, HDMI_TMDS, Port, Timing

from .catalog import FACTS
from .leveling import L
from .models import Limits, LinkState, ModeRow

WIDTH = int(FACTS["width_px"].value)
HEIGHT = int(FACTS["height_px"].value)
HDMI_HZ = int(FACTS["hdmi_hz"].value)
DP_HZ = int(FACTS["dp_hz"].value)

STANDBY_W = float(FACTS["standby_watts"].value)
OPERATING_W = float(FACTS["operating_watts"].value)
MAX_W = float(FACTS["max_watts"].value)
#: Electronics awake, panel dark. Illustrative.
WAKING_W = 5.0

PORT_OF = {"hdmi": HDMI_TMDS, "displayport": DP14_HBR3}

RB = "reduced blanking"
TIGHT = "tightest fit"

#: The timings the trace and the table use.
RB_240 = dt.cvt_rb2(WIDTH, HEIGHT, 240)
RB_255 = dt.cvt_rb2(WIDTH, HEIGHT, HDMI_HZ)
RB_320 = dt.cvt_rb2(WIDTH, HEIGHT, DP_HZ)
_tight = dt.tightest_fit(HDMI_TMDS, WIDTH, HEIGHT, HDMI_HZ)
if _tight is None:  # pragma: no cover - the panel's own figures make this impossible
    raise ValueError("255 Hz does not fit TMDS at any blank")
TIGHT_255: Timing = _tight

_WAKE = ["psu", "edid"]
_HDMI = ["pc", "gpu-out", "cable-hdmi", "hdmi-1"]
_DP = ["pc", "gpu-out", "cable-dp", "dp-in"]
_PICTURE = ["scaler", "panel", "backlight"]


def ceiling_mhz(port: Port, bits: int) -> float:
    return dt.max_pixel_clock_hz(port, bits) / 1e6


def use_pct(port: Port, timing: Timing, bits: int) -> float:
    return 100 * dt.link_use(port, timing, bits)


def _mode(mid: str, label: str, port_id: str, timing: Timing, bits: int, basis: str) -> ModeRow:
    port = PORT_OF[port_id]
    return ModeRow(
        id=mid, label=label, port=port_id, refresh_hz=int(timing.refresh_hz), bits_per_colour=bits,
        v_total=timing.v_total, v_blank_lines=timing.v_blank,
        pixel_clock_mhz=round(timing.pixel_clock_hz / 1e6, 2),
        link_use_pct=round(use_pct(port, timing, bits), 3),
        fits=dt.fits(port, timing, bits),
        line_time_us=round(timing.line_time_s * 1e6, 3),
        mid_screen_ms=round(timing.mid_screen_s * 1e3, 3),
        basis=basis,
    )


def mode_table() -> list[ModeRow]:
    """DCI-337's five rows."""
    return [
        _mode("hdmi-240", "240 Hz on HDMI, standard blank", "hdmi", RB_240, 8, RB),
        _mode("hdmi-255-rb", "255 Hz on HDMI, standard blank", "hdmi", RB_255, 8, RB),
        _mode("hdmi-255", "255 Hz on HDMI, tightest fit", "hdmi", TIGHT_255, 8, TIGHT),
        _mode("dp-320-8", "320 Hz on DisplayPort, 8 bits", "displayport", RB_320, 8, RB),
        _mode("dp-320-10", "320 Hz on DisplayPort, 10 bits", "displayport", RB_320, 10, RB),
    ]


def limits() -> Limits:
    m240 = RB_240.mid_screen_s * 1e3
    return Limits(
        hdmi_ceiling_mhz=ceiling_mhz(HDMI_TMDS, 8),
        dp_payload_gbps=round(DP14_HBR3.payload_bps / 1e9, 2),
        hdmi_max_hz_reduced_blanking=dt.max_refresh_hz_rb2(HDMI_TMDS, WIDTH, HEIGHT, 8),
        dp_max_hz_8bit=dt.max_refresh_hz_rb2(DP14_HBR3, WIDTH, HEIGHT, 8),
        dp_max_hz_10bit=dt.max_refresh_hz_rb2(DP14_HBR3, WIDTH, HEIGHT, 10),
        hdmi_255_max_blank_lines=TIGHT_255.v_blank,
        hdmi_255_max_blank_ms=round(TIGHT_255.v_blank_s * 1e3, 3),
        hdmi_255_saves_ms=round(m240 - TIGHT_255.mid_screen_s * 1e3, 3),
        dp_320_saves_ms=round(m240 - RB_320.mid_screen_s * 1e3, 3),
    )


def _steps() -> list[dict]:
    return [
        dict(
            phase="standby", label="Monitor on mains, no computer",
            description=L(
                standard=(
                    "The monitor is in standby at 0.5 W (Dell). Dell lists the "
                    "panel at 320 Hz, and lists two different top rates by "
                    "port: 255 Hz on HDMI and 320 Hz on DisplayPort."
                ),
                novice=(
                    "The screen is plugged into the wall and asleep, using half "
                    "a watt. Dell says it can redraw its picture 320 times a "
                    "second. It also says that depends on the socket: 255 times "
                    "a second through HDMI, 320 through DisplayPort. This page "
                    "shows where that difference comes from."
                ),
                plain=(
                    "The screen is asleep, using half a watt. Dell lists 320 "
                    "redraws a second for it, but only through the DisplayPort "
                    "socket. Through HDMI it lists 255."
                ),
                technical=(
                    "Standby, 0.5 W (Dell). Listed 320 Hz; maximum preset "
                    "1920 x 1080 at 255 Hz on HDMI and at 320 Hz on "
                    "DisplayPort 1.4."
                ),
                expert="Standby 0.5 W. Presets: 255 Hz HDMI, 320 Hz DP.",
            ),
            input="none", watts=STANDBY_W, duration=1000, cost=1, lit=["psu"],
        ),
        dict(
            phase="hdmi_plug", label="A PC plugs in by HDMI",
            description=L(
                standard=(
                    "The HDMI cable goes in, the electronics wake and the PC "
                    "reads the monitor's list of modes. Dell says these ports "
                    "run in TMDS mode. TMDS carries at most a 600 MHz pixel "
                    "clock at 8 bits per colour."
                ),
                novice=(
                    "A PC is connected with an HDMI cable. The screen wakes and "
                    "tells the PC what it can show. Dell says these HDMI "
                    "sockets use the older of HDMI's two ways of sending a "
                    "picture, called TMDS. That way has a top speed: 600 "
                    "million dots a second down the cable."
                ),
                plain=(
                    "The PC is plugged in by HDMI and the screen wakes. Dell "
                    "says these sockets use HDMI's older signalling, TMDS, "
                    "which can send at most 600 million dots a second."
                ),
                technical=(
                    "HPD and EDID read on HDMI. Dell: TMDS mode. TMDS's "
                    "character rate tops out at 600 MHz (HDMI 2.0's 18 Gb/s), "
                    "which is the pixel clock at 8 bits per colour."
                ),
                expert="HDMI, TMDS: 600 MHz ceiling at 8 bpc.",
            ),
            input="hdmi", watts=WAKING_W, duration=400, cost=2, lit=_WAKE + _HDMI,
        ),
        dict(
            phase="hdmi_ask_320", label="320 Hz does not fit HDMI: 135.1% of the port",
            description=L(
                standard=(
                    "The PC asks for the panel's 320 Hz. With a standard "
                    "reduced blank that is 2,000 pixel periods a line, 1,267 "
                    "lines a frame, 320 frames a second: 810.88 MHz. The port "
                    "stops at 600. No picture. (Estimated timing.)"
                ),
                novice=(
                    "The PC asks for 320 redraws a second. Count the dots: "
                    "2,000 to a line with its short pause, 1,267 lines to a "
                    "redraw with its pause, 320 redraws a second. That is "
                    "about 811 million dots a second, and this socket carries "
                    "600 million. It cannot be sent, so nothing appears. The "
                    "pauses here are a standard estimate, not Dell's figures."
                ),
                plain=(
                    "The PC asks for 320 redraws a second. That needs about "
                    "811 million dots a second and the socket carries 600 "
                    "million, so it is refused. The count uses a standard "
                    "estimate of the pauses between lines and redraws."
                ),
                technical=(
                    "1920 x 1080 at 320 Hz, CVT reduced blanking v2: h total "
                    "2,000, v total 1,267, 810.88 MHz, 135.1% of the TMDS "
                    "ceiling. Refused."
                ),
                expert="320 Hz RB2: 810.88 MHz, 135.1% of TMDS.",
            ),
            input="hdmi", ask=(RB_320, 8), watts=WAKING_W, duration=200, cost=3, lit=_WAKE + _HDMI,
        ),
        dict(
            phase="hdmi_standard_blank", label="255 Hz with a standard blank does not fit either: 104.0%",
            description=L(
                standard=(
                    "Dell lists 255 Hz on HDMI. With the same standard blank, "
                    "255 Hz is 1,224 lines a frame and 624.24 MHz, still 4% "
                    "over. Under that rule the port runs out at 246 Hz. So "
                    "Dell's 255 Hz mode must use a shorter blank than the "
                    "rule's 460 microseconds."
                ),
                novice=(
                    "Dell says HDMI manages 255 redraws a second. With the "
                    "standard pause between redraws, 255 still needs about 624 "
                    "million dots a second, a little too many. With that pause "
                    "the socket would stop at 246. So the screen must be using "
                    "a shorter pause than the standard one. That is this "
                    "page's reasoning, not something Dell states."
                ),
                plain=(
                    "Dell lists 255 redraws a second on HDMI. With the "
                    "standard pause between redraws that needs 624 million "
                    "dots a second, 4% too many. The screen must use a shorter "
                    "pause. This is worked out here, not stated by Dell."
                ),
                technical=(
                    "255 Hz, CVT-RB v2: v total 1,224, 624.24 MHz, 104.0% of "
                    "TMDS. RB v2 fits TMDS only to 246 Hz (599.26 MHz; 247 Hz "
                    "is 602.19). Dell's 255 Hz implies a vertical blank "
                    "shorter than 460 us. An inference."
                ),
                expert="255 Hz RB2: 624.24 MHz, 104.0%. RB2 limit 246 Hz.",
            ),
            input="hdmi", ask=(RB_255, 8), watts=WAKING_W, duration=200, cost=3, lit=_WAKE + _HDMI,
        ),
        dict(
            phase="hdmi_255", label="HDMI carries 255 Hz with the pixel clock at the port's ceiling",
            description=L(
                standard=(
                    "At 255 Hz the port has room for 1,176 lines a frame at "
                    "most: 1,080 of picture and a blank of 96 lines, 0.320 ms. "
                    "That is 599.76 of 600 MHz. The picture appears, and its "
                    "top half is drawn in 1.801 ms. The port set the refresh "
                    "rate. (The twin's tightest fit, until Dell's timing is "
                    "read.)"
                ),
                novice=(
                    "Here is what fits. At 255 redraws a second, the socket "
                    "has room for 1,176 lines in each redraw: the 1,080 lines "
                    "of picture and a pause of at most 96 lines, a third of a "
                    "thousandth of a second. The cable is then full, at 599.76 "
                    "of its 600 million dots a second. The picture appears. "
                    "The socket, not the screen, decided the 255. The exact "
                    "pause Dell uses is not known to this page."
                ),
                plain=(
                    "At 255 redraws a second the socket has room for the 1,080 "
                    "picture lines and a pause of at most 96 lines. The cable "
                    "is full at 599.76 of 600 million dots a second, and the "
                    "picture appears. The socket set the 255."
                ),
                technical=(
                    "Tightest fit at 255 Hz: v total <= 1,176 (blank <= 96 "
                    "lines, 0.320 ms), 599.76 MHz, 99.96% of TMDS. Line time "
                    "3.335 us, mid-screen 1.801 ms. Not Dell's published "
                    "timing."
                ),
                expert="255 Hz, v total 1,176: 599.76 MHz, 99.96%. Mid-screen 1.801 ms.",
            ),
            input="hdmi", ask=(TIGHT_255, 8), got=(TIGHT_255, 8, TIGHT),
            watts=OPERATING_W, duration=1500, cost=5, lit=_WAKE + _HDMI + _PICTURE,
        ),
        dict(
            phase="dp_plug", label="The same PC, now by DisplayPort",
            description=L(
                standard=(
                    "The cable is swapped. DisplayPort 1.4 trains four lanes "
                    "at 8.1 Gb/s each and carries 25.92 Gb/s of picture after "
                    "its coding. At 8 bits per colour that is room for a "
                    "1,080 MHz pixel clock, 1.8 times HDMI's ceiling."
                ),
                novice=(
                    "The PC is now connected with the DisplayPort cable from "
                    "the box. The two ends settle on DisplayPort's fastest "
                    "speed, which leaves 25.92 gigabits a second for the "
                    "picture. That is room for 1,080 million dots a second, "
                    "nearly twice what the HDMI socket carried."
                ),
                plain=(
                    "The cable is changed to DisplayPort. At its fastest it "
                    "carries 25.92 gigabits of picture a second, room for "
                    "1,080 million dots a second against HDMI's 600 million."
                ),
                technical=(
                    "DP 1.4 link training: 4 x HBR3 (8.1 Gb/s), 8b/10b, 25.92 "
                    "Gb/s payload; 1,080 MHz of pixel clock at 24 bits a pixel."
                ),
                expert="4 x HBR3: 25.92 Gb/s, 1,080 MHz at 8 bpc.",
            ),
            input="displayport", watts=WAKING_W, duration=800, cost=2, lit=_WAKE + _DP,
        ),
        dict(
            phase="dp_320", label="DisplayPort carries 320 Hz in 75.1% of the link",
            description=L(
                standard=(
                    "The same 810.88 MHz request that HDMI refused is 19.46 "
                    "of 25.92 Gb/s here. The picture appears at 320 Hz. Each "
                    "line now takes 2.466 microseconds, so the top half of the "
                    "screen is drawn in 1.332 ms, against 1.801 ms on HDMI. "
                    "(Estimated timing.)"
                ),
                novice=(
                    "The PC asks for 320 redraws a second again. This cable "
                    "has room: the request uses about three quarters of it. "
                    "The picture appears at 320. Because lines now follow each "
                    "other faster, the top half of the screen is painted in "
                    "1.332 thousandths of a second. Over HDMI it took 1.801. "
                    "The cable chose the speed, and the speed decides how "
                    "quickly each picture is painted."
                ),
                plain=(
                    "The same request now fits, using about three quarters of "
                    "the cable. The picture appears at 320 redraws a second. "
                    "The top half of the screen is painted in 1.332 "
                    "thousandths of a second; over HDMI it took 1.801."
                ),
                technical=(
                    "320 Hz RB v2 at 8 bpc: 810.88 MHz, 19.46 Gb/s, 75.1% of "
                    "HBR3. Line time 2.466 us, mid-screen 1.332 ms, 0.469 ms "
                    "sooner than the HDMI mode."
                ),
                expert="320 Hz: 19.46/25.92 Gb/s, 75.1%. Mid-screen 1.332 ms.",
            ),
            input="displayport", ask=(RB_320, 8), got=(RB_320, 8, RB),
            watts=OPERATING_W, duration=1500, cost=4, lit=_WAKE + _DP + _PICTURE,
        ),
        dict(
            phase="dp_ten_bit", label="With 10 bits per colour: 93.9% of the link",
            description=L(
                standard=(
                    "The PC switches its output to 10 bits per colour. The "
                    "pixel clock is unchanged; each pixel is 30 bits instead "
                    "of 24, so the stream is 24.33 Gb/s, 93.9% of the link. "
                    "320 Hz needs no compression. Dell lists 16.7 million "
                    "colours, which is 8 bits, and does not say what the "
                    "monitor does with the extra two."
                ),
                novice=(
                    "The PC now describes each colour more finely, with 10 "
                    "bits where it used 8. The dots travel no faster, but each "
                    "one is a quarter bigger, so the cable is 93.9% full. It "
                    "still fits with nothing squeezed. Dell lists 16.7 million "
                    "colours for this screen, which is the 8-bit number, and "
                    "does not say how it treats the finer signal."
                ),
                plain=(
                    "With finer colour, 10 bits where it used 8, each dot is a "
                    "quarter bigger and the cable is 93.9% full. It still "
                    "fits. Dell lists 16.7 million colours, the 8-bit number, "
                    "and does not say how the screen treats a 10-bit signal."
                ),
                technical=(
                    "320 Hz at 10 bpc: 810.88 MHz x 30 = 24.33 Gb/s, 93.9% of "
                    "HBR3, no DSC. Under RB v2 the port runs out at 337 Hz at "
                    "10 bpc and 406 Hz at 8. Panel depth: 16.7 million colours "
                    "listed; handling of 10-bit input unpublished."
                ),
                expert="320 Hz 10 bpc: 24.33 Gb/s, 93.9%. No DSC needed.",
            ),
            input="displayport", ask=(RB_320, 10), got=(RB_320, 10, RB),
            watts=OPERATING_W, duration=1500, cost=3, lit=_WAKE + _DP + _PICTURE,
        ),
    ]


def simulate() -> list[LinkState]:
    """The two connections as pure data."""
    states: list[LinkState] = []
    elapsed = 0
    for i, s in enumerate(_steps()):
        elapsed += s["duration"]
        port = PORT_OF.get(s["input"])
        ask = s.get("ask")
        got = s.get("got")
        bits = (got or ask or (None, 8))[1]
        fields: dict = {}
        if ask:
            timing, ask_bits = ask
            fields.update(
                requested_refresh_hz=int(timing.refresh_hz),
                requested_bits=ask_bits,
                requested_clock_mhz=round(timing.pixel_clock_hz / 1e6, 2),
                requested_use_pct=round(use_pct(port, timing, ask_bits), 3),
            )
        if got:
            timing, got_bits, basis = got
            is_dp = port.kind == "dp"
            fields.update(
                refresh_hz_delivered=int(timing.refresh_hz),
                bits_per_colour=got_bits,
                pixel_clock_mhz=round(timing.pixel_clock_hz / 1e6, 2),
                link_use_pct=round(use_pct(port, timing, got_bits), 3),
                stream_gbps=round(dt.stream_bps(timing, got_bits) / 1e9, 2) if is_dp else 0.0,
                v_total=timing.v_total,
                v_blank_lines=timing.v_blank,
                v_blank_ms=round(timing.v_blank_s * 1e3, 3),
                line_time_us=round(timing.line_time_s * 1e6, 3),
                mid_screen_ms=round(timing.mid_screen_s * 1e3, 3),
                active_scan_ms=round(timing.active_scan_s * 1e3, 3),
                timing_basis=basis,
            )
        states.append(
            LinkState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=list(s["lit"]),
                input=s["input"],
                port_ceiling_mhz=round(ceiling_mhz(port, bits), 2) if port else 0.0,
                link_gbps=round(port.payload_bps / 1e9, 2) if port and port.kind == "dp" else 0.0,
                wall_watts=s["watts"],
                elapsed_ms=elapsed,
                cycle_cost=s["cost"],
                **{"requested_refresh_hz": 0, "requested_bits": 0, "requested_clock_mhz": 0.0,
                   "requested_use_pct": 0.0, "refresh_hz_delivered": 0, "bits_per_colour": 0,
                   "pixel_clock_mhz": 0.0, "link_use_pct": 0.0, "stream_gbps": 0.0, "v_total": 0,
                   "v_blank_lines": 0, "v_blank_ms": 0.0, "line_time_us": 0.0, "mid_screen_ms": 0.0,
                   "active_scan_ms": 0.0, **fields},
            )
        )
    return states
