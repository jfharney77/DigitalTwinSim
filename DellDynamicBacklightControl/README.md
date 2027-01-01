# DellDynamicBacklightControl

A twin of Dynamic Backlight Control. Its one idea: **A laptop screen that turns down the lamp behind a dark picture and opens the picture wider, so it looks the same: one small white window needs the whole lamp again, and the screen seems to breathe.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellDynamicBacklightControl.md`](../product_specs/DellDynamicBacklightControl.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellDynamicBacklightControl        # backend :8425, frontend :5598
```

Trace endpoint: `GET /api/lamp-and-blind` (7 steps, the last 5 of them the act, `lamp-and-blind`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `same-picture-half-the-lamp` (`#tour/same-picture-half-the-lamp`); the beat before it, `light-for-nothing`, carries the question.

## The act

The light the lamp could give, in parts. The rows add to the last column on every step.

| Step | Label | Reaches your eye | Swallowed by the shutters | Never made | All of it |
|---|---|---|---|---|---|
| 2 | A white page | 100 | 0 | 0 | 100 |
| 3 | A dark film, without the control | 20 | 80 | 0 | 100 |
| 4 | The same film, with the control | 20 | 30 | 50 | 100 |
| 5 | A small white window opens | 21.5 | 28.5 | 50 | 100 |
| 6 | The lamp has caught up | 24 | 76 | 0 | 100 |

Under the map the reader sets "Dynamic Backlight Control" (2 choices) and "Bright places of the film" (3 choices) and "White window" (5 choices). The page looks up one of 30 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Dynamic Backlight Control changes the brightness of the display according to what is on the screen, to save energy. Dell says it is working as designed and recommends leaving it on. [Dell article 000125391, XPS 9343, 9350, 9360, 9370 and 9365 2-in-1 LCD brightness issues](https://www.dell.com/support/kbdoc/en-us/000125391/problemer-med-lysstyrke-p%C3%A5-xps-9343-9350-9360-9370-og-9365-2-i-1-lcd?lang=en), read 2027-01-01.
- It is noticed most on plain white areas and on screens that mix dark and plain white. [Dell article 000125391, XPS 9343, 9350, 9360, 9370 and 9365 2-in-1 LCD brightness issues](https://www.dell.com/support/kbdoc/en-us/000125391/problemer-med-lysstyrke-p%C3%A5-xps-9343-9350-9360-9370-og-9365-2-i-1-lcd?lang=en), read 2027-01-01.
- On the XPS 13 9370 it can be turned off in the BIOS, under Video. On the 9350, 9360 and 9365 with the finer QHD+ screen it takes a tool from Dell's support. [Dell article 000125391, XPS 9343, 9350, 9360, 9370 and 9365 2-in-1 LCD brightness issues](https://www.dell.com/support/kbdoc/en-us/000125391/problemer-med-lysstyrke-p%C3%A5-xps-9343-9350-9360-9370-og-9365-2-i-1-lcd?lang=en), read 2027-01-01.
- It "cannot be modified or turned off on FHD display panels", the plainer screens of these models. [Dell article 000125391, XPS 9343, 9350, 9360, 9370 and 9365 2-in-1 LCD brightness issues](https://www.dell.com/support/kbdoc/en-us/000125391/problemer-med-lysstyrke-p%C3%A5-xps-9343-9350-9360-9370-og-9365-2-i-1-lcd?lang=en), read 2027-01-01.
- Intel's graphics have a function of their own, Display Power Saving Technology, with the same effect and a switch in Intel's own program. [Dell article 000135009, LCD brightness constantly changing with Intel Display Power Setting enabled](https://www.dell.com/support/kbdoc/en-au/000135009/lcd-brightness-constantly-changing-with-intel-display-power-setting-enabled), read 2027-01-01.

**Read elsewhere**

- How such functions work: the backlight is lowered, and the contrast of single pixels is raised to make up for it. [Microsoft Learn, Windows hardware design, display brightness](https://learn.microsoft.com/en-us/previous-versions/windows/hardware/design/dn613995%28v=vs.85%29?redirectedfrom=MSDN), read 2027-01-01.
- Windows 11 has such a control on some PCs: Settings, System, Display, Brightness, "Change brightness based on content", with Off, Always and On Battery Only. Sudden changes can be distracting, it says. [Microsoft Support, Content adaptive brightness control in Windows](https://support.microsoft.com/windows/content-adaptive-brightness-control-in-windows-292d1f7f-9e02-4b37-a9c8-dab3e1727e78), read 2027-01-01.
- For its own function Intel claims 70% less power for the backlight while a DVD plays. This is a maker's figure, and no figure for Dell's function was found. [Wikipedia, Intel Display Power Saving Technology](https://en.wikipedia.org/wiki/Intel_Display_Power_Saving_Technology), read 2027-01-01.

**Worked out from those**

- Without the function, 100 parts leave the lamp and 20 reach the eye. With the lamp at half, the same 20 arrive and 50 are never made. A white window on 5 squares adds 4 to what should arrive and calls for the whole lamp.
- That the shutters open wider as the lamp goes down is how Microsoft describes such functions. Dell's article speaks only of the brightness and doesn't say how its own function treats the picture.

**Chosen for this example**

- A screen of 100 squares and a lamp of 100 parts. The film has 40 squares at half brightness, and the rest are black. The white window covers 5 squares.
- Left out: what the shutters and filters of a real screen swallow even when they are wide open. How quickly the lamp follows was not stated, so the page gives no time.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec had from memory that the shutters open wider when the lamp is lower. A page by Microsoft describes such functions in this way, and the twin cites it and says that Dell's article doesn't go into it.
- Added that Windows 11 has a switch of its own for this, because Dell's article ends with the XPS 13 9370. Which of today's Dell laptops have Dell's own function was not found.
- Added Intel's claim of 70% for its own function, with its source, as the only figure found. Dell's article gives none.
- The article's text names the XPS 9350, 9360, 9365 and 9370. The 9343 stands only in its title.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- all the light the lamp could give is the total on every step
- the film is what the facts say
- the picture is the same with and without the control
- the window is gray first and then costs the whole saving
- any white at all leaves nothing to save

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
