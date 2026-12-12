"""The two hub monitors this twin draws, as data (DCI-187).

``u5226kw`` is the 52-inch monitor the twin was built on; its values are the
constants the engine always used, moved here unchanged. ``u3225qe`` is the
single-desk version of the same idea, the UltraSharp 32 4K Thunderbolt Hub
Monitor.

Every U3225QE figure carries a source line in ``U3225QE_SOURCES``. Two places
were used:

* Dell's user's guide for the U2725QE / U3225QE, read on 2026-12-12 through the
  ManualsLib copy (dl.dell.com refused the download);
* Dell's US product page (item 210-BQHS), as quoted in DCI-187 from a copy
  retrieved 2026-12-09. It was not re-read for this change.

What neither gave is left out: there is no per-port wattage for the USB-A or
USB-C downstream ports here. (The guide's USB table gives a "common power
consumption" of 4.5 W per port, not a port's limit, and names no BC 1.2
figure.)

Pure data: no FastAPI, no IO.
"""

from __future__ import annotations

from dataclasses import dataclass

MANUAL = "https://www.manualslib.com/manual/3753117/Dell-Ultrasharp-U2725qe.html"
_MIRROR = "Dell U2725QE / U3225QE user's guide (ManualsLib copy, read 2026-12-12)"
_PAGE = (
    "dell.com US product page, item 210-BQHS, as quoted in DCI-187 (copy "
    "retrieved 2026-12-09; not re-read)"
)


@dataclass(frozen=True)
class Monitor:
    id: str
    name: str
    short: str
    diagonal_inches: float
    width_px: int
    height_px: int
    refresh_hz: int
    #: Typical ("on mode"), maximum and standby wall draw, watts.
    operating_w: float
    max_w: float
    standby_w: float
    #: Power passed on: to the laptop on the upstream port, and the ceiling of
    #: the Thunderbolt downstream port (0 where the monitor has none).
    pd_up_w: float
    pd_down_w: float
    video_inputs: tuple[str, ...]
    #: Ports a computer's USB can come in on: what the KVM switches between.
    kvm_upstreams: tuple[str, ...]

    @property
    def pixels(self) -> int:
        return self.width_px * self.height_px

    @property
    def watts_per_megapixel(self) -> float:
        return round(self.operating_w / (self.pixels / 1e6), 2)

    @property
    def max_over_typical(self) -> float:
        return round(self.max_w / self.operating_w, 2)


U5226KW = Monitor(
    id="u5226kw",
    name="Dell UltraSharp 52 Thunderbolt Hub Monitor · U5226KW",
    short="UltraSharp 52",
    diagonal_inches=51.5,
    width_px=6144,
    height_px=2560,
    refresh_hz=120,
    operating_w=63.6,
    max_w=430.0,
    standby_w=0.5,
    pd_up_w=140.0,
    pd_down_w=0.0,
    video_inputs=("Thunderbolt 4", "DisplayPort 1.4", "DisplayPort 1.4", "HDMI 2.1", "HDMI 2.1"),
    kvm_upstreams=("Thunderbolt 4", "USB-C", "USB-C", "USB-C"),
)

U3225QE = Monitor(
    id="u3225qe",
    name="Dell UltraSharp 32 4K Thunderbolt Hub Monitor · U3225QE",
    short="UltraSharp 32",
    diagonal_inches=31.5,
    width_px=3840,
    height_px=2160,
    refresh_hz=120,
    operating_w=30.5,
    max_w=335.0,
    standby_w=0.5,
    pd_up_w=140.0,
    pd_down_w=15.0,
    video_inputs=("Thunderbolt 4", "DisplayPort 1.4", "HDMI 2.1"),
    kvm_upstreams=("Thunderbolt 4", "USB-C"),
)

#: The pixel clock the guide lists for 3840 x 2160 at 120 Hz on the U3225QE
#: (preset display mode 23, no interface named), MHz.
U3225QE_4K120_CLOCK_MHZ = 1097.75

#: field -> (what the source says, which source, url or None)
U3225QE_SOURCES: dict[str, tuple[str, str, str | None]] = {
    "diagonal_inches": ("31.5-inch IPS Black", _PAGE, None),
    "width_px": ("3840 x 2160 (maximum preset resolution)", _MIRROR + ", p. 17", MANUAL + "?page=17"),
    "height_px": ("3840 x 2160 (maximum preset resolution)", _MIRROR + ", p. 17", MANUAL + "?page=17"),
    "refresh_hz": ("vertical 48 Hz to 120 Hz", _MIRROR + ", p. 17", MANUAL + "?page=17"),
    "operating_w": ("On mode 30.5 W", _MIRROR + ", p. 22", MANUAL + "?page=22"),
    "max_w": (
        "335 W maximum, measured at maximum brightness and contrast with maximum power load on all USB ports",
        _MIRROR + ", p. 22",
        MANUAL + "?page=22",
    ),
    "standby_w": ("Standby mode 0.5 W (off 0.3 W)", _MIRROR + ", p. 22", MANUAL + "?page=22"),
    "pd_up_w": ("Thunderbolt 4 upstream, Power Delivery up to 140 W", _MIRROR + ", p. 13", MANUAL + "?page=13"),
    "pd_down_w": ("Thunderbolt 4 downstream, up to 15 W", _MIRROR + ", p. 15", MANUAL + "?page=15"),
    "video_inputs": (
        "DisplayPort 1.4 in (DSC), HDMI 2.1 (4K at 120 Hz), Thunderbolt 4 upstream (DP 1.4, DSC); DP 1.4 out",
        _MIRROR + ", p. 15",
        MANUAL + "?page=15",
    ),
    "kvm_upstreams": (
        "Thunderbolt 4 upstream and one USB-C 10 Gb/s upstream for KVM",
        _MIRROR + ", p. 15",
        MANUAL + "?page=15",
    ),
    "kvm_needs_pbp": (
        "“KVM USB Switch function only work under PBP/PIP Mode.”",
        _MIRROR + ", p. 77",
        MANUAL + "?page=77",
    ),
    "clock_4k120_mhz": (
        "preset display mode 3840 x 2160 at 120 Hz, 1097.75 MHz",
        _MIRROR + ", p. 18",
        MANUAL + "?page=18",
    ),
    "ambient_light_sensor": ("ambient light sensor, ComfortView Plus", _PAGE, None),
}

MONITORS: dict[str, Monitor] = {m.id: m for m in (U5226KW, U3225QE)}
DEFAULT_MONITOR = U5226KW.id


def power_split(m: Monitor) -> list[tuple[str, str, float]]:
    """The monitor's maximum cut into four parts that add back to it: (id,
    label, watts). Power passed on is a ceiling per port; the last part is
    what is left of the maximum after the typical screen and those ports."""
    rest = round(m.max_w - m.operating_w - m.pd_up_w - m.pd_down_w, 1)
    return [
        ("screen", "typical screen", m.operating_w),
        ("tb-up", "Thunderbolt upstream, to the laptop", m.pd_up_w),
        ("tb-down", "Thunderbolt downstream", m.pd_down_w),
        ("rest", "rest of the maximum", rest),
    ]
