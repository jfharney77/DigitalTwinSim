"""Pure engine for the Dell UltraSharp 49 Curved USB-C Hub Monitor (U4924DW).

``simulate()`` is one desk: a laptop with a DisplayPort 1.4 port, then an
older one with DisplayPort 1.2, each on one USB-C cable under both settings of
USB-C Prioritization, and last on two cables. No FastAPI, no IO, no timers, no
randomness; the frontend owns the playback clock.

A step authors only the laptop, the cabling, the setting and what is asked
for. What arrives is **looked up in Dell's guide** (its Video Bandwidth and
USB Speed Bandwidth tables, held in ``catalog.FACTS``); the lanes, their
capacity, the stream rates and shares, the network port's usable speed and the
count of things given up are computed with ``link``. The pixel clocks are the
guide's own (469.00 MHz at 60 Hz, 231.25 MHz at 30 Hz).

Estimates, and labelled so wherever they surface: the 0.3 Gb/s of practical
USB 2.0 throughput, the draw while the monitor is awake without a picture, and
the duration of every step.
"""

from __future__ import annotations

from . import link
from .catalog import DSC_STATED, FACTS
from .leveling import L
from .models import ClockRow, LinkState, SettingRow

WIDTH = int(FACTS["width_px"].value)
HEIGHT = int(FACTS["height_px"].value)
CLOCK_MHZ = {60: float(FACTS["clock_60_mhz"].value), 30: float(FACTS["clock_30_mhz"].value)}
#: Estimated: VESA CVT reduced blanking v2, about 462.1 MHz. DCI-362's figure;
#: the guide's 469.00 MHz replaces it everywhere but the comparison table.
CVT_RB2_CLOCK_MHZ = link.cvt_rb2(WIDTH, HEIGHT, 60)

ETHERNET_PORT_GBPS = float(FACTS["ethernet_gbps"].value)
PD_WATTS = int(FACTS["pd_watts"].value)
OPERATING_W = float(FACTS["operating_watts"].value)
STANDBY_W = float(FACTS["standby_watts"].value)
MAX_W = float(FACTS["max_watts"].value)
#: Electronics awake, panel dark. Illustrative.
WAKING_W = 8.0

#: The lane rate each laptop in the trace trains.
HOST_RATE = {"dp14": "HBR3", "dp12": "HBR2"}
HOST_LABEL = {"dp14": "DisplayPort 1.4 laptop (HBR3)", "dp12": "DisplayPort 1.2 laptop (HBR2)"}
SETTING_LABEL = {"high_data_speed": "High Data Speed", "high_resolution": "High Resolution"}
_SETTING_KEY = {"high_data_speed": "high_data", "high_resolution": "high_resolution"}

#: The three things the count is taken over, in the order they are named.
WANTED = ("60 Hz", "10-bit colour", "USB 3 hub")

_PAIRS = ["pair-1", "pair-2", "pair-3", "pair-4"]
_BASE = ["psu", "laptop", "usbc-out"]
_PICTURE = ["scaler", "panel", "backlight"]
_HUB = ["hub", "ethernet", "webcam"]


def guide_mode(host: str, cabling: str, setting: str) -> tuple[int, int]:
    """(refresh rate, bits per colour) Dell's guide lists for a cabling."""
    if cabling == "dp+data":
        return FACTS["dp_cable"].value
    return FACTS[f"usbc_{host}_{_SETTING_KEY[setting]}"].value


def given_up(refresh_hz: int, colour_bits: int, usb_mode: str) -> list[str]:
    """Which of 60 Hz, 10-bit colour and a USB 3 hub a desk is without."""
    out = []
    if refresh_hz < 60:
        out.append(WANTED[0])
    if colour_bits < 10:
        out.append(WANTED[1])
    if usb_mode != "usb3":
        out.append(WANTED[2])
    return out


