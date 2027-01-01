"""What there is to choose around a P2425E, and what each choice does to the lines."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("shape", "Shape of the glass", "The choice this twin is about.", "Both are 1,920 dots wide and sold as 24 inches", ["flat-glass", "tall-glass"],
             option("sixteen-ten", "1,200 lines, P2425E", "120 lines more for a table or a page.", "A film leaves them black."),
             option("sixteen-nine", "1,080 lines, P2425H", "The shape of a film.", "Dell's British page showed it for £134.32 in December, without stock and without the USB-C hub.")),
    category("letters", "Size of the letters", "Set in the computer, for menus and rows together.", "At about 110% the gain of the taller glass is used up", ["letters", "rows-tall"],
             option("size-100", "100%", "48 rows of a table.", "A dot is 0.270 mm, which is an ordinary size on an office desk."),
             option("size-110", "110%", "42 rows.", "As many as the flatter screen shows at 100%."),
             option("size-125", "125%", "36 rows.", "Easier on tired eyes. A larger monitor would give the rows back.")),
    category("content", "What is on the screen", "The extra lines are worth something only for some of it.", "Anything with the shape of a film gains nothing", ["tall-glass", "sheet"],
             option("tables", "Tables and mail", "Every extra line is used.", "The longer the menus, the larger the gain."),
             option("pages", "Pages of A4", "A whole page at its real size.", "It needs 1,100 lines, so the program has to hide its menus."),
             option("calls", "Shared screens", "The buttons sit below the picture.", "On the flatter screen they lie on it."),
             option("films", "Films", "Two black bars.", "Same size as on the flatter one.")),
    category("cable", "How the laptop is connected", "One cable or several.", "Up to 90 W back to the laptop over USB-C", ["laptop"],
             option("one-usb-c", "One USB-C cable", "Picture, hub and power together.", "A laptop that needs more than 90 W under load will also want its own charger."),
             option("separate", "A picture cable and a USB cable", "For a computer without a picture on USB-C.", "The laptop then has to be charged separately.")),
    category("hub", "What hangs on the monitor", "The hub is the letter E in the name.", "Everything on it goes when the cable is pulled", ["stand", "laptop"],
             option("hub-used", "Mouse, keyboard and network", "The laptop has a single cable.", "This is what the higher price is for."),
             option("hub-unused", "Nothing", "Then the hub is paid for and idle.", "Dell also has a P2425 without the USB-C hub. Its page wasn't read for this twin.")),
]
