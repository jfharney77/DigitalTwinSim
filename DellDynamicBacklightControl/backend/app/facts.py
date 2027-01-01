"""What the Dynamic Backlight Control twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: A screen of a hundred squares and a lamp that can give a hundred parts of light.
SQUARES = 100
LAMP_MAX = 100
#: The dark film: a moon over a mountain. X is a bright place, a dot is black.
FILM = (".XX.......",
        "XXXX..X.X.",
        "XXXX......",
        ".XX.......",
        "..........",
        "....XX....",
        "...XXXX...",
        "..XXXXXX..",
        ".XXXXXXXX.",
        "XXXXXX....")
#: How bright the film's bright places are, on a scale to 100.
FILM_BRIGHT = 50
#: The small white window: these squares, as (row, first column, last column).
WINDOW = (1, 5, 9)

_DBC = ("Dell article 000125391, XPS 9343, 9350, 9360, 9370 and 9365 2-in-1 LCD brightness issues",
        "https://www.dell.com/support/kbdoc/en-us/000125391/problemer-med-lysstyrke-p%C3%A5-xps-9343-9350-9360-9370-og-9365-2-i-1-lcd?lang=en")
_DPST = ("Dell article 000135009, LCD brightness constantly changing with Intel Display Power Setting enabled",
         "https://www.dell.com/support/kbdoc/en-au/000135009/lcd-brightness-constantly-changing-with-intel-display-power-setting-enabled")
_MS = ("Microsoft Learn, Windows hardware design, display brightness", "https://learn.microsoft.com/en-us/previous-versions/windows/hardware/design/dn613995%28v=vs.85%29?redirectedfrom=MSDN")
_WIN = ("Microsoft Support, Content adaptive brightness control in Windows",
        "https://support.microsoft.com/windows/content-adaptive-brightness-control-in-windows-292d1f7f-9e02-4b37-a9c8-dab3e1727e78")
_WIKI = ("Wikipedia, Intel Display Power Saving Technology", "https://en.wikipedia.org/wiki/Intel_Display_Power_Saving_Technology")

FACTS = [
    from_dell("Dynamic Backlight Control changes the brightness of the display according to what is on the screen, to save energy. Dell says it is working as designed and recommends leaving it on.", *_DBC, "2027-01-01"),
    from_dell("It is noticed most on plain white areas and on screens that mix dark and plain white.", *_DBC, "2027-01-01"),
    from_dell("On the XPS 13 9370 it can be turned off in the BIOS, under Video. On the 9350, 9360 and 9365 with the finer QHD+ screen it takes a tool from Dell's support.", *_DBC, "2027-01-01"),
    from_dell("It \"cannot be modified or turned off on FHD display panels\", the plainer screens of these models.", *_DBC, "2027-01-01"),
    from_dell("Intel's graphics have a function of their own, Display Power Saving Technology, with the same effect and a switch in Intel's own program.", *_DPST, "2027-01-01"),
    from_other("How such functions work: the backlight is lowered, and the contrast of single pixels is raised to make up for it.", *_MS, "2027-01-01"),
    from_other("Windows 11 has such a control on some PCs: Settings, System, Display, Brightness, \"Change brightness based on content\", with Off, Always and On Battery Only. Sudden changes can be distracting, it says.", *_WIN, "2027-01-01"),
    from_other("For its own function Intel claims 70% less power for the backlight while a DVD plays. This is a maker's figure, and no figure for Dell's function was found.", *_WIKI, "2027-01-01"),
    illustrative("A screen of 100 squares and a lamp of 100 parts. The film has 40 squares at half brightness, and the rest are black. The white window covers 5 squares."),
    worked_out("Without the function, 100 parts leave the lamp and 20 reach the eye. With the lamp at half, the same 20 arrive and 50 are never made. A white window on 5 squares adds 4 to what should arrive and calls for the whole lamp."),
    worked_out("That the shutters open wider as the lamp goes down is how Microsoft describes such functions. Dell's article speaks only of the brightness and doesn't say how its own function treats the picture."),
    illustrative("Left out: what the shutters and filters of a real screen swallow even when they are wide open. How quickly the lamp follows was not stated, so the page gives no time."),
]

#: What was built differently from product_specs/DellDynamicBacklightControl.md, and why.
CHANGES = [
    "The spec had from memory that the shutters open wider when the lamp is lower. A page by Microsoft describes such functions in this way, and the twin cites it and says that Dell's article doesn't go into it.",
    "Added that Windows 11 has a switch of its own for this, because Dell's article ends with the XPS 13 9370. Which of today's Dell laptops have Dell's own function was not found.",
    "Added Intel's claim of 70% for its own function, with its source, as the only figure found. Dell's article gives none.",
    "The article's text names the XPS 9350, 9360, 9365 and 9370. The 9343 stands only in its title.",
]