def settings_table() -> list[SettingRow]:
    """Both settings on both laptops: what the guide lists, and the arithmetic
    at 60 Hz beside it."""
    rows = []
    for host in ("dp14", "dp12"):
        for r in link.prioritization_table(CLOCK_MHZ[60], ETHERNET_PORT_GBPS, HOST_RATE[host]):
            hz, bits = guide_mode(host, "usbc", r["setting"])
            listed = link.stream_gbps(CLOCK_MHZ[hz], 3 * bits)
            rows.append(SettingRow(
                id=f"{host}-{r['setting']}",
                host=host,
                host_label=HOST_LABEL[host],
                setting=r["setting"],
                setting_label=SETTING_LABEL[r["setting"]],
                dp_lanes=r["dp_lanes"],
                dp_gbps=r["dp_gbps"],
                guide_refresh_hz=hz,
                guide_bits=bits,
                guide_usb=str(FACTS[f"usb_{_SETTING_KEY[r['setting']]}"].value),
                share_8=round(r["share_8"], 3),
                share_10=round(r["share_10"], 3),
                fits_8=r["fits_8"],
                fits_10=r["fits_10"],
                share_listed=round(link.share(listed, r["dp_gbps"]), 3),
                ethernet_gbps=r["ethernet_gbps"],
                ethernet_is_estimate=r["usb"] == "usb2",
                cable_trade_offs=len(given_up(hz, bits, r["usb"])),
            ))
    return rows


def clock_table() -> list[ClockRow]:
    """The 60 Hz stream under the guide's pixel clock and under DCI-362's
    estimate. The conclusion is the same under both."""
    two = link.dp_capacity_gbps(2)
    four = link.dp_capacity_gbps(4)
    rows = []
    for cid, label, clock in (
        ("guide", "Dell's guide: 469.00 MHz", CLOCK_MHZ[60]),
        ("cvt_rb2", "Estimated reduced blanking: 462.1 MHz", CVT_RB2_CLOCK_MHZ),
    ):
        g8, g10 = link.stream_gbps(clock, 24), link.stream_gbps(clock, 30)
        rows.append(ClockRow(
            id=cid, label=label, clock_mhz=round(clock, 2),
            gbps_8=round(g8, 2), gbps_10=round(g10, 2),
            share_8_two_lanes=round(g8 / two, 3),
            share_10_two_lanes=round(g10 / two, 3),
            share_10_four_lanes=round(g10 / four, 3),
        ))
    return rows


