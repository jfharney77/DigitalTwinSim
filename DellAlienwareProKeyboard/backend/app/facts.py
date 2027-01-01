"""What the keyboard twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Hours on one charge.
DARK_HOURS = 798         #: 2.4 GHz radio, lights off
BLUETOOTH_HOURS = 1800   #: Bluetooth, lights off
HALF_HOURS = 72          #: 2.4 GHz radio, lights as delivered, which is half brightness
FULL_HOURS = 30          #: 2.4 GHz radio, full brightness, measured in a review

#: Illustrative: how long somebody plays in a week.
WEEK_HOURS = 40

_UK = ("Alienware Pro Wireless Gaming Keyboard, Dell's British shop", "https://www.dell.com/en-uk/shop/aw-pro-wl-gaming-kbd/apd/545-BBFQ/pc-accessories")
_HELP = ("Alienware Pro Wireless Gaming Keyboard, Usage and Troubleshooting Guide",
         "https://www.dell.com/support/kbdoc/en-ca/000221444/alienware-pro-wireless-gaming-keyboard-usage-and-troubleing-guide?lang=en")
_POWERUP = ("TechPowerUp, review of the Alienware Pro Wireless keyboard", "https://techpowerup.com/review/alienware-pro-wireless-gaming-keyboard/6.html")
_REVIEWED = ("Reviewed, Alienware Pro Wireless Gaming Keyboard", "https://reviewed.com/gaming/content/alienware-pro-wireless-gaming-keyboard-review")

FACTS = [
    from_dell("\"Up to 72 hours of battery life with the default lighting and up to 798 hours with RGB off over a 2.4GHz connection.\" RGB is the name for the coloured lights.", *_UK, "2026-12-30"),
    from_dell("Up to 1,800 hours over Bluetooth with the lights off. A table on the same page says 2 months, which is a little less.", *_UK, "2026-12-30"),
    from_dell("The lights have 10 steps of brightness, and the keyboard is delivered at step 5. Over Bluetooth it can switch between three devices.", *_HELP, "2026-12-30"),
    from_dell("It can be used by radio at 2.4 GHz, over Bluetooth or on a USB cable. The battery charges at 2.5 to 7.5 W. It cost £188.41 with tax in Britain in late December.", *_UK, "2026-12-30"),
    from_dell("By radio and on the cable it reports to the computer 1,000 times a second.", *_UK, "2026-12-30"),
    from_other("About 30 hours at full brightness and about 65 to 70 at half, over 2.4 GHz. Charging takes 2 to 3 hours. The lights go out after a while without typing, as delivered.",
               *_POWERUP, "2026-12-30"),
    from_other("The 72 hours are at half brightness.", *_REVIEWED, "2026-12-30"),
    from_other("Over Bluetooth with lights the reviewer expects about 40 hours at full brightness and nearly 100 at half. That is more than this twin's sum would give, so the twin gives no figure for lights over Bluetooth.",
               *_POWERUP, "2026-12-30"),
    worked_out("An hour with the lights takes 1/72 of the battery and an hour without takes 1/798. The difference is the light. In 40 hours that is 55.6% against 5.0%, so 50.6% went into light: 91% of all "
               "that was used. This assumes that radio and keys take the same with the lights on. How large the battery is was not found, and the sum doesn't need it."),
    from_other("Bluetooth reports to the computer at most 125 times a second. A 2.4 GHz radio can do up to 8,000.",
               "KeebsForAll, 2.4 GHz wireless protocols", "https://keebsforall.com/en-ca/blog/2-4ghz-wireless-protocols-what-you-need-to-know", "2026-12-31"),
    from_dell("An office keyboard of Dell's, in the set KM5221W, runs for up to 36 months on two AAA cells.",
               "Dell Pro Wireless Keyboard and Mouse KM5221W data sheet", "https://www.delltechnologies.com/asset/en-in/products/electronics-and-accessories/technical-support/dell-pro-wireless-keyboard-and-mouse-km5221w-data-sheet.pdf", "2026-12-31"),
    illustrative("40 hours of play in a week, and lights that are out for half of the time."),
    illustrative("The two people on the use-case page."),
]

#: What was built differently from product_specs/DellAlienwareProKeyboard.md, and why.
CHANGES = [
    "The signature step is the week with the lights on, where the wide pipe can be seen, and not the week without them. So the spec's question can be asked before the picture answers it. Switching the lights off is "
    "the next step.",
    "That the lights go out by themselves is settled: a review says that the keyboard is delivered that way. After how many minutes was not found.",
    "The panel for your own numbers leaves out Bluetooth, because the review's figures for lights over Bluetooth don't agree with the sum.",
]
