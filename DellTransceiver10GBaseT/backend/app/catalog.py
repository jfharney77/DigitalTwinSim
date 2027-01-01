"""What there is to choose when copper servers meet a fibre switch, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("module", "The module", "Three versions have been sold.", "Each is only for certain switches", ["module", "modules"],
             option("rate-adaptive", "1/10GBASE-T, rate-adaptive", "407-BDDF, $1,019.", "The one to ask for now. It can settle on a lower speed with the other end."),
             option("os9", "10GBASE-T for OS9", "407-BCWZ, $1,089.", "Only for switches with the older software, such as the S4048-ON."),
             option("gen35", "10GBASE-T, Gen3.5", "407-BDCY.", "One large shop stopped selling it in November 2025.")),
    category("length", "Length of the cable", "The figure this twin is about.", "30 m at 10 Gb/s", ["tray-near", "tray-far", "reach-module"],
             option("same-row", "Up to 30 m", "The next racks.", "The full 10 Gb/s on Cat 6A."),
             option("across-hall", "30 to 100 m", "The other side of the hall.", "Only 1 Gb/s is promised with the module."),
             option("another-floor", "Over 100 m", "Another floor or building.", "Too long for copper of any kind. Take glass.")),
    category("cable", "Kind of cable", "The copper between the two sockets.", "The 30 m are for Cat 6A", ["tray-near", "tray-far"],
             option("cat6a", "Cat 6A or Cat 7", "What the module is made for.", "30 m at 10 Gb/s."),
             option("older", "An older cable", "Often already in the building.", "Dell's sheet names it only for 1 Gb/s.")),
    category("far-servers", "Servers beyond 30 m", "What to do about them.", "Costs a card and a cable for each server", ["rack-4", "rack-5", "rack-6"],
             option("fibre-card", "A network card for glass", "Reaches the whole hall.", "A new card, a new cable and a module for glass at the switch."),
             option("live-with-1g", "Leave them at 1 Gb/s", "Enough for some work.", "Ask first whether the switch and its software allow 1 Gb/s in that cage."),
             option("move-closer", "Move the rack", "Costs only an afternoon.", "The cable gets shorter, and nothing has to be bought.")),
    category("switch-kind", "Kind of switch", "Where the copper sockets are.", "A switch has cages or sockets on most of its ports", ["switch", "reach-socket"],
             option("fibre-switch", "A switch with cages", "Any mix of glass and copper, module by module.", "Every copper port costs one module."),
             option("copper-switch", "A switch with copper sockets", "Such as the S4348T-ON.", "100 m from every socket. Worth its price when most servers have copper.")),
    category("heat", "Heat in the cages", "Copper at this speed is hard work.", "2.4 W for each module, and a limit for each switch", ["watts", "switch"],
             option("a-few", "A few modules", "Little to think about.", "Three modules draw about 7 W."),
             option("many", "Many modules", "Ask Dell for the limit first.", "Dell says that power may limit how many fit, and gives no number. Another maker allows every second cage.")),
]
