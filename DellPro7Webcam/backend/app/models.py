"""Data models for the Dell Pro 7 Webcam 4K (WB726) twin.

snake_case in Python, camelCase over the wire. The subject is one hour-long
call through a sunset: the room darkens, auto exposure lengthens the
exposure until it hits the frame time, and after that only more light, a
lower frame rate or more sensor pixels per output pixel buy signal-to-noise.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_serializer

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "environment",  # the room light and the lamp
    "subject",      # the face the camera looks at
    "optics",       # the f/2.0 lens
    "sensor",       # the STARVIS CMOS sensor
    "processor",    # auto exposure, AWB, HDR, framing
    "audio",        # the microphones
    "security",     # Windows Hello, as Dell lists it
    "interface",    # USB-C
    "host",         # the computer on the call
]

CallPhase = Literal["join", "daylight", "dusk", "evening", "end"]

Mode = Literal["2160p60", "2160p30", "1080p60", "1080p30", "720p60", "720p30"]

MODES: tuple[str, ...] = ("2160p60", "2160p30", "1080p60", "1080p30", "720p60", "720p30")

#: The camera's Anti Flicker setting: off, or the mains frequency it is set to.
AntiFlicker = Literal["off", "50", "60"]


class Photo(CamelModel):
    src: str
    alt: str
    credit: str
    license: str
    source_url: str


class CamRegion(CamelModel):
    id: str
    label: str
    kind: RegionKind
    x: float
    y: float
    w: float
    h: float
    description: str
    photo: Photo | None = None


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class CamAnatomy(CamelModel):
    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[CamRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class ModeSwitch(CamelModel):
    minute: int = Field(ge=0, le=60)
    mode: Mode


class Scenario(CamelModel):
    """A reader's call: the starting mode, up to three mode switches, the
    lamp, HDR, how long the call lasts, and the Anti Flicker setting, which
    is on or off for the whole call. ``off`` is left off the wire."""

    mode: Mode = "2160p60"
    switches: list[ModeSwitch] = Field(default_factory=list, max_length=3)
    lamp_on_minute: int | None = camel("lampOnMinute", default=None, ge=0, le=60)
    hdr_on_minute: int | None = camel("hdrOnMinute", default=None, ge=0, le=60)
    call_minutes: int = camel("callMinutes", default=60, ge=0, le=60)
    anti_flicker: AntiFlicker = camel("antiFlicker", default="off")

    @model_serializer(mode="wrap")
    def _omit_anti_flicker_off(self, handler):
        data = handler(self)
        if self.anti_flicker == "off":
            data.pop("antiFlicker", None)
            data.pop("anti_flicker", None)
        return data


class CallState(CamelModel):
    """One minute of the call; pure data the renderer consumes."""

    step: int
    phase: CallPhase
    label: str
    description: str
    active_regions: list[str]

    minute: int
    mode: Mode
    fps: int
    output_height_px: int = camel("outputHeightPx")
    sensor_pixels_per_output: int = camel("sensorPixelsPerOutput")
    hdr: bool
    lamp: bool
    room_lux: float = camel("roomLux")
    scene_lux: float = camel("sceneLux")
    sensor_lux: float = camel("sensorLux")
    frame_time_ms: float = camel("frameTimeMs")
    exposure_ms: float = camel("exposureMs")
    exposure_limit_ms: float = camel("exposureLimitMs")
    frame_time_limited: bool = camel("frameTimeLimited")
    gain_db: float = camel("gainDb")
    electrons: float
    shot_noise_e: float = camel("shotNoiseE")
    read_noise_e: float = camel("readNoiseE")
    snr: float
    # What each mode would show at this lux and this HDR setting: the curves
    # the active mode rides.
    snr_2160p60: float = camel("snr2160p60")
    snr_2160p30: float = camel("snr2160p30")
    snr_1080p30: float = camel("snr1080p30")
    snr_720p30: float = camel("snr720p30")
    min_snr_so_far: float = camel("minSnrSoFar")
    output_megapixels: float = camel("outputMegapixels")
    elapsed_seconds: int = camel("elapsedSeconds")
    cycle_cost: int = 1
    # Present only when Anti Flicker is on; left off the wire otherwise.
    anti_flicker: AntiFlicker | None = camel("antiFlicker", default=None)
    flicker_period_ms: float | None = camel("flickerPeriodMs", default=None)
    #: True when the exposure is shorter than one flicker period.
    banding: bool | None = None
    #: The active mode's SNR at the same light with the setting off.
    snr_flicker_off: float | None = camel("snrFlickerOff", default=None)

    @model_serializer(mode="wrap")
    def _omit_flicker_fields(self, handler):
        data = handler(self)
        if self.anti_flicker is None:
            for key in (
                "antiFlicker", "anti_flicker", "flickerPeriodMs", "flicker_period_ms",
                "banding", "snrFlickerOff", "snr_flicker_off",
            ):
                data.pop(key, None)
        return data


class ScenarioInfo(CamelModel):
    id: str
    title: str
    summary: str


class FrameRow(CamelModel):
    """One row of the photon-budget table: a room and a mode."""

    lux: float
    mode: Mode
    exposure_ms: float = camel("exposureMs")
    electrons: float
    snr: float


class CallResponse(CamelModel):
    trace: list[CallState]
    viz: Viz | None = None
    scenario: str
    inputs: Scenario
    table: list[FrameRow]
    intro_title: str = ""
    intro: str = ""


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    region_ids: list[str] = Field(default_factory=list)
    options: list[CatalogOption]


class UseCaseItem(CamelModel):
    category_id: str
    option_id: str
    qty: int
    rationale: str


class UseCase(CamelModel):
    id: str
    title: str
    summary: str
    narrative: list[str]
    config: list[UseCaseItem]
    outcomes: list[Stat] = Field(default_factory=list)


class Explain(CamelModel):
    """One equation the lab tests, with the prose that explains it."""

    id: str
    title: str
    equation: str
    explanation: str
