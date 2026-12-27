"""Pure engine for two Dell UltraSharp 34 monitors (U3425WE) on one
Thunderbolt 4 cable.

``simulate()`` returns the eight moments as plain data. No FastAPI, no IO, no
timers, no randomness; the frontend owns the playback clock.

What is Dell's and what is not:

* **Dell's guide** says which chains show a picture (``chain.GUIDE_TABLE``),
  that the chain needs the Optimized setting for 120 Hz on both, and gives
  the pixel clocks.
* **The twin's arithmetic** is everything in Gb/s: each picture's rate (pixel
  clock x 3 x bits), what its DisplayPort tunnel reserves on the cable
  (``chain.py``, after the Linux kernel's Thunderbolt driver), and what is
  left for the hub, which is an upper bound.
* **Illustrative:** the USB drive and its 10 Gb/s, the busy network port, the
  rule that the network is served before the USB copy, and every duration.

``cables_to_laptop`` is counted from the map's wires on every step. It exists
to be 1.
"""

from __future__ import annotations

from . import chain
from .anatomy import ANATOMY
from .catalog import ETHERNET_GBPS, LAPTOP_W, MAX_W, ON_W, STANDBY_W, TB_DOWN_W, USB_C_DOWN_W
from .leveling import L
from .models import ChainState, GuideRow, ModelPick, PowerLedger, StreamRow

BITS = chain.GUIDE_BITS
#: What the example USB drive asks to send, Gb/s (illustrative: the hub's
#: ports are 10 Gb/s ports).
USB_COPY_ASK_GBPS = 10.0

PICTURE_GBPS = round(chain.stream_gbps(120, BITS), 2)
TUNNEL_GBPS = chain.reserved_gbps(120, BITS)


def cables_to_laptop() -> int:
    """Cables on the laptop, counted from the map: wires that touch it."""
    return sum(1 for w in ANATOMY.wires if "laptop" in (w.a, w.b))


def guide_table() -> list[GuideRow]:
    cable_label = {"thunderbolt": "Thunderbolt 4 cable", "usb-c": "USB-C cable"}
    rows = []
    for c in chain.GUIDE_TABLE:
        t = chain.tunnel_model(c.host, c.second_cable)
        m = chain.mst_model(c.host, c.second_cable)
        rows.append(GuideRow(
            id=c.id, host=c.host, host_label=c.host_label, second_cable=cable_label[c.second_cable],
            primary=c.primary, secondary=c.secondary,
            tunnel_predicts=f"{t[0]}; {t[1]}", mst_predicts=f"{m[0]}; {m[1]}",
            tunnel_agrees=t == (c.primary, c.secondary), mst_agrees=m == (c.primary, c.secondary),
        ))
    return rows


def stream_table() -> list[StreamRow]:
    said = {
        (120, 8): "Listed: Thunderbolt 4, 3440 x 1440, 120 Hz, 8 bits",
        (120, 10): "",
        (100, 8): "Listed for USB-C in High Data Speed mode, and for HDMI",
        (60, 8): "Listed for DisplayPort 1.2 sources",
    }
    rows = []
    for hz, bits in ((120, 8), (120, 10), (100, 8), (60, 8)):
        need = chain.stream_gbps(hz, bits)
        c = chain.connection_for(need)
        rows.append(StreamRow(
            id=f"{hz}-{bits}", label=f"{hz} Hz, {bits} bits per colour",
            refresh_hz=hz, bits_per_colour=bits, clock_mhz=chain.CLOCK_MHZ[hz],
            stream_gbps=round(need, 2), connection=c.label, reserved_gbps=c.payload_gbps,
            two_reserved_gbps=round(2 * c.payload_gbps, 2),
            two_fit=chain.two_tunnels_fit(hz, bits), guide_says=said[(hz, bits)],
        ))
    return rows


def model_pick() -> ModelPick:
    chosen = chain.pick_model()
    return ModelPick(
        chosen=chosen,
        tunnel_rows_agree=sum(chain.agreement("tunnel")),
        mst_rows_agree=sum(chain.agreement("mst")),
        rows=len(chain.GUIDE_TABLE),
        reason=(
            "Dell's table lists no second monitor from a USB-C laptop, or over a USB-C cable. "
            "A single DisplayPort link split between the monitors would not care which. "
            "One DisplayPort tunnel per monitor needs Thunderbolt at both, and reproduces every row."
        ),
    )


