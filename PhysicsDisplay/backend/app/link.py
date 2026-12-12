"""The link budget, computed not asserted (DCI-062). Pure module.

``link_budget()`` compares a video mode's raw active-pixel rate with what a
link can carry after its line coding. It counts active pixels only: blanking
adds to the real stream, so a ratio under 1 here means "fits before
blanking", not "fits". Whether an input actually compresses (Display Stream
Compression, DSC) at a mode is Dell's statement to make, not the twin's
inference: ``INPUTS`` records, per class and input, the exact wording read
from Dell's product page, and the UI prints "DSC" only where that wording
says so.

Payloads (line-coding overhead only, before packet and protocol overhead):

* DisplayPort 1.4, HBR3: 4 lanes × 8.1 Gb/s × 8b/10b = 25.92 Gb/s.
* HDMI 2.1 FRL: 4 lanes × 12 Gb/s × 16b/18b = 42.67 Gb/s.
* A Thunderbolt 4 port's DisplayPort tunnel carries a DisplayPort 1.4
  stream, so it is held to the DisplayPort 1.4 payload.
"""

from __future__ import annotations

from typing import Literal

from twinkit.models import CamelModel

LinkId = Literal["dp14", "hdmi21-frl", "tb4-dp"]

# (lanes, Gb/s per lane, coding efficiency, display name)
LINKS: dict[str, tuple[int, float, float, str]] = {
    "dp14": (4, 8.1, 8 / 10, "DisplayPort 1.4 (HBR3, 4 lanes, 8b/10b)"),
    "hdmi21-frl": (4, 12.0, 16 / 18, "HDMI 2.1 FRL (4 × 12 Gb/s, 16b/18b)"),
    "tb4-dp": (4, 8.1, 8 / 10, "Thunderbolt 4 DisplayPort 1.4 tunnel"),
}


class LinkBudget(CamelModel):
    link: str
    link_name: str
    raw_gbps: float       # active pixels only, before blanking
    payload_gbps: float   # after line coding
    ratio: float          # raw ÷ payload; above 1 cannot travel uncompressed


def link_budget(width: int, height: int, hz: float, bpc: int,
                link: str) -> LinkBudget:
    """Active-pixel rate of a mode against one link's payload rate.

    ``bpc`` is bits per colour component; three components per pixel
    (RGB / 4:4:4)."""
    lanes, per_lane, coding, name = LINKS[link]
    raw = width * height * hz * bpc * 3 / 1e9
    payload = lanes * per_lane * coding
    return LinkBudget(
        link=link, link_name=name, raw_gbps=round(raw, 2),
        payload_gbps=round(payload, 2), ratio=round(raw / payload, 3),
    )


class InputReadout(CamelModel):
    input: str
    link: str
    budget_8bit: LinkBudget
    budget_10bit: LinkBudget
    dell_says: str          # the page's wording for this input, verbatim
    dsc_stated: bool        # True only where that wording names DSC
    verdict: str


class InputsResponse(CamelModel):
    model: str
    mode: str
    width: int
    height: int
    hz: float
    source_url: str
    read_on: str
    inputs: list[InputReadout]
    note: str


U4025QW_URL = "https://www.dell.com/en-us/shop/dell-ultrasharp-40-curved-thunderbolt-hub-monitor-u4025qw/apd/210-bmdp/monitors-monitor-accessories"  # noqa: E501
U2725QE_URL = "https://www.dell.com/en-us/shop/dell-ultrasharp-27-4k-thunderbolt-hub-monitor-u2725qe/apd/210-bqtl/monitors-monitor-accessories"  # noqa: E501

# class -> (mode, width, height, hz, url, [(input, link, Dell's words, DSC named)])
_INPUTS: dict[str, tuple[str, int, int, float, str,
                         list[tuple[str, str, str, bool]]]] = {
    "ipsblack-40": ("5120 × 2160 at 120 Hz", 5120, 2160, 120.0, U4025QW_URL, [
        ("DisplayPort 1.4", "dp14",
         "1 x DP 1.4 (HDCP 2.3) (Support up to 5120 x 2160 120Hz, HDR, DSC)",
         True),
        ("Thunderbolt 4 upstream", "tb4-dp",
         "1 x Thunderbolt 4 (Up to 140W EPR) (Alternate mode with DisplayPort "
         "1.4, ...)", False),
        ("HDMI 2.1", "hdmi21-frl",
         "1 x HDMI (supports up to 5K2K 5120 x 2160 120Hz FRL, HDR Static "
         "Metadata, VRR as per specified in HDMI 2.1.)", False),
    ]),
    "ipsblack-27als": ("3840 × 2160 at 120 Hz", 3840, 2160, 120.0, U2725QE_URL, [
        ("Thunderbolt 4 upstream", "tb4-dp",
         "1 Thunderbolt 4 upstream port (DP1.4 (HDCP 2.2) with DSC support, "
         "PD: Up to 140W EPR , 2/4 Lanes switching)", True),
    ]),
}


def _verdict(b10: LinkBudget, b8: LinkBudget, dsc: bool) -> str:
    if b8.ratio > 1:
        fit = ("Raw pixels exceed the link's payload at 8 and 10 bits per "
               "colour, before blanking: this mode cannot travel uncompressed.")
    elif b10.ratio > 1:
        fit = ("Raw pixels fit at 8 bits but not at 10 bits per colour, "
               "before blanking.")
    else:
        fit = ("Raw pixels fit under the payload at 10 bits per colour before "
               "blanking; whether they fit after blanking depends on the "
               "timing, which the page does not give.")
    said = (" Dell's page names DSC for this input." if dsc
            else " Dell does not state whether this input compresses.")
    return fit + said


def inputs_for(model: str) -> InputsResponse | None:
    """The inputs strip for one panel class, or None if the class has none
    recorded (the two original classes)."""
    if model not in _INPUTS:
        return None
    mode, w, h, hz, url, rows = _INPUTS[model]
    out = []
    for name, link, words, dsc in rows:
        b8 = link_budget(w, h, hz, 8, link)
        b10 = link_budget(w, h, hz, 10, link)
        out.append(InputReadout(input=name, link=link, budget_8bit=b8,
                                budget_10bit=b10, dell_says=words,
                                dsc_stated=dsc, verdict=_verdict(b10, b8, dsc)))
    return InputsResponse(
        model=model, mode=mode, width=w, height=h, hz=hz, source_url=url,
        read_on="2026-12-10", inputs=out,
        note=("Active pixels only, three colour components per pixel; "
              "blanking adds to the real stream. 'DSC' appears only where "
              "Dell's page names it for that input."),
    )
