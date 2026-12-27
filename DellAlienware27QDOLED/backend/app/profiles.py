"""The two monitors, as Dell prints them.

Two 26.7-inch QD-OLED gaming monitors Dell sells side by side: the Alienware
27 4K QD-OLED (AW2725Q), which this twin is about, and its QHD sibling, the
Alienware 27 280Hz QD-OLED (AW2725D), kept as the comparison.

``FACTS`` holds every product figure with the words it was read as, where it
was read and when. Three places were read, all on 2026-12-18:

* **q**     - Dell's US product page for the AW2725Q, fetched from dell.com;
* **d**     - Dell's US product page for the AW2725D, fetched from dell.com;
* **guide** - Dell's AW2725D User's Guide, Rev. A00 (May 2025), in Polish, as
  the PDF a retailer (Media Expert) hosts. Dell's own support pages refused
  the request, so the copy is a mirror and is labelled as one.

**Not read: the AW2725Q's User's Guide.** Dell's support pages refused the
request and no mirror of that guide was found, so the AW2725Q has no timing
table here. Its pixel clocks in ``link`` are estimates and say so.

Pure: dataclasses only.
"""

from __future__ import annotations

from dataclasses import dataclass

Q_URL = "https://www.dell.com/en-us/shop/monitors/apd/alienware-27-4k-qdoled-gaming-monitor-aw2725q/aw2725q_monitor/-"  # noqa: E501
D_URL = "https://www.dell.com/en-us/shop/monitors/apd/alienware-27-280hz-qdoled-gaming-monitor-aw2725d/aw2725d_monitor/-"  # noqa: E501
D_GUIDE_URL = "https://www.mediaexpert.pl/products/files/80/8050899/Instrukcja-obslugi-Monitor-DELL-AW2725D.pdf"
READ = "2026-12-18"
_Q = "Dell US product page, AW2725Q"
_D = "Dell US product page, AW2725D"
_GUIDE = "Dell AW2725D User's Guide, Rev. A00, Polish (retailer's copy)"


@dataclass(frozen=True)
class Fact:
    value: object
    says: str
    source: str
    read: str
    url: str


def _q(value: object, says: str) -> Fact:
    return Fact(value, says, _Q, READ, Q_URL)


def _d(value: object, says: str) -> Fact:
    return Fact(value, says, _D, READ, D_URL)


def _guide(value: object, says: str, where: str) -> Fact:
    return Fact(value, says, f"{_GUIDE}, {where}", READ, D_GUIDE_URL)