def power_ledger() -> PowerLedger:
    listed = ON_W + LAPTOP_W + TB_DOWN_W + USB_C_DOWN_W
    return PowerLedger(
        monitor_w=ON_W, laptop_w=LAPTOP_W, thunderbolt_down_w=TB_DOWN_W, usb_c_down_w=USB_C_DOWN_W,
        listed_w=listed, max_w=MAX_W, unlisted_w=round(MAX_W - listed, 1),
    )


_CABLE = ["laptop", "cable-1", "tb-in-a"]
_A = _CABLE + ["scaler-a", "panel-a", "psu-a"]
_HUB = ["hub-a", "usb-drive", "rj45", "lan"]
_B = ["tb-out-a", "cable-2", "tb-in-b", "scaler-b", "panel-b", "psu-b"]


def _steps() -> list[dict]:
    return [
        dict(
            phase="standby", label="One cable on the laptop, and the monitor asleep",
            description=L(
                standard=(
                    "A laptop with one Thunderbolt 4 cable in it. The cable "
                    "carries 40 Gb/s each way. The monitor is in standby at "
                    "0.5 W and nothing is using the cable yet."
                ),
                novice=(
                    "A laptop with one cable plugged in. The other end is in "
                    "the back of a wide screen that is still asleep. The cable "
                    "is a Thunderbolt cable, which has room for 40 gigabits "
                    "every second in each direction. A gigabit is a billion "
                    "bits, the ones and zeros everything here is made of. "
                    "Nothing is using that room yet."
                ),
                plain=(
                    "One Thunderbolt cable runs from the laptop to a screen "
                    "that is still asleep. The cable has room for 40 gigabits "
                    "a second each way, and none of it is in use."
                ),
                technical=(
                    "Thunderbolt 4 link up, 40 Gb/s per direction (Dell lists "
                    "the upstream port at 40 Gbps). No DisplayPort tunnel, no "
                    "USB traffic. Monitor in standby, 0.5 W."
                ),
                expert="TB4 link, 40 Gb/s. No tunnels. 0.5 W.",
            ),
            a=0, b=0, hub=False, pd=0.0, watts=STANDBY_W, displays=0, duration=700, cost=1,
            lit=["laptop", "cable-1"],
        ),
        dict(
            phase="one", label="One monitor at 120 Hz takes 17.28 of the cable's 40 Gb/s",
            description=L(
                standard=(
                    "The monitor wakes at 3440 x 1440, 120 Hz, 8 bits per "
                    "colour, the depth Dell's guide lists. That picture is "
                    "15.99 Gb/s. It travels as a DisplayPort connection inside "
                    "the cable, and the narrowest one that carries it reserves "
                    "17.28 Gb/s. That leaves 22.72 for everything else."
                ),
                novice=(
                    "The screen wakes up. Its picture is 3,440 dots wide and "
                    "1,440 tall, redrawn 120 times a second. Sending every one "
                    "of those dots takes 15.99 gigabits a second. The picture "
                    "gets its own lane inside the cable, and lanes come in "
                    "fixed sizes. The smallest lane that fits is 17.28 "
                    "gigabits a second, so that much of the cable is set "
                    "aside. Of the cable's 40, that leaves 22.72 for "
                    "everything else."
                ),
                plain=(
                    "The screen wakes. Its picture needs 15.99 gigabits a "
                    "second and gets a lane of 17.28 inside the cable, the "
                    "smallest size that fits. That leaves 22.72 of the "
                    "cable's 40."
                ),
                technical=(
                    "3440 x 1440 at 120 Hz, 8 bpc: 666.1 MHz x 24 bits = 15.99 "
                    "Gb/s. Carried as a DisplayPort tunnel; 4 lanes of HBR2 "
                    "give 5.4 x 4 x 8/10 = 17.28 Gb/s, the narrowest "
                    "configuration that fits, and the tunnel reserves it. "
                    "40 - 17.28 = 22.72 Gb/s unreserved, an upper bound. "
                    "On mode 31.5 W."
                ),
                expert="15.99 Gb/s on an HBR2 x4 tunnel: 17.28 reserved, 22.72 left.",
            ),
            a=120, b=0, hub=False, pd=0.0, watts=ON_W, displays=1, duration=1200, cost=3,
            lit=_A,
        ),
        dict(
            phase="hub", label="The hub adds a USB copy and the network: 12.5 Gb/s asked, all of it delivered",
            description=L(
                standard=(
                    "A USB drive on the monitor's hub copies files to the "
                    "laptop at 10 Gb/s, and the 2.5GbE port is busy. Together "
                    "they ask for 12.5 Gb/s of the 22.72 left. Both get all of "
                    "it, and the laptop still has one cable."
                ),
                novice=(
                    "Now the screen's own sockets get used. A USB drive "
                    "plugged into the screen copies files to the laptop, as "
                    "fast as its socket allows: 10 gigabits a second. The "
                    "office network is plugged into the screen too, and is "
                    "busy at 2.5. Together they want 12.5. There are 22.72 "
                    "left on the cable, so both get everything they ask for. "
                    "The laptop still has just the one cable."
                ),
                plain=(
                    "A USB drive on the screen copies files at 10 gigabits a "
                    "second and the network socket is busy at 2.5. They ask "
                    "for 12.5 of the 22.72 left, and get all of it."
                ),
                technical=(
                    "Hub load towards the host: USB 3.2 Gen 2 bulk transfer "
                    "at 10 Gb/s (illustrative) plus 2.5GbE at line rate, 12.5 "
                    "Gb/s. Unreserved: 22.72 Gb/s. Delivered in full."
                ),
                expert="USB 10 + 2.5GbE = 12.5 of 22.72 Gb/s. Delivered.",
            ),
            a=120, b=0, hub=True, pd=0.0, watts=ON_W, displays=1, duration=1300, cost=2,
            lit=_A + _HUB,
        ),
        dict(
            phase="chain", label="The second monitor plugs into the first: both at 120 Hz, 34.56 Gb/s reserved",
            description=L(
                standard=(
                    "The copy has finished. A second monitor is plugged into "
                    "the first one's Thunderbolt port with a Thunderbolt 4 "
                    "cable. Dell's guide lists both at 3440 x 1440, 120 Hz, "
                    "with the Thunderbolt Daisy Chain setting on Optimized. "
                    "Each picture has its own 17.28 Gb/s connection: 34.56 of "
                    "the cable's 40."
                ),
                novice=(
                    "The file copy has finished. Now a second screen is "
                    "plugged in, into the back of the first screen and not "
                    "into the laptop. Dell's guide says both screens then run "
                    "at full speed, 120 times a second, as long as a menu "
                    "setting called Thunderbolt Daisy Chain is switched to "
                    "Optimized. Each picture gets its own 17.28 lane, so the "
                    "two together set aside 34.56 of the cable's 40. The "
                    "laptop still has one cable."
                ),
                plain=(
                    "A second screen is plugged into the first. Dell's guide "
                    "lists both at 120 times a second with the Optimized "
                    "setting. Each picture has a 17.28 lane, so 34.56 of the "
                    "cable's 40 is set aside."
                ),
                technical=(
                    "Second U3425WE on the downstream Thunderbolt 4 port, "
                    "Thunderbolt 4 cable. Guide: host TBT4 or TBT3, primary "
                    "and secondary 3440 x 1440 at 120 Hz, OSD Thunderbolt "
                    "Daisy Chain = Optimized. Two HBR2 x4 tunnels: 2 x 17.28 = "
                    "34.56 Gb/s reserved, 5.44 unreserved. At 10 bpc each "
                    "stream is 19.98 Gb/s and would need HBR3 x4, 25.92; two "
                    "of those are 51.84 and do not fit, and the guide lists "
                    "8 bits on every row."
                ),
                expert="Two HBR2 x4 tunnels: 34.56 of 40 Gb/s. 120/120 with Optimized (guide).",
            ),
            a=120, b=120, hub=False, pd=0.0, watts=ON_W, displays=2, duration=1600, cost=4,
            lit=_A + _B,
        ),
        dict(
            phase="squeeze", label="One cable, 40 Gb/s: the pictures keep 34.56 and the USB copy slows to 2.94",
            description=L(
                standard=(
                    "The drive starts copying again. The pictures hold 34.56 "
                    "Gb/s, so at most 5.44 is left. The hub asks for 12.5. On "
                    "the twin's sharing rule the network keeps its 2.5 and the "
                    "USB copy gets 2.94 of the 10 it wants. Neither panel "
                    "changes: the hub gives way."
                ),
                novice=(
                    "The USB drive starts another copy. This time the two "
                    "pictures are holding 34.56 of the cable's 40, so only "
                    "5.44 is left. The drive and the network together want "
                    "12.5. Something has to give, and it is not the screens. "
                    "On this page's rule the network keeps its 2.5 and the "
                    "copy gets the remaining 2.94, well under a third of its "
                    "full speed. Both pictures look exactly as before. The "
                    "copy takes longer."
                ),
                plain=(
                    "The drive copies again. The pictures hold 34.56, leaving "
                    "5.44. The network keeps 2.5 and the copy gets 2.94 of "
                    "the 10 it wants. The screens do not change; the copy is "
                    "slower."
                ),
                technical=(
                    "Hub load 12.5 Gb/s against 40 - 34.56 = 5.44 Gb/s "
                    "unreserved (an upper bound; Thunderbolt's own framing is "
                    "not counted). Twin's rule: 2.5GbE served first, 2.5 "
                    "Gb/s; USB bulk gets 2.94 of 10. DisplayPort tunnels are "
                    "reserved and unaffected. The two pictures themselves "
                    "total 31.97 Gb/s. Traffic from the laptop to the drive "
                    "is the other direction and is not squeezed."
                ),
                expert="5.44 Gb/s unreserved: 2.5GbE keeps 2.5, USB gets 2.94 of 10. Panels unaffected.",
            ),
            a=120, b=120, hub=True, pd=0.0, watts=ON_W, displays=2, duration=2000, cost=5,
            lit=_A + _B + _HUB,
        ),
        dict(
            phase="split", label="The first monitor splits in two: the laptop sees three displays on one cable",
            description=L(
                standard=(
                    "The copy ends. The first monitor is switched to its "
                    "split mode, which presents the panel as two 1720 x 1440 "
                    "displays. The laptop now sees three displays on one "
                    "cable. Dell does not publish the timings of the two "
                    "halves, so the twin leaves the reservation where it was."
                ),
                novice=(
                    "The copy has finished. The first screen has a mode that "
                    "makes it behave like two screens side by side, each "
                    "1,720 dots wide. With it switched on, the laptop "
                    "believes there are three screens on the desk, and there "
                    "is still one cable. Dell does not say how much of the "
                    "cable the two halves need, so this page keeps the first "
                    "screen's share where it was and does not guess."
                ),
                plain=(
                    "The first screen is set to act as two side-by-side "
                    "screens, so the laptop sees three in all, on one cable. "
                    "Dell does not publish what the halves need, so the "
                    "numbers here stay as they were."
                ),
                technical=(
                    "Internal MST on monitor A: two 1720 x 1440 sinks behind "
                    "one tunnel (Dell: 'as if there were two 1720x1440 "
                    "physical monitors'; guide: Screen Partition 50%-50%). "
                    "Timings for the halves are unpublished; the twin keeps "
                    "the HBR2 x4 reservation and does not compute their rate."
                ),
                expert="iMST on A: 2 x 1720 x 1440, three sinks, one cable. Timings unpublished.",
            ),
            a=120, b=120, hub=False, pd=0.0, watts=ON_W, displays=3, duration=1400, cost=2,
            lit=_A + _B,
        ),
        dict(
            phase="charge", label="The same cable charges the laptop at 90 W",
            description=L(
                standard=(
                    "The laptop's battery is low and it draws the full 90 W "
                    "the monitor offers, back up the same cable. With the "
                    "panel's 31.5 W the first monitor takes at least 121.5 W "
                    "from the wall, under the 250 W Dell lists as its maximum."
                ),
                novice=(
                    "The laptop's battery is running low. The same one cable "
                    "that carries the pictures also carries power the other "
                    "way, from the screen to the laptop, up to 90 watts. "
                    "The screen itself uses 31.5 watts, so it is now pulling "
                    "at least 121.5 from the wall socket. Dell says the most "
                    "it can ever draw is 250, so there is room to spare."
                ),
                plain=(
                    "The laptop charges at 90 watts through the same cable. "
                    "With the screen's own 31.5 watts, the first screen draws "
                    "at least 121.5 from the wall. Dell's maximum is 250."
                ),
                technical=(
                    "USB Power Delivery on the upstream port: 90 W to the "
                    "host. 31.5 W on mode + 90 W = 121.5 W before conversion "
                    "losses, which Dell does not publish. Listed loads "
                    "(panel, laptop, downstream Thunderbolt 15 W, two USB-C "
                    "at 15 W) total 166.5 W of the 250 W maximum."
                ),
                expert="PD 90 W + 31.5 W on = 121.5 W min. 250 W max.",
            ),
            a=120, b=120, hub=False, pd=LAPTOP_W, watts=ON_W, displays=3, duration=1200, cost=2,
            lit=_A + _B,
        ),
        dict(
            phase="usbc_host", label="From a USB-C laptop without Thunderbolt, the second monitor is not supported",
            description=L(
                standard=(
                    "The same desk with a different laptop, one whose USB-C "
                    "port is not Thunderbolt. Dell's guide lists the first "
                    "monitor at 120 Hz and the second as not supported, with "
                    "any cable. A USB-C port sends one DisplayPort link, "
                    "25.92 Gb/s, and it ends at the first monitor."
                ),
                novice=(
                    "Now swap the laptop for one whose USB-C socket is not a "
                    "Thunderbolt socket. They look the same. Dell's guide "
                    "says the first screen still runs at full speed, and the "
                    "second screen is not supported at all, whatever cable "
                    "joins them. This kind of socket sends a single picture "
                    "lane, and it stops at the first screen. Setting it to "
                    "full picture speed also uses all four fast wire pairs "
                    "in the cable for the picture, so the USB sockets drop "
                    "to a much slower speed."
                ),
                plain=(
                    "With a laptop whose USB-C socket is not Thunderbolt, "
                    "Dell lists the first screen at full speed and the second "
                    "as not supported. That socket sends one picture lane, "
                    "which ends at the first screen."
                ),
                technical=(
                    "Host USB-C (DisplayPort alternate mode). Guide: primary "
                    "3440 x 1440 at 120 Hz, secondary Not supported over "
                    "either cable. One DP 1.4 link, 4 lanes of HBR3, 25.92 "
                    "Gb/s; no tunnels, so nothing is forwarded downstream. "
                    "With all four pairs on video (the guide's High "
                    "Resolution mode) the hub is left the cable's USB 2.0 "
                    "pair, which the twin counts as 0 Gb/s. In High Data "
                    "Speed mode the guide lists 100 Hz: 12.92 Gb/s on two "
                    "lanes of HBR3, 12.96."
                ),
                expert="DP alt mode: one HBR3 x4 link, 25.92 Gb/s, no tunnels. Secondary not supported.",
            ),
            a=120, b=0, hub=False, pd=LAPTOP_W, watts=ON_W, displays=1, duration=1600, cost=3,
            host="usb-c", lit=_A + ["tb-out-a", "cable-2", "psu-b"],
        ),
    ]


