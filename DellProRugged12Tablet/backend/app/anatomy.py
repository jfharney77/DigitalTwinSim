"""Heat map for the Dell Pro Rugged 12 Tablet, annotated.

Regions in a 100 x 64 space, stylised: a mental model of where the heat
comes from and how it leaves, not a board layout. The drawing makes the
argument in space. The sun sits above the tablet and the air below it,
both outside the shell. The shell (the sunlit face, the back and the two
sealed edges) closes a box around every part that makes heat: panel,
processor, blower, platform and both batteries. Nothing inside touches the
outside air, so every watt inside has to cross the shell to leave.
"""

from __future__ import annotations

from .constants import SKIN_LIMIT_C
from .leveling import L
from .models import BoardRegion, SourceLink, Stat, TabletAnatomy

SOURCES = [
    SourceLink(
        label="Dell UK: Dell Pro Rugged 12 Tablet (RA02260) product page",
        url="https://www.dell.com/en-uk/shop/laptops-2-in-1-pcs/dell-pro-rugged-12-tablet/spd/dell-pro-ra02260-rugged-tablet/xcto_ra02260_emea",
    ),
    SourceLink(
        label="ServeTheHome: Dell Pro Rugged 12 Tablet review",
        url="https://www.servethehome.com/dell-pro-rugged-12-tablet-review-the-resilient-road-warrior/",
    ),
    SourceLink(
        label="StorageReview: Dell Pro Rugged 10 and 12 review",
        url="https://www.storagereview.com/review/dell-pro-rugged-10-12-review-purpose-built-tablets-for-harsh-edge-environments",
    ),
    SourceLink(
        label="Intel: Core Ultra 5 processor 236V specifications",
        url="https://www.intel.com/content/www/us/en/products/sku/240959/intel-core-ultra-5-processor-236v-8m-cache-up-to-4-70-ghz/specifications.html",
    ),
]