FACTS: dict[str, Fact] = {
    # --- AW2725Q, Dell's product page -------------------------------------
    "q_name": _q("Alienware 27 4K QD-OLED Gaming Monitor - AW2725Q", "Alienware 27 4K QD-OLED Gaming Monitor - AW2725Q"),
    "q_viewable_in": _q(26.7, 'Viewable Screen Size 26.7"'),
    "q_width_px": _q(3840, "Maximum Preset Resolution 3840 x 2160 at 240Hz"),
    "q_height_px": _q(2160, "Maximum Preset Resolution 3840 x 2160 at 240Hz"),
    "q_hz": _q(240, "Standard Refresh Rate 240 Hz"),
    "q_vrr": _q((48, 240), "Vertical Frequency 48 Hz to 240 Hz - DisplayPort 1.4; 48 Hz to 240 Hz - HDMI 2.1"),
    "q_pitch_mm": _q(0.153, "Pixel Pitch 0.15300 mm x 0.15300 mm"),
    "q_ppi": _q(166, "Pixel Per Inch (PPI) 166"),
    "q_gtg_ms": _q(0.03, "Response Time Details 0.03 ms GTG"),
    "q_panel": _q("QD-OLED", "Panel Technology Quantum Dot OLED"),
    "q_brightness": _q((250, 1000), "Brightness 250 Nit; Brightness (Peak) 1000 Nit"),
    "q_gamut": _q("99% DCI-P3", "Color Gamut 99% DCI-P3 (CIE 1976)"),
    "q_colours": _q("1.07 billion", "Color Supported 1.07 Billion Colors"),
    "q_hdr": _q("DisplayHDR True Black 400, Dolby Vision", "Features: Dolby Vision; VESA DisplayHDR True Black 400"),
    "q_sync": _q(
        "G-SYNC Compatible, FreeSync Premium Pro, VESA AdaptiveSync",
        "Tearing Prevention Technology AMD FreeSync Premium Pro/NVIDIA G-Sync Compatible/VESA Adaptive Sync",
    ),
    "q_dp": _q(
        "1 x DisplayPort 1.4, DSC",
        "1 DisplayPort 1.4 (HDCP 1.4 & 2.3) port (Supports up to 3840 x 2160, 240 Hz, DSC, HDR)",
    ),
    "q_hdmi": _q(
        "2 x HDMI 2.1 FRL",
        "2 HDMI ports (HDCP 1.4 & 2.3) (Supports up to 3840 x 2160, 240 Hz, FRL, HDR, VRR as per specified in "
        "HDMI 2.1) (including one HDMI 2.1 FRL with eARC/ARC - to support Dolby ATMOS signal pass-through)",
    ),
    "q_usb": _q(
        "1 up, 3 x USB-A and 1 x USB-C (15 W) down, 5 Gb/s",
        "1 USB 5Gbps Type-B upstream port; 3 USB 5Gbps Type-A downstream ports; 1 USB-C 5Gbps downstream port "
        "(Power Delivery up to 15 W)",
    ),
    "q_operating_w": _q(39.4, "Operating Power Consumption 39.40 W"),
    "q_standby_w": _q(0.5, "Standby Power Consumption 500 mW"),
    "q_max_w": _q(190.0, "Maximum Power Consumption 190 W"),
    "q_price_usd": _q(799.99, "Dell Price $799.99, with Add to Cart; Estimated Value $899.99, Save $100.00"),
    "q_stack": _q(
        ("Anti-reflective Film", "Quantum Dot Light Emitting Layer", "Blue Self Emitting Layer",
         "Oxide Backplane", "Graphite Film Heatsink"),
        "Graphite Film Heatsink; Oxide Backplane; Blue Self Emitting Layer; Quantum Dot Light Emitting Layer; "
        "Anti-reflective Film",
    ),
    "q_graphite": _q(
        "graphite sheet against burn-in",
        "An enhanced anti-burn-in AI algorithm coupled with an anti-burn-in graphite sheet protects your screen "
        "from unwanted burn-in and is backed by a 3-year warranty",
    ),
    "q_ventilation": _q(
        "360-degree ventilation",
        "Optimal ventilation: Integrated 360-degree ventilation between panel and back housing for better performance",
    ),
    "q_warranty": _q(
        "3 years, Advanced Exchange, burn-in included",
        "3 Years Limited Hardware and Advanced Exchanged Service; Advanced Exchange Service: if, after remote "
        "diagnosis, a monitor replacement becomes necessary, it will be shipped to you the next business day "
        "(Includes OLED burn-in)",
    ),
    "q_weight": _q(
        (4.30, 6.79),
        "Weight without stand and cables: 9.48 lb (4.30 kg); Weight with stand and cables: 14.97 lb (6.79 kg)",
    ),
    "q_vesa": _q("100 x 100", "VESA Mount Standard 100 x 100"),
    # --- AW2725D, Dell's product page -------------------------------------
    "d_name": _d("Alienware 27 280Hz QD-OLED Gaming Monitor - AW2725D", "Alienware 27 280Hz QD-OLED Gaming Monitor - AW2725D"),
    "d_viewable_in": _d(26.7, 'Viewable Screen Size 26.7"'),
    "d_width_px": _d(2560, "Maximum Preset Resolution 2560 x 1440 at 280Hz"),
    "d_height_px": _d(1440, "Maximum Preset Resolution 2560 x 1440 at 280Hz"),
    "d_hz": _d(280, "Standard Refresh Rate 280 Hz"),
    "d_pitch_mm": _d(0.2292, "Pixel Pitch 0.22920 mm x 0.22920 mm"),
    "d_ppi": _d(111, "Pixel Per Inch (PPI) 111"),
    "d_gtg_ms": _d(0.03, "Response Time Details 0.03 ms GTG"),
    "d_panel": _d("QD-OLED", "Panel Technology Quantum Dot OLED"),
    "d_gamut": _d("99.3% DCI-P3", "Color Gamut 99.3% DCI-P3 (CIE 1976)"),
    "d_dp": _d(
        "1 x DisplayPort 1.4, DSC",
        "1 DisplayPort 1.4 (HDCP 1.4 & 2.3) port (Supports up to QHD 2560 x 1440, 280 Hz, HDR, DSC, VRR)",
    ),
    "d_hdmi": _d(
        "2 x HDMI 2.1 FRL, 10 bit",
        "2 HDMI ports (HDCP 1.4 & 2.3) (Supports up to QHD 2560 x 1440, 280 Hz, 10 bit, FRL, HDR, VRR as per "
        "specified in HDMI 2.1)",
    ),
    "d_operating_w": _d(25.3, "Operating Power Consumption 25.30 W"),
    "d_max_w": _d(120.0, "Maximum Power Consumption 120 W"),
    "d_price_usd": _d(549.99, "Dell Price $549.99, with Add to Cart and no notice that it is unavailable"),
    "d_graphite": _d(
        "graphite film heatsink",
        "An advanced anti-burn-in AI algorithm, combined with a graphite film heatsink, ensures optimized pixel "
        "performance and protects your screen from unwanted burn-in",
    ),
    "d_weight": _d((3.92, 6.35), "Without stand: 8.64 lb (3.92 kg); With stand: 14.00 lb (6.35 kg)"),
    "d_vesa": _d("100 x 100", "VESA Mount Standard 100 x 100"),
    # --- AW2725D, Dell's User's Guide (a retailer's copy, in Polish) -------
    "d_clock_mhz": _guide(
        1258.75,
        "Preset display modes, DisplayPort and HDMI: 2560 x 1440, 462.776 kHz, 279.961 Hz, pixel clock 1258.75 MHz",
        "tables 7 and 8",
    ),
    "d_line_khz": _guide(462.776, "2560 x 1440, horizontal frequency 462.776 kHz, vertical 279.961 Hz", "table 7"),
    "d_dsc_menu": _guide(
        "DSC on by default, DisplayPort only",
        "DSC: selects the DSC setting; the default is On. Note: this function is available only for the DP input",
        "menu, Display",
    ),
    "d_power_conditions": _guide(
        "25.3 W on mode (EU 2019/2021); 120 W at maximum brightness with every USB port loaded",
        "0.3 W (off mode); 0.5 W (standby); 25.3 W (on mode), per EU 2019/2021 and 2019/2013; 120 W (maximum), "
        "at maximum brightness and contrast with maximum load on all USB ports; 24.16 W (Pon), Energy Star method",
        "table 9",
    ),
    "d_brightness": _guide(
        (250, 1000),
        "White luminance 250 cd/m2 (typical); 1000 cd/m2 (HDR peak at 3% APL)",
        "table 5",
    ),
    "d_fan": _guide(
        "has a fan",
        "Fan test: a 20-second fan test; the fan speed is about 2150 rpm",
        "troubleshooting",
    ),
}


