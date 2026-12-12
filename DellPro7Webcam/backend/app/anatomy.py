"""Map of the Dell Pro 7 Webcam 4K (WB726) and the call around it.

A functional side view, left to right in the order light travels: the room
and a lamp, the face, the f/2.0 lens, the STARVIS sensor, the image
processor, USB-C, the computer. The microphones and Windows Hello sit beside
the processor because Dell lists them; how Windows Hello senses presence is
not published, so the block claims only what Dell's page says. Geometry is a
mental model, not a drawing of the product.
"""

from __future__ import annotations

from .leveling import L
from .models import CamAnatomy, CamRegion, SourceLink, Stat

PRODUCT_PAGE = "https://www.dell.com/en-us/shop/dell-pro-7-webcam-4k-wb726/apd/319-bbmt"
TELEDYNE = "https://www.teledynevisionsolutions.com/learn/learning-center/machine-vision/exmor-r--starvis/"

SOURCES = [
    SourceLink(label="Dell US: Dell Pro 7 Webcam 4K UHD with 60fps (WB726)", url=PRODUCT_PAGE),
    SourceLink(label="Teledyne Vision Solutions: Exmor R and STARVIS explained", url=TELEDYNE),
]

_NP = " Not published by Dell: the twin's value is illustrative."

ANATOMY = CamAnatomy(
    id="pro-7-webcam-wb726",
    name="Dell Pro 7 Webcam 4K · WB726 · a photon budget",
    vendor="Dell Technologies",
    form_factor="USB-C webcam with a USB-A converter, 2 m cable, 8.48 oz (Dell)",
    generation="WB726, Sony STARVIS CMOS, 4K UHD at up to 60 fps",
    year=2026,
    width=100,
    height=56,
    overview=L(
        novice=(
            "This is the Dell Pro 7 Webcam, a 4K camera that sits on top of a monitor. Every "
            "picture it takes is made only from the light that reaches each tiny light-catching "
            "spot on its sensor while the picture is being taken. At 60 pictures a second, each "
            "one can catch light for at most a sixtieth of a second. In a bright room that is "
            "plenty. As the room gets dark, there is not enough light to go round, the camera "
            "turns its brightness up, and the picture turns grainy. The twin follows one call "
            "through a sunset to show when that happens and what helps."
        ),
        standard=(
            "The Dell Pro 7 Webcam 4K (WB726): a Sony STARVIS CMOS sensor behind an f/2.0 lens "
            "with a 90° field of view, 4K UHD, Full HD and HD at 30 or 60 fps, Smart DOL-HDR, "
            "Smart Auto Exposure and autofocus (Dell). Each frame keeps only the light that lands "
            "on a pixel during its exposure, and at 60 fps that exposure is at most 16.7 ms. Shot "
            "noise is the square root of the electrons counted, so as the room darkens SNR falls, "
            "and below some lux 4K at 60 fps shows more noise than 1080p at 30. Dell does not "
            "publish the sensor's size, pitch, QE or read noise; those values are illustrative."
        ),
        expert=(
            "WB726: STARVIS CMOS, f/2.0, 90°, 2160/1080/720 at 30/60. n = E·ρT/4N²·A·b·t·Φ·QE, "
            "t ≤ 1/fps; SNR = n/√(n + b r²). Sensor figures illustrative."
        ),
    ),
    regions=[
        CamRegion(
            id="room", label="Room light (sunset)", kind="environment", x=3, y=4, w=20, h=12,
            description="The light on the face falls from 400 to 15 lux over the hour. Illustrative room.",
        ),
        CamRegion(
            id="lamp", label="Desk lamp", kind="environment", x=3, y=19, w=20, h=9,
            description="Adds 200 lux on the face when switched on. Illustrative lamp.",
        ),
        CamRegion(
            id="face", label="The face (ρ 0.25)", kind="subject", x=3, y=32, w=20, h=20,
            description="Reflects a quarter of the light back toward the lens. Illustrative reflectance.",
        ),
        CamRegion(
            id="lens", label="Lens · f/2.0 · 90°", kind="optics", x=28, y=18, w=10, h=22,
            description="Dell's maximum aperture f/2.0 and 90° field of view. Sensor lux = scene lux · ρ · T / (4 N²); transmission 0.9 is illustrative.",
        ),
        CamRegion(
            id="sensor", label="STARVIS CMOS sensor", kind="sensor", x=42, y=14, w=14, h=30,
            description=(
                "Sony STARVIS (Dell), a back-illuminated Exmor R family designation (Teledyne). "
                "3840 x 2160 at up to 60 fps (Dell). Pitch 1.45 µm, QE 0.7 and read noise 2 e- are "
                "the twin's." + _NP
            ),
        ),
        CamRegion(
            id="isp", label="Image processor · auto exposure · HDR", kind="processor", x=60, y=14, w=16, h=18,
            description=(
                "Smart Auto Exposure, Smart AWB, Smart DOL-HDR, autofocus and AI framing (Dell). The "
                "twin's auto exposure lengthens the exposure to the frame time, then adds gain."
            ),
        ),
        CamRegion(
            id="mic", label="Microphones", kind="audio", x=60, y=35, w=7, h=9,
            description="Dell lists microphone pickup up to 3 m. Not part of the photon budget.",
        ),
        CamRegion(
            id="hello", label="Windows Hello", kind="security", x=69, y=35, w=7, h=9,
            description="Windows Hello compatible (Dell). How presence is sensed is not published; the twin claims nothing more.",
        ),
        CamRegion(
            id="usb", label="USB-C · 2 m", kind="interface", x=80, y=14, w=6, h=30,
            description="USB-C host interface with a USB-A converter (Dell). The USB version is not stated on the page.",
        ),
        CamRegion(
            id="host", label="Computer on the call", kind="host", x=89, y=8, w=9, h=42,
            description="Receives the frames. Chooses the mode in its camera settings.",
        ),
    ],
    stats=[
        Stat(label="Sensor", value="Sony STARVIS CMOS (Dell); size not published"),
        Stat(label="Resolution", value="3840 x 2160 at up to 60 fps (Dell)"),
        Stat(label="Modes", value="4K UHD, Full HD, HD at 30 or 60 fps (Dell)"),
        Stat(label="Lens", value="f/2.0, 90° field of view (Dell)"),
        Stat(label="Price", value="$199.99 (Dell US, 2026-12-10)"),
        Stat(label="Frame time at 60 fps", value="16.7 ms (computed)"),
    ],
    sources=SOURCES,
)

INTRO_TITLE = L(
    novice="A call through a sunset",
    standard="Photons per pixel, one call through a sunset",
    expert="Photon budget",
)

INTRO = L(
    novice=(
        "One video call, one hour, minute by minute, while the room gets darker. Watch the clarity "
        "score, SNR. In 4K at 60 frames a second it starts clean and ends grainy. Pick another "
        "scenario to switch to Full HD at 30, turn on a lamp, or turn on HDR halfway through. The "
        "sensor figures are the twin's guesses: Dell does not publish them."
    ),
    standard=(
        "One hour-long call, in one-minute ticks, as the light on the face falls from 400 to 15 lux. "
        "In 2160p60 the exposure is already at its 16.7 ms limit, SNR falls below 20 at minute 7 and "
        "below 10 at minute 31. The other scenarios switch to 1080p30, light a lamp or turn on DOL-HDR "
        "at minute 30. Sensor figures are illustrative; the ratios between modes are not."
    ),
    expert="400→15 lx over 60 min. 2160p60 frame-limited throughout; SNR 20 at min 7, 10 at min 31.",
)
