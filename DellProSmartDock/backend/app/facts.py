"""What the Dell Pro Smart Dock (SD25) twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: Dell's seven firmware parts, in seconds, as timed from a PC.
FIRMWARE_S = {"Display hub (MST)": 15, "USB hub, Gen 2, second": 13, "USB hub, Gen 1": 31, "USB hub, Gen 2, first": 15,
              "Remote management (RMM)": 156, "Embedded controller (EC)": 14, "Power delivery (PD)": 28}
DOCK_S = sum(FIRMWARE_S.values())

#: The invented building.
DOCKS = 1000
ENROLLED = 900
MISSED = 20

_SHOP = ("Dell Pro Smart Dock SD25, Dell shop", "https://www.dell.com/en-us/shop/dell-pro-smart-dock-sd25/apd/210-brqc/docks")
_VIDEO = ("How to Update the Dell Pro Smart Docks, Dell support video",
          "https://www.dell.com/support/contents/en-us/videos/videoplayer/how-to-update-the-dell-pro-smart-docks/6372064757112")
_ENROL = ("Dell article 000502283, enrol a dock through a PC",
          "https://www.dell.com/support/kbdoc/en-us/000502283/how-to-enroll-a-dell-pro-smart-dock-using-dell-device-management-console")
_ZTP = ("Dell article 000501776, zero-touch provisioning of a smart dock",
        "https://www.dell.com/support/kbdoc/nl-be/000501776/smart-dock-zero-touch-provisioning-configureren?lang=en")
_BLOG = ("Smart or Wired Docks: A Practical Guide for IT, Dell",
         "https://www.dell.com/en-us/blog/smart-or-wired-docks-a-practical-guide-for-it/")
_TIMES = ("SD25 Administrator's Guide, approximate firmware update duration",
          "https://www.dell.com/support/manuals/en-us/dell-pro-sd25-dock/sd25_adminguide/approximate-firmware-update-duration?guid=guid-12a64f7d-bd53-4d35-8287-48e44d4814dd&lang=en-us")
_SPECS = ("SD25 User's Guide, product specifications",
          "https://www.dell.com/support/manuals/en-us/sd25/sd25_usersguide/product-specifications?guid=guid-a939eb05-2705-41e6-8720-d9fba1cab5ba&lang=en-us")
_BACK = ("SD25 User's Guide, back",
         "https://www.dell.com/support/manuals/en-us/sd25/sd25_usersguide/back?guid=guid-1ef7c4ef-4586-4d1a-9582-581adacb55ed&lang=en-us")

FACTS = [
    from_dell("Dell's console \"configures, deploys, and updates smart docks over Wi-Fi\". The dock cost $299.99 on a stored copy of the page from 2026-12-16.", *_SHOP, "2026-12-30"),
    from_dell("Updates run by policy, when a dock checks in or on a schedule, \"without a connected PC\".", *_VIDEO, "2026-12-27"),
    from_dell("Enrolling through a PC: the console needs a Wi-Fi policy first, the PC must be registered and run two Dell programs, and the dock is cabled "
              "to it. Without the Wi-Fi policy the dock stays pending.", *_ENROL, "2026-12-30"),
    from_dell("The firewall must let three things out: UDP 123 to a time server, and TCP 443 to two Dell addresses.", *_ENROL, "2026-12-30"),
    from_dell("Enrolling without a PC: on a network whose DHCP or DNS has been set up for it, an Ethernet cable and a restart are enough. The dock then "
              "fetches its Wi-Fi settings. The light on top turns solid white when it is done.", *_ZTP, "2026-12-30"),
    from_dell("A smart dock can be updated \"even if the laptop is powered off or away from the dock\". A wired dock gets updates \"when the laptop is "
              "connected and powered on\", and suits places that restrict Wi-Fi.", *_BLOG, "2026-12-30"),
    from_dell("Seven firmware parts take 15, 13, 31, 15, 156, 14 and 28 seconds. Measured from a Latitude 5400, \"for reference only\".", *_TIMES, "2026-12-30"),
    from_dell("180 W adapter. Up to 130 W to a Dell laptop and 96 W to others. Up to four displays. 2.5 Gb/s Ethernet.", *_SPECS, "2026-12-27"),
    from_dell("The ports on the back: HDMI 2.1, two DisplayPort 1.4, one USB-C with display, USB-A, Ethernet and the power socket.", *_BACK, "2026-12-30"),
    worked_out(f"The seven figures add to {DOCK_S} seconds, 4 minutes 32 seconds a dock. One laptop doing {DOCKS:,} docks one after another needs "
               f"{DOCKS * DOCK_S / 3600:.1f} hours, before anyone walks between desks."),
    worked_out("Dell's table calls the longest part \"Dell Dock RMM\" and doesn't spell it out. The twin reads it as the remote management part."),
    illustrative("1,000 docks, 900 of them enrolled in the first week, and 20 that did not answer on the night. In the panel, docks that do not answer stay "
                 "undone, and laptops left on their docks are spread evenly over the desks."),
]

#: What was built differently from product_specs/DellProSmartDock.md, and why.
CHANGES = [
    "The spec says each dock must meet a registered PC once. Dell also has a second way in, zero-touch provisioning: a network cable, on a network prepared "
    "for it. The twin shows both, the third ledger row is called \"Someone has to go there\", and the tour's question asks about a dock that has met neither.",
    "The spec left open whether plain docks have a radio of their own. Dell's guide for IT now says that a wired dock is updated while a laptop is connected and "
    "switched on, so step 4 rests on that page. The twin says wired dock and names no model.",
    "How long an update takes over the air is still not published. Dell's seconds are from a PC, and the twin says so.",
    "What happens when someone docks in the middle of an update was not found, and the twin does not say.",
]
