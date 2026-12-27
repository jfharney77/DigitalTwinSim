"""The HDR window curve (TI-032): achievable nits against the share of the
screen that is bright. Pure data built from the engine at import."""

from __future__ import annotations

from .engine import CLASS_KEYS, NO_HDR_CLASSES, class_value, hdr_window
from .leveling import L
from .models import HdrWindow, HdrWindowClass, HdrWindowPoint

LIT_PCTS = range(2, 101)


def _curve(model: str, dimming: bool) -> list[HdrWindowPoint]:
    out = []
    for pct in LIT_PCTS:
        nits, watts, limited = hdr_window(model, pct, dimming)
        out.append(HdrWindowPoint(lit_pct=pct, nits=round(nits, 1),
                                  backlight_w=round(watts, 2), limited=limited))
    return out


HDR_WINDOW = HdrWindow(
    estimated=True,
    note=L(
        novice=(
            "A monitor's headline brightness is measured on a small bright "
            "patch. Light up more of the screen and the backlight reaches the "
            "most power this simulator allows it, so the whole picture has to "
            "be a little dimmer. That limit is our own estimate. Dell gives no "
            "full-screen figure for this monitor, and its product page quotes "
            "a reviewer who says it stays at 1000 nits across the whole "
            "screen, so the real one may do better than this line."
        ),
        standard=(
            "Estimate. The model caps mini-LED backlight power at the VESA "
            "DisplayHDR 1000 long-duration minimum (600 nits full screen), so "
            "1000 nits holds up to a 60% window. Dell publishes no sustained "
            "full-screen figure; its product page quotes a PetaPixel review "
            "saying 1000 nits sustained, in which case there is no roll-off. "
            "Dimming off holds HDR at the SDR level, which is the model's "
            "choice."
        ),
        expert=(
            "Est.: ceiling = VESA DHDR1000 long-duration floor (600 cd/m²), "
            "knee at 60% window. No Dell sustained spec; a PetaPixel quote on "
            "Dell's page says 1000 sustained. Dimming off: SDR-capped (model)."
        ),
    ),
    classes=[
        HdrWindowClass(
            model=model,
            peak_nits=class_value(model, "nits"),
            ceiling_w=class_value(model, "ceiling"),
            dimming_on=_curve(model, True),
            dimming_off=_curve(model, False) if model == "miniled-32" else None,
        )
        for model in CLASS_KEYS if model not in NO_HDR_CLASSES
    ],
)
