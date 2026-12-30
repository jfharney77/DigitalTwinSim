"""What the Dell Pro 24 All-in-One Plus twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Dell's figures.
PANEL_W = 15.18
SUPPLY_W = 160
INPUT_PIXELS = (1920, 1080)

#: The invented day at a reception desk, in hours.
DAY_H = 10
OWN_H = 5
GUEST_H = 4

_BACK = ("Owner's Manual, back panel",
         "https://www.dell.com/support/manuals/en-bb/dell-pro-qb24250-aio/dell-pro-24-aio-plus-qb24250-owners-manual/back-panel?guid=guid-74b249f9-16e7-40fb-a4cf-330db006722e&lang=en-us")
_BOTTOM = ("Owner's Manual, bottom view",
           "https://www.dell.com/support/manuals/en-bb/dell-pro-qb24250-aio/dell-pro-24-aio-plus-qb24250-owners-manual/bottom?guid=guid-d377e1f1-1d6e-45b5-a40c-ef9521a9e303&lang=en-us")
_DISPLAY = ("Owner's Manual, display",
            "https://www.dell.com/support/manuals/en-bb/dell-pro-qb24250-aio/dell-pro-24-aio-plus-qb24250-owners-manual/display?guid=guid-73e1ca36-2dcd-41d4-b0bd-abbae75a1deb&lang=en-us")
_POWER = ("Owner's Manual, power ratings",
          "https://www.dell.com/support/manuals/en-bb/dell-pro-qb24250-aio/dell-pro-24-aio-plus-qb24250-owners-manual/power-ratings?guid=guid-2c403374-a387-4716-b099-c1ac5b566c0e&lang=en-us")
_SHOP = ("Dell Pro 24 All-in-One Plus, Dell shop", "https://www.dell.com/en-us/shop/desktop-computers/dell-pro-24-all-in-one-plus-desktop/spd/dell-pro-qb24250-aio")
_OLD_7400 = ("Dell Community, an OptiPlex 7400 All-in-One as a laptop's screen",
             "https://www.dell.com/community/en/conversations/optiplex-desktops/can-dell-optiplex-7400-all-in-one-can-be-used-as-an-external-monitor-for-a-laptop/65b3dcb6a45eef362cabc8bd")
_OLD_7460 = ("Dell Community, OptiPlex 7460 HDMI input without boot device",
             "https://www.dell.com/community/en/conversations/optiplex-desktops/optiplex-7460-hdmi-input-without-boot-device/647f8bb3f4ccf8a8debd6bb7")

FACTS = [
    from_dell("Port 1 on the back is an \"HDMI-in 1.4 FHD/HDCP 1.4 port\", for a \"gaming console, Blu-ray player, or other HDMI-out enabled device\".", *_BACK, "2026-12-30"),
    from_dell("Button 7 on the bottom edge: \"Press to switch display input to and from the device connected to the HDMI-in port on the back panel.\"", *_BOTTOM, "2026-12-30"),
    from_dell(f"The panel is 1,920 x 1,080. It draws at most {PANEL_W} W, or 17.26 W with touch.", *_DISPLAY, "2026-12-30"),
    from_dell("A power supply of 160 W or 240 W is built in.", *_POWER, "2026-12-30"),
    from_dell("$2,247 with a Core Ultra 5 235, on a stored copy of the page from 2026-12-30. That copy carried a \"Sold Out\" label and Buy buttons at the same time.", *_SHOP, "2026-12-30"),
    from_other("On an older Dell all-in-one, the OptiPlex 7400, the microphone, speaker and camera \"will not work during external monitor mode\", says a reply on Dell's forum.",
               *_OLD_7400, "2026-12-30"),
    from_other("On an older one, the OptiPlex 7460, an owner turned off the drives and \"the input switching button no longer functions\". An even older model still switched. "
               "Dell's staff gave no answer there.", *_OLD_7460, "2026-12-30"),
    worked_out("The keyboard, mouse, camera and touch stay with the computer inside. HDMI-in is the only way in that the manual lists, and no page read mentions a way to pass "
               "them on. No QB24250 was tried."),
    illustrative("The reception desk, its ten-hour day, and how it is shared."),
]

#: What was built differently from product_specs/DellPro24AllInOnePlus.md, and why.
CHANGES = [
    "The spec's last step had the screen working on in year eight, after its computer was retired. No page says the input works with the computer off or without a working drive, and an "
    "owner of an older model found that the button then did nothing. The step is gone. In its place the twin says to plan for a dark screen until someone has tried it.",
    "The title keeps the first half only: the screen is lent at the press of a button. Nothing in the twin says that it outlives the computer.",
    "The spec asked whether sound follows the picture. The only answer found is about an older model, where the speakers, microphone and camera do not work for the guest. The twin quotes "
    "it as that.",
    "The spec's question about the keyboard is asked before the button is pressed, because the shared rules want it on the beat before the signature step.",
    "The shop page of 2026-12-30 said both Sold Out and Buy Now. Dell does not call the machine retired on any page read. Check that it can still be ordered.",
]
