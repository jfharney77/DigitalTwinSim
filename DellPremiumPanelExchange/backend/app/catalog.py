"""What decides whether a faulty lamp gets a buyer another monitor."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("series", "Which monitor", "The name on the box decides the list.", "Look up the exact model in Dell's article before buying", ["which-list"],
             option("ultrasharp", "UltraSharp and Dell Pro P", "No lit lamp allowed.", "Of the Pro P models, P1424H and P1425 are left out."),
             option("s-series", "Dell S from 2020, and the G series", "No lit lamp allowed.", "The older S2716DG and S2417DG allow five."),
             option("basic", "SE, IN and Dell Pro E", "Up to five lit lamps allowed.", "Cheaper to buy. Look at it on black while you can still return it to the shop."),
             option("alienware", "Alienware", "Most allow no lit lamp.", "Two models allow 2 lit ones and two large ones 12 dark ones. Check yours by name.")),
    category("fault", "Which fault", "What the list counts.", "Counted in single lamps, not in whole pixels", ["dark-picture", "white-picture"],
             option("one-lit", "One lamp always lit", "A speck in every dark picture.", "Enough on the better list."),
             option("few-dark", "One to five always dark", "Specks on a white page.", "Allowed on every list in Dell's article."),
             option("six-dark", "Six or more always dark", "Over the limit on most series.", "Two large Alienware models allow twelve."),
             option("partial", "A lamp that is partly wrong", "Less than half of it.", "Not counted as a fault.")),
    category("moment", "When it appears", "The first day or years later.", "The promise ends with the warranty", ["warranty"],
             option("first-day", "When it is unpacked", "Look at it on black and on white.", "A shop may also take back a new monitor for any reason, which is worth more here."),
             option("later", "During the warranty", "The same rule as on the first day.", "An extended warranty extends it too."),
             option("after", "After the warranty", "No claim.", "The monitor still works, with its speck.")),
    category("length", "How long the warranty runs", "One or three years on most monitors.", "The promise is as long as the warranty", ["warranty", "exchange"],
             option("as-sold", "As sold", "One or three years.", "Written in the offer."),
             option("extended", "Extended", "Bought in addition.", "The promise on lit lamps runs along with it.")),
    category("screen", "What kind of screen", "Monitors and laptops have lists of their own.", "Small laptop screens may have two lit lamps", ["one-pixel"],
             option("monitor", "A monitor", "By its series.", "The list on this page."),
             option("sharp-laptop", "A laptop of 1,600 by 900 or more", "As the better list.", "No lit lamp and up to five dark ones."),
             option("plain-laptop", "A laptop of 1,366 by 768 or less", "Two lit lamps allowed.", "And up to five faults in all.")),
]