ANATOMY = TabletAnatomy(
    id="pro-rugged-12-tablet",
    name="Dell Pro Rugged 12 Tablet · a sealed shell in the sun",
    vendor="Dell Technologies",
    form_factor="12-inch rugged tablet, IP66, 301 x 208 x 29.6 mm, from 1.31 kg",
    generation="RA02260, Intel Core Ultra 200V (Lunar Lake)",
    year=2026,
    width=100,
    height=64,
    overview=L(
        novice=(
            "This is the Dell Pro Rugged 12 Tablet, a tough tablet for people who "
            "work outdoors: utility crews, soldiers, inspectors. It is sealed so "
            "tightly that dust cannot get in and it survives powerful jets of water. "
            "That seal has a cost the twin is about. A normal laptop pulls outside "
            "air through itself to cool down. This tablet cannot, so every bit of "
            "heat made inside it has to soak out through its outer skin. In direct "
            "sun three things heat that one skin at once: the sunlight landing on "
            "it, the screen's backlight running bright enough to read in the glare, "
            "and the processor. When the skin gets as hot as a hand should hold, "
            "either the screen or the processor has to give."
        ),
        plain=(
            "A 12-inch rugged tablet sealed to IP66: dust-tight and protected "
            "against powerful water jets. No outside air passes through the "
            "electronics, so all the heat they make leaves through the outer "
            "surface. In direct sun that surface also absorbs sunlight, and the "
            "1,200-nit screen has to run near full brightness to stay readable. "
            "Sun, screen and processor share one heat budget, and when the shell "
            "reaches its limit one of the two you control gives way."
        ),
        standard=(
            "The Dell Pro Rugged 12 Tablet (RA02260): a 12-inch IP66 tablet with a "
            "1,200-nit touch screen and an Intel Core Ultra 200V processor. IP66 "
            "means dust-tight and protected against powerful water jets, so no "
            "outside air passes through the electronics; ServeTheHome reports a "
            "blower, sealed off from the rest of the system, that moves heat to "
            "the shell. Whatever happens inside, every watt leaves through the outer "
            "surface by convection and radiation. In direct sun the same surface "
            "absorbs tens of watts, and readability needs most of the panel's 1,200 "
            "nits. The sun, the screen and the processor draw on one budget, and "
            "the twin shows which gives way at the skin limit under two policies."
        ),
        technical=(
            "RA02260: 12-inch 1920 x 1200 panel at 1,200 nits, Core Ultra 5 236V "
            "(17 W base, 37 W max turbo, 8 W minimum assured), IP66, MIL-STD-810H, "
            "-29 to 63 °C operating. Sealed blower (ServeTheHome). Modelled as one "
            "lumped shell: P_in + α·A_face·G = h·A·ΔT + εσA(T_s⁴ − T_a⁴), with a "
            "skin-limit allocator choosing between backlight and processor watts."
        ),
        expert=(
            "Sealed IP66 shell as the only heat path: solar + backlight + SoC "
            "against h·A·ΔT + εσA·ΔT⁴, skin-limited, two allocation policies."
        ),
    ),
    regions=[
        BoardRegion(
            id="sun", kind="environment", label="Sun on the face", x=2, y=1, w=96, h=6,
            description=(
                "Sunlight on the screen face. The twin uses 500 W/m² on the face as "
                "it is held, tilted away from square to the sun (an estimate; clear "
                "midday sun square-on is closer to 1,000 W/m²), and an absorptance "
                "of 0.8 (an estimate), so the face takes in about 25 W, twice what "
                "the processor asks for."
            ),
        ),
        BoardRegion(
            id="face", kind="shell", label="Sunlit face · glass and bezel", x=6, y=9, w=88, h=5,
            description=(
                "The front of the shell: cover glass over the panel and a dark "
                "bezel. It is the face that takes the sun and the face the worker "
                "reads, and it sheds heat like every other face of the box."
            ),
        ),
        BoardRegion(
            id="edge-left", kind="seal", label="Sealed edge", x=1, y=9, w=4, h=46,
            description=(
                "A sealed edge. The ports (two Thunderbolt 4, one USB 3.2 Gen 1 with "
                "PowerShare, a headset jack, optional top and side bays) sit behind "
                "covers, and nothing lets outside air into the electronics."
            ),
        ),
        BoardRegion(
            id="panel", kind="display", label="Panel + backlight · 1,200 nits", x=7, y=16, w=40, h=12,
            description=(
                "The 12-inch touch panel, rated 1,200 nits (Dell). The backlight's "
                "watts become heat inside the shell; the twin uses a panel efficacy "
                "of 22 lumens per watt (an estimate), which puts full brightness at "
                "about 7.2 W."
            ),
        ),
        BoardRegion(
            id="soc", kind="cpu", label="Core Ultra 5 236V", x=49, y=16, w=20, h=12,
            description=(
                "Intel Core Ultra 5 236V: 17 W base power, 37 W maximum turbo, 8 W "
                "minimum assured, 100 °C maximum operating temperature (Intel). The "
                "field application asks for 12 W (illustrative); the twin never cuts "
                "it below 8 W."
            ),
        ),
        BoardRegion(
            id="blower", kind="fan", label="Sealed blower", x=71, y=16, w=22, h=12,
            description=(
                "ServeTheHome reports a blower fan sealed off from the rest of the "
                "system. The twin folds it into the shell's effective convection "
                "coefficient: it moves heat to the surface faster, and the surface "
                "still has to shed it."
            ),
        ),
        BoardRegion(
            id="pack-main", kind="battery", label="Battery · 35.6 Wh", x=7, y=31, w=26, h=14,
            description=(
                "The 2-cell 35.6 Wh battery (Dell). Reviews describe both packs as "
                "hot-swappable."
            ),
        ),
        BoardRegion(
            id="pack-second", kind="battery", label="Second battery · 35.6 Wh", x=35, y=31, w=26, h=14,
            description=(
                "The secondary 2-cell 35.6 Wh battery, a listed option on Dell's "
                "page; the twin's shift carries both, 71.2 Wh in all."
            ),
        ),
        BoardRegion(
            id="platform", kind="platform", label="Memory, SSD, radios", x=63, y=31, w=30, h=14,
            description=(
                "Everything else that draws power: memory, SSD, Wi-Fi and the "
                "optional mobile broadband. The twin holds it at 3 W (illustrative)."
            ),
        ),
        BoardRegion(
            id="edge-right", kind="seal", label="Sealed edge", x=95, y=9, w=4, h=46,
            description=(
                "The other sealed edge. With every edge closed, the shell is the "
                "only way out for heat."
            ),
        ),
        BoardRegion(
            id="back", kind="shell", label="Back shell", x=6, y=48, w=88, h=7,
            description=(
                f"The back of the shell. Together the six faces of the 301 x 208 x "
                f"29.6 mm box are about 0.155 m² of surface, and that area, the air "
                f"and the {SKIN_LIMIT_C.value:.0f} °C skin limit (an estimate) set how "
                f"many watts can leave."
            ),
        ),
        BoardRegion(
            id="air", kind="environment", label="Air: convection and radiation", x=2, y=57, w=96, h=6,
            description=(
                "The surroundings. Heat leaves the shell by convection, h·A·(T_s − T_a), "
                "with h an estimate for still cab air, a breeze or rain, and by "
                "radiation, εσA(T_s⁴ − T_a⁴), with ε = 0.9 (an estimate)."
            ),
        ),
    ],
    stats=[
        Stat(label="Model", value="Dell Pro Rugged 12 Tablet, RA02260 (Dell UK)"),
        Stat(label="Sealing", value="IP66 (ServeTheHome, StorageReview); MIL-STD-810H; 4 ft drops"),
        Stat(label="Operating temperature", value="-29 to 63 °C (ServeTheHome, StorageReview)"),
        Stat(label="Display", value="12 in, FHD+ (1920 x 1200 per StorageReview), 1,200 nits, touch, anti-glare (Dell)"),
        Stat(label="Processor", value="Core Ultra 5 236V: 17 W base, 37 W turbo, 8 W minimum assured (Intel)"),
        Stat(label="Batteries", value="2-cell 35.6 Wh, second 35.6 Wh optional (Dell); hot-swappable (reviews)"),
        Stat(label="Cooling", value="Sealed blower (ServeTheHome); Dell's page does not say"),
        Stat(label="Size · weight", value="301 x 208 x 29.6 mm · from 1.31 kg (Dell)"),
        Stat(label="Thermal policy", value="Not published; the twin shows screen-first and clock-first"),
    ],
    sources=SOURCES,
)

SHIFT_INTRO_TITLE = L(
    novice="A field shift on a tablet that cannot breathe",
    standard="A field shift on a sealed tablet",
    expert="Sealed-shell shift",
)

SHIFT_INTRO = L(
    novice=(
        "Follow one afternoon of a field worker's tablet: in the truck, in the "
        "shade, out in direct summer sun, through a rain shower and back. The "
        "tablet is sealed, so all its heat leaves through its skin. Watch the "
        "skin temperature, the screen brightness and the processor's watts, and "
        "see what has to give when the sun joins in."
    ),
    standard=(
        "One afternoon in five stretches, each at the steady state the shell "
        "settles to. Every watt from the sun, the backlight and the processor "
        "leaves through the same 0.155 m² of surface. Shade binds nothing; in "
        "direct sun the skin limit binds and the policy decides what gives. "
        "Switch the policy to see the other choice."
    ),
    expert=(
        "Five steady states of one lumped shell; skin-limited allocation between "
        "backlight and SoC under two policies."
    ),
)
