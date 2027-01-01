"""What the SE2726HGS twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Dell's times from one grey to another, in milliseconds, by the name in the monitor's menu.
FAST_MS, SUPER_FAST_MS, EXTREME_MS, EXTREME_BEST_MS = 5.0, 3.0, 1.0, 0.5
HZ, OFFICE_HZ = 240, 60
SECOND_MS = 1000

_SHOP = ("Dell shop page, SE2726HGS", "https://www.dell.com/en-us/shop/p/APD/210-BVNC/")
_GUIDE = ("Dell SE2426HGS/SE2726HGS User's Guide, January 2026, a copy on a monitor shop's site",
          "https://4k-monitors.ru/upload/iblock/de2/mznmcwirxqxdinuv20kdo61y80fwo9at.pdf")
_SISTER = ("Dell user's guide pages for the SE2726HG, a copy in a distributor's catalog", "https://katalog.atcomp.cz/katalog/D-M-SE2726HG/se2726hg-monitor.pdf")
_PRESS = ("Gizmochina, Dell SE2726HGS and SE2726HG", "https://www.gizmochina.com/2026/02/18/dell-se2726hgs-se2726hg-240hz-gaming-monitors/")
_OVER = ("Blur Busters, LCD overdrive artifacts", "https://www.blurbusters.com/faq/lcd-overdrive-artifact")
_TFT = ("TFTCentral, Response time", "https://tftcentral.co.uk/articles/response_time")
_GURU = ("Guru3D, two 27-inch 240 Hz IPS monitors", "https://www.guru3d.com/story/dell-targets-esports-budgets-with-two-27inch-240-hz-ips-monitors/")

FACTS = [
    from_dell("27 inches, 1,920 × 1,080 at 240 Hz, 300 cd/m², FreeSync Premium, two HDMI ports and one DisplayPort 1.4. $169.99, and marked as currently unavailable in "
              "the copy of the page from 21 December 2026.", *_SHOP, "2026-12-30"),
    from_dell("Times from grey to grey: \"5 ms GTG (Fast)\", \"3 ms GTG (Super Fast)\", \"1 ms GTG (Extreme Mode)\", and 0.5 ms with no name beside it.", *_SHOP, "2026-12-30"),
    from_other("The menu has three settings: \"Fast, Super Fast or Extreme\". Extreme has two figures. 1 ms is what the setting can achieve, and 0.5 ms \"is the minimum response "
               "time\". It \"may cause minor visual artifacts\".", *_GUIDE, "2026-12-30"),
    from_other("The sister model SE2726HG, the same screen on a simpler stand, has an IPS panel lit from the edge, accepts 48 to 240 pictures a second, carries the same four times, and names 60 a second as "
               "the default over every socket.",
               *_SISTER, "2026-12-30"),
    from_other("5 ms in the standard setting and 0.5 ms in Extreme. The two models differ in the stand.", *_PRESS, "2026-12-30"),
    from_other("Hard-pushing settings often leave marks of their own in the picture, so they should be tried for each game.", *_GURU, "2026-12-30"),
    worked_out("1,000 ms divided by 240 is 4.17 ms for each picture. In a second a point turns for 240 × 3 = 720 ms with Super Fast, 240 with Extreme and 120 at Extreme's best. With Fast it "
               "would need 1,200, and there are only 1,000. In 4.17 of 5 ms it gets 83% of the way."),
    from_other("Pushed too hard, a point overshoots its final colour and comes back, which shows as a seam beside moving things, also called inverse ghosting.", *_OVER, "2026-12-31"),
    from_other("The time a maker names is \"only the best case\". Other changes take longer. This was written about monitors in general.", *_TFT, "2026-12-31"),
    illustrative("Every point changes with every picture, which is the worst case, and it turns at an even speed. A real one starts fast and creeps to its end."),
    illustrative("The words for the shadow and the seam, which nobody measured for this twin, and the two buyers on the use-case page."),
]

#: What was built differently from product_specs/DellSE2726HGS.md, and why.
CHANGES = [
    "The spec has a knob with four positions. The user's guide names three settings, Fast, Super Fast and Extreme, and gives Extreme two figures: 1 ms, and 0.5 ms as the least it "
    "reaches. The map has three, and 0.5 ms is Extreme on its best change. That also settles which name goes with which time.",
    "The guide was read in a copy on a shop's site, because Dell's own manual page for this model was not found. "
    "Only the shop vouches for the copy. Its names and times agree with Dell's own shop page.",
    "The setting that the monitor is delivered with is still open: the guide names no default.",
    "No measured times for this monitor were found, and the repo's own physics of turning crystals isn't ready to use, so the point turns at an even speed and the page says so.",
]