def simulate() -> list[ChainState]:
    """The desk being built, as pure data."""
    states: list[ChainState] = []
    cables = cables_to_laptop()
    elapsed = 0
    for i, s in enumerate(_steps()):
        elapsed += s["duration"]
        host = s.get("host", "thunderbolt")
        a_gbps = PICTURE_GBPS if s["a"] else 0.0
        b_gbps = PICTURE_GBPS if s["b"] else 0.0
        if host == "thunderbolt":
            link = chain.LINK_GBPS
            res_a = TUNNEL_GBPS if s["a"] else 0.0
            res_b = TUNNEL_GBPS if s["b"] else 0.0
            left = chain.left_for_data_gbps(res_a + res_b)
        else:
            # DisplayPort alternate mode with all four pairs on video.
            link = chain.DP14_GBPS
            res_a, res_b, left = chain.DP14_GBPS, 0.0, 0.0
        asked = ETHERNET_GBPS + USB_COPY_ASK_GBPS if s["hub"] else 0.0
        ethernet, usb = chain.share_hub(left, ETHERNET_GBPS, USB_COPY_ASK_GBPS) if s["hub"] else (0.0, 0.0)
        second_plugged = s["phase"] in {"chain", "squeeze", "split", "charge", "usbc_host"}
        states.append(
            ChainState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=list(s["lit"]),
                host=host,
                cables_to_laptop=cables,
                displays_seen=s["displays"],
                panel_a_hz=s["a"],
                panel_b_hz=s["b"],
                bits_per_colour=BITS if s["a"] else 0,
                panel_a_gbps=a_gbps,
                panel_b_gbps=b_gbps,
                streams_gbps=round(chain.stream_gbps(120, BITS) * (bool(s["a"]) + bool(s["b"])), 2),
                reserved_a_gbps=res_a,
                reserved_b_gbps=res_b,
                reserved_gbps=round(res_a + res_b, 2),
                secondary_supported="n/a" if not second_plugged else "yes" if s["b"] else "no",
                link_gbps=link,
                left_for_data_gbps=left,
                hub_asked_gbps=asked,
                hub_delivered_gbps=round(ethernet + usb, 2),
                ethernet_gbps=ethernet,
                usb_copy_gbps=usb,
                power_delivery_w=s["pd"],
                monitor_w=s["watts"],
                wall_at_least_w=round(s["watts"] + s["pd"], 1),
                elapsed_ms=elapsed,
                cycle_cost=s["cost"],
            )
        )
    return states