@dataclass(frozen=True)
class Panel:
    """What the model needs of one monitor: its grid, its pitch, its refresh."""

    id: str
    model: str
    name: str
    width_px: int
    height_px: int
    hz: int
    pitch_mm: float
    ppi: int
    gtg_ms: float
    operating_w: float
    max_w: float
    price_usd: float
    url: str

    @property
    def pixels(self) -> int:
        return self.width_px * self.height_px

    @property
    def width_mm(self) -> float:
        return self.width_px * self.pitch_mm


def _panel(pid: str, model: str, key: str, url: str) -> Panel:
    f = lambda name: FACTS[f"{key}_{name}"].value  # noqa: E731
    return Panel(
        id=pid, model=model, name=str(f("name")),
        width_px=int(f("width_px")), height_px=int(f("height_px")), hz=int(f("hz")),
        pitch_mm=float(f("pitch_mm")), ppi=int(f("ppi")), gtg_ms=float(f("gtg_ms")),
        operating_w=float(f("operating_w")), max_w=float(f("max_w")),
        price_usd=float(f("price_usd")), url=url,
    )


AW2725Q = _panel("aw2725q", "AW2725Q", "q", Q_URL)
AW2725D = _panel("aw2725d", "AW2725D", "d", D_URL)
PROFILES: dict[str, Panel] = {p.id: p for p in (AW2725Q, AW2725D)}