def _steps() -> list[dict]:
    return [
        dict(
            phase="standby", label="Monitor on mains, nothing plugged in",
            description=L(
                standard=(
                    "The monitor is in standby at 0.3 W (Dell). A webcam and a network cable are "
                    "already in its hub. Its USB-C port can take picture, data and charging on one "
                    "cable, and no computer is connected yet."
                ),
                novice=(
                    "The screen is plugged into the wall and asleep, using about a third of a watt. "
                    "A webcam and a network cable are plugged into the back of the screen, waiting. "
                    "One socket on the screen can take a single cable from a laptop that carries "
                    "the picture, the webcam and network, and the charging all together. No laptop "
                    "is connected yet."
                ),
                plain=(
                    "The screen is asleep and uses 0.3 watts. A webcam and a network cable are "
                    "plugged into it. One of its sockets takes a single cable from a laptop for "
                    "picture, data and charging. Nothing is connected to that socket yet."
                ),
                technical=(
                    "Standby, 0.3 W (Dell). Webcam and 2.5GbE cable on the hub. The USB-C upstream "
                    "port offers DisplayPort 1.4 Alt Mode, USB data and 90 W; no host attached."
                ),
                expert="Standby 0.3 W. Hub populated, no host.",
            ),
            host="none", cabling="none", setting="none", ask=(0, 0),
            watts=STANDBY_W, duration=1000, cost=1, lit=["psu"],
        ),
        dict(
            phase="plug", label="A DisplayPort 1.4 laptop plugs in one USB-C cable",
            description=L(
                standard=(
                    "One USB-C cable goes in. The monitor offers the laptop up to 90 W (Dell), and "
                    "the two agree to carry DisplayPort over the cable. The cable has four fast "
                    "pairs of wires and one slower pair that only ever carries USB 2.0. How the "
                    "four are shared is the setting called USB-C Prioritization."
                ),
                novice=(
                    "A laptop is connected with one cable. The screen starts charging the laptop, "
                    "with up to 90 watts. Inside the cable are four fast lines and one slow line. "
                    "The slow line can only carry slow data. The four fast lines can carry the "
                    "picture or fast data, and a setting in the screen's menu, called USB-C "
                    "Prioritization, decides how many go to each. The picture has not started."
                ),
                plain=(
                    "One cable connects the laptop. The screen offers it up to 90 watts of charge. "
                    "The cable has four fast pairs of wires and one slow pair. A menu setting, "
                    "USB-C Prioritization, decides how the four fast pairs are split between the "
                    "picture and the data. There is no picture yet."
                ),
                technical=(
                    "USB-C attach: Power Delivery contract up to 90 W (Dell), DisplayPort Alt Mode "
                    "entered. Four SuperSpeed pairs plus the USB 2.0 pair; the Alt Mode pin "
                    "assignment, chosen by USB-C Prioritization, sets how many pairs are lanes."
                ),
                expert="PD up to 90 W, DP Alt Mode entered. Lane count pending.",
            ),
            host="dp14", cabling="usbc", setting="none", ask=(0, 0),
            watts=WAKING_W, duration=400, cost=2,
            lit=_BASE + ["usbc-in", "prioritization"],
        ),
        dict(
            phase="high_data", label="High Data Speed: two pairs carry the picture at 86.9% full",
            description=L(
                standard=(
                    "With USB-C Prioritization at High Data Speed, two pairs become DisplayPort "
                    "lanes and two carry USB 3.2. Two lanes at this laptop's rate hold 12.96 Gb/s. "
                    "5120 x 1440 at 60 Hz with 8 bits per colour needs 11.26 Gb/s by the guide's "
                    "469 MHz timing, so it fits. The hub runs at full speed and the network port "
                    "can use its 2.5 Gb/s. Dell's table lists 8 bits for this cable, not 10."
                ),
                novice=(
                    "The setting is on High Data Speed. Two of the four fast lines carry the "
                    "picture and the other two carry fast data. Two lines can carry 12.96 gigabits "
                    "every second on this laptop. The full picture, redrawn 60 times a second with "
                    "ordinary colour, needs 11.26, so it fits with a little room. The webcam and "
                    "the network socket get their full speed. The colour is the ordinary kind, "
                    "about 16.7 million shades, which is what Dell's guide lists for this cable."
                ),
                plain=(
                    "On High Data Speed, two fast pairs carry the picture and two carry USB 3.2 "
                    "data. Two pairs hold 12.96 gigabits a second on this laptop, and the picture "
                    "at 60 pictures a second with 8-bit colour needs 11.26. It fits. The network "
                    "socket runs at its full 2.5 gigabits a second. Dell's guide lists 8-bit "
                    "colour on this cable, not the finer 10-bit."
                ),
                technical=(
                    "High Data Speed: 2 lanes HBR3 (12.96 Gb/s after 8b/10b) plus USB 3.2 Gen2 on "
                    "the other two pairs. 5120 x 1440 at 60 Hz, 8 bpc, 469.00 MHz: 11.26 Gb/s, "
                    "86.9%. 2.5GbE unconstrained. Guide lists 8 bits on USB-C under either setting."
                ),
                expert="2 x HBR3: 11.26 of 12.96 Gb/s, 86.9%. USB 3.2 Gen2. 8 bpc (guide).",
            ),
            host="dp14", cabling="usbc", setting="high_data_speed", ask=(60, 8),
            watts=OPERATING_W, duration=1500, cost=4,
            lit=_BASE + _PAIRS + ["usb2-pair", "usbc-in", "prioritization"] + _PICTURE + _HUB,
        ),
        dict(
            phase="ten_bit_ask", label="The laptop asks for 10-bit colour: 108.6% of two lanes",
            description=L(
                standard=(
                    "The box says 1.07 billion colours, which is 10 bits per colour. At 60 Hz that "
                    "stream is 14.07 Gb/s, 108.6% of the two lanes, so it cannot be sent. The "
                    "picture stays at 8 bits. Neither Dell's page nor its guide mentions "
                    "compression for this monitor, so none is assumed."
                ),
                novice=(
                    "The box promises 1.07 billion colours. To send that many, the laptop has to "
                    "describe every dot more finely, and the picture grows to 14.07 gigabits a "
                    "second. The two lines hold only 12.96. It is about a twelfth too big, so it "
                    "is not sent, and the picture stays as it was. Some screens can squeeze a "
                    "picture to make it fit. Dell does not say this one can, so this page does "
                    "not pretend it does."
                ),
                plain=(
                    "1.07 billion colours means 10-bit colour. That picture needs 14.07 gigabits a "
                    "second and two pairs hold 12.96, so it does not fit and the colour stays at "
                    "8 bits. Dell mentions no compression for this screen, and none is assumed."
                ),
                technical=(
                    "10 bpc at 60 Hz: 14.07 Gb/s against 12.96, 108.6%. Not sent; 8 bpc stays. "
                    "DSC appears in neither the product page nor the guide and is not assumed."
                ),
                expert="10 bpc: 14.07 Gb/s, 108.6% of 2 x HBR3. DSC unstated.",
            ),
            host="dp14", cabling="usbc", setting="high_data_speed", ask=(60, 10),
            watts=OPERATING_W, duration=600, cost=3,
            lit=_BASE + _PAIRS + ["usb2-pair", "usbc-in", "prioritization"] + _PICTURE + _HUB,
        ),
        dict(
            phase="high_resolution",
            label="High Resolution: all four pairs carry picture, and the hub drops to USB 2.0",
            description=L(
                standard=(
                    "The setting is changed to High Resolution. All four pairs are DisplayPort "
                    "lanes now, 25.92 Gb/s, and the hub is left the USB 2.0 pair. The network port "
                    "falls to about 0.3 Gb/s (an estimate of what USB 2.0 carries), 12% of its "
                    "rating. By arithmetic 10 bits would fit, at 54.3% of four lanes, but Dell's "
                    "table still lists 8 bits for USB-C. On this laptop the change buys nothing "
                    "the guide lists, and it costs the hub."
                ),
                novice=(
                    "The setting is switched to High Resolution. Now all four fast lines carry the "
                    "picture, and the webcam and network socket are left with the one slow line. "
                    "The network socket drops to roughly 0.3 gigabits a second, about an eighth of "
                    "what it can do. That figure is this page's estimate, not Dell's. The sums say "
                    "the finer colour would now fit easily. Dell's guide, though, still lists the "
                    "ordinary colour for this cable. So on this laptop the switch gains nothing "
                    "the guide promises, and the things plugged into the screen get slower."
                ),
                plain=(
                    "On High Resolution all four fast pairs carry the picture, 25.92 gigabits a "
                    "second, and the hub drops to USB 2.0. The network socket falls to about 0.3 "
                    "gigabits a second, which is an estimate. The sums say 10-bit colour would "
                    "fit, but Dell's guide still lists 8-bit on this cable. On this laptop the "
                    "change slows the hub and the guide lists nothing gained."
                ),
                technical=(
                    "High Resolution: 4 lanes HBR3, 25.92 Gb/s; hub on the USB 2.0 pair. 2.5GbE "
                    "limited to about 0.3 Gb/s (estimate of practical USB 2.0 bulk throughput). "
                    "10 bpc would take 54.3% of the lanes; the guide's table lists 8 bits for "
                    "USB-C regardless. No listed gain on an HBR3 host."
                ),
                expert="4 x HBR3: 43.4% at 8 bpc. Hub USB 2.0, GbE about 0.3 Gb/s (est.). Guide: 8 bpc.",
            ),
            host="dp14", cabling="usbc", setting="high_resolution", ask=(60, 10),
            watts=OPERATING_W, duration=1500, cost=5,
            lit=_BASE + _PAIRS + ["usb2-pair", "usbc-in", "prioritization"] + _PICTURE + _HUB,
        ),
        dict(
            phase="older_laptop", label="A DisplayPort 1.2 laptop on High Data Speed: 30 Hz",
            description=L(
                standard=(
                    "An older laptop takes the cable, with the setting back at High Data Speed. "
                    "Its DisplayPort 1.2 lanes are slower: two of them hold 8.64 Gb/s, and the "
                    "60 Hz picture needs 11.26, 130.3%. Dell's table lists 30 Hz for this case. "
                    "The hub keeps USB 3 and the network port its 2.5 Gb/s."
                ),
                novice=(
                    "A different, older laptop is plugged in, and the setting is put back to High "
                    "Data Speed. This laptop sends the picture more slowly on each line. Two of "
                    "its lines hold only 8.64 gigabits a second, and the picture needs 11.26. It "
                    "does not fit. So the screen is redrawn 30 times a second instead of 60, which "
                    "makes the mouse pointer and scrolling look jerky. The webcam and network "
                    "socket still get their full speed."
                ),
                plain=(
                    "An older laptop is connected on High Data Speed. Its two picture pairs hold "
                    "8.64 gigabits a second, less than the 11.26 the picture needs at 60 pictures "
                    "a second. Dell's guide lists 30 a second here. The hub and the network socket "
                    "keep their full speed."
                ),
                technical=(
                    "HBR2 host, High Data Speed: 2 lanes, 8.64 Gb/s. 60 Hz 8 bpc is 130.3% of "
                    "that; the guide lists 5120 x 1440 at 30 Hz (231.25 MHz, 5.55 Gb/s, 64.2%). "
                    "USB 3 and 2.5GbE unaffected."
                ),
                expert="2 x HBR2, 8.64 Gb/s: 30 Hz (guide), 64.2%. USB 3.",
            ),
            host="dp12", cabling="usbc", setting="high_data_speed", ask=(60, 8),
            watts=OPERATING_W, duration=1500, cost=4,
            lit=_BASE + _PAIRS + ["usb2-pair", "usbc-in", "prioritization"] + _PICTURE + _HUB,
        ),
        dict(
            phase="older_high_resolution",
            label="High Resolution on the older laptop: 60 Hz back, network down to about 0.3 Gb/s",
            description=L(
                standard=(
                    "Switched to High Resolution, the older laptop's four lanes hold 17.28 Gb/s "
                    "and the 60 Hz picture takes 65.1% of them. The hub is on USB 2.0 again and "
                    "the network port at about 0.3 Gb/s (estimate). This is the case the setting "
                    "exists for: on one cable this laptop gets 60 Hz or a fast hub, not both."
                ),
                novice=(
                    "The setting is switched to High Resolution again. With all four lines, this "
                    "older laptop can carry 17.28 gigabits a second, and the picture at 60 times a "
                    "second fits comfortably. The price is the same as before: the webcam and the "
                    "network socket are back on the one slow line, and the network drops to about "
                    "0.3 gigabits a second by this page's estimate. With one cable, this laptop "
                    "can have smooth motion or fast data. It cannot have both."
                ),
                plain=(
                    "On High Resolution the older laptop's four pairs hold 17.28 gigabits a second "
                    "and the picture is back at 60 a second. The hub is on USB 2.0, so the network "
                    "socket runs at about 0.3 gigabits a second, an estimate. On one cable this "
                    "laptop gets 60 a second or a fast hub, not both."
                ),
                technical=(
                    "HBR2 host, High Resolution: 4 lanes, 17.28 Gb/s; 60 Hz 8 bpc at 65.1%. Hub on "
                    "USB 2.0, 2.5GbE about 0.3 Gb/s (estimate). One cable gives 60 Hz or USB 3 on "
                    "this host, as the guide's two tables show."
                ),
                expert="4 x HBR2: 60 Hz at 65.1%. Hub USB 2.0, GbE about 0.3 Gb/s (est.).",
            ),
            host="dp12", cabling="usbc", setting="high_resolution", ask=(60, 8),
            watts=OPERATING_W, duration=1500, cost=5,
            lit=_BASE + _PAIRS + ["usb2-pair", "usbc-in", "prioritization"] + _PICTURE + _HUB,
        ),
        dict(
            phase="second_cable", label="Two cables: DisplayPort for the picture, USB-C for the hub",
            description=L(
                standard=(
                    "The picture moves to a DisplayPort cable and the hub to the data-only USB-C "
                    "port. The DisplayPort cable's four lanes carry 60 Hz with the 10-bit colour "
                    "Dell lists for that input (8 bits plus 2 bits of dithering), 81.4% of 17.28 "
                    "Gb/s. The hub has USB 3 on its own cable. Nothing is traded. The cost is a "
                    "second cable and the laptop's own charger: Dell lists power delivery only on "
                    "the other USB-C port."
                ),
                novice=(
                    "Now the laptop uses two cables. A DisplayPort cable carries only the picture, "
                    "so all of its lines are for the picture. A second cable, into the socket "
                    "marked for data only, carries the webcam and the network. The screen is "
                    "redrawn 60 times a second, with the finer colour that Dell's guide lists for "
                    "this socket, and the network runs at full speed. Nothing is given up. The "
                    "cost is the second cable, and the laptop now needs its own charger, because "
                    "Dell lists charging only on the first socket."
                ),
                plain=(
                    "With two cables nothing is traded. A DisplayPort cable carries the picture at "
                    "60 a second with the 10-bit colour Dell lists for that socket. A second "
                    "USB-C cable, into the data-only socket, gives the hub USB 3. The laptop needs "
                    "its own charger, because Dell lists charging only on the other USB-C socket."
                ),
                technical=(
                    "DP cable: 4 lanes HBR2, 60 Hz at 8 bits + 2 bits FRC (guide), 14.07 of 17.28 "
                    "Gb/s, 81.4%. Hub on the data-only USB-C upstream port, assigned to the DP "
                    "input in the USB menu. No Power Delivery is listed on that port."
                ),
                expert="DP 4 x HBR2: 60 Hz 8+2 FRC, 81.4%. Hub via data-only upstream. No PD listed.",
            ),
            host="dp12", cabling="dp+data", setting="none", ask=(60, 10),
            watts=OPERATING_W, duration=1500, cost=4,
            lit=["psu", "laptop", "cable-dp", "dp-in", "cable-data", "data-in"] + _PICTURE + _HUB,
        ),
    ]


def simulate() -> list[LinkState]:
    """The desk as pure data."""
    states: list[LinkState] = []
    elapsed = 0
    for i, s in enumerate(_steps()):
        elapsed += s["duration"]
        host, cabling, setting = s["host"], s["cabling"], s["setting"]
        ask_hz, ask_bits = s["ask"]
        picture = cabling == "dp+data" or setting != "none"

        lanes, usb_mode, pairs = 0, "none", ["idle"] * 4
        if cabling == "usbc" and setting != "none":
            lanes = link.SETTINGS[setting]["dp_lanes"]
            usb_mode = link.SETTINGS[setting]["usb"]
            pairs = link.pairs(setting)
        elif cabling == "dp+data":
            lanes, usb_mode = 4, "usb3"
        rate = HOST_RATE[host] if lanes else ""
        capacity = link.dp_capacity_gbps(lanes, rate) if lanes else 0.0

        hz = bits = 0
        needed = delivered = 0.0
        ten_fits = False
        if picture:
            hz, bits = guide_mode(host, cabling, setting)
            needed = link.stream_gbps(CLOCK_MHZ[ask_hz], 3 * ask_bits)
            delivered = link.stream_gbps(CLOCK_MHZ[hz], 3 * bits)
            ten_fits = link.stream_gbps(CLOCK_MHZ[hz], 30) <= capacity
        lost = given_up(hz, bits, usb_mode) if picture else []

        states.append(
            LinkState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=list(s["lit"]),
                host=host,
                cabling=cabling,
                cables={"none": 0, "usbc": 1, "dp+data": 2}[cabling],
                prioritization=setting,
                pairs=pairs,
                dp_lanes=lanes,
                lane_rate=rate,
                dp_gbps=capacity,
                requested_refresh_hz=ask_hz,
                requested_bits=ask_bits,
                gbps_needed=round(needed, 2),
                share_needed=round(needed / capacity, 3) if capacity else 0.0,
                refresh_hz=hz,
                colour_bits=bits,
                gbps_delivered=round(delivered, 2),
                dp_lane_share=round(delivered / capacity, 3) if capacity else 0.0,
                ten_bits_would_fit=ten_fits,
                usb_mode=usb_mode,
                hub_usable_gbps=link.usb_usable_gbps(usb_mode),
                ethernet_usable_gbps=link.ethernet_usable_gbps(ETHERNET_PORT_GBPS, usb_mode),
                ethernet_is_estimate=usb_mode == "usb2",
                given_up=lost,
                cable_trade_offs=len(lost),
                laptop_charge_watts=PD_WATTS if cabling == "usbc" else 0,
                wall_watts=s["watts"],
                elapsed_ms=elapsed,
                cycle_cost=s["cost"],
            )
        )
    return states


__all__ = ["DSC_STATED", "simulate", "settings_table", "clock_table", "guide_mode", "given_up"]
