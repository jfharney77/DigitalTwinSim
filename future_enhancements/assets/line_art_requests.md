# Line-art permission requests

The figures this repo would like to reproduce from vendor manuals, listed so the request is one email. Nothing on this list is in the repo. Until a written permission is recorded here, the twins show their own redraws (spec 08), which need no permission and say what they are.

**Status on 2026-12-03:** no request has been sent and no permission is held. The address to write to has not been confirmed: Dell's manuals carry a copyright notice and no permissions contact. Find the contact before sending, and do not guess one.

## Figures read and wanted

Read from the PDF on Dell's document CDN on 2026-12-03. Figure numbers, captions and pages are as printed in that revision.

**Manual:** *Dell PowerStore Hardware Information Guide for PowerStore 1000, 1200, 3000, 3200, 5000, 5200, 7000, 9000, and 9200*, Version 5.x, October 2026, Rev. A13.
<https://dl.dell.com/topicspdf/pwrstr-hwg_en-us.pdf>

| Figure | Caption as printed | Page | Wanted for | Redraw shipped |
|---|---|---|---|---|
| 1 | Base enclosure front view | 7 | `DellPowerStore` anatomy, front tab | yes: `frontend/public/lineart/powerstore-front.svg` |
| 5 | Base enclosure rear view with hardware component locations | 10 | `DellPowerStore` anatomy, rear tab | yes: `frontend/public/lineart/powerstore-rear.svg` |
| 8 | Rear view with component locations (embedded module v2) | 13 | placing the management and service ports on the rear tab | no |
| 10 | Rear view with component locations (embedded module v3) | 15 | the same, for systems on version 4.x or later | no |

Figures 8 and 10 are vector drawings that this session could read only as text (their tables of locations), not see. The rear redraw therefore draws the embedded module as an outline and does not place its ports.

## Figures wanted but not read

Dell's support site answered HTTP 403 to every request for these manuals' pages on 2026-12-03, and no PDF of either was found on the document CDN. The figure number and page of each are unknown. Open the manual in a browser and fill in the table before sending; do not send it with blanks.

| Twin | Manual | Section | Figure and page |
|---|---|---|---|
| `DellPowerEdgeR760` | *Dell PowerEdge R760 Installation and Service Manual* <https://www.dell.com/support/manuals/en-us/oth-r760/per760_ism_pub/> | "Inside the system" (listed in the manual's contents) | not read |
| `DellAlienware` | *Alienware m18 R2 Owner's Manual* <https://www.dell.com/support/manuals/en-us/alienware-m18-r2-laptop/alienware-m18-r2-owners-manual/> | "Major components of Alienware m18 R2" (listed in a search result for Rev. A04; not opened) | not read |

One m18 R2 figure that `RESEARCH_ASSETS.md` names was opened from the CDN (`GUID-F38452E8-7029-4D53-A2F3-5FAD7313D6B4-low.jpg`, the system-board removal step). It is a retouched photograph with arrows, not line art, and is not wanted.

No redraw ships for the R760 or the Alienware. A redraw has to follow a figure somebody has looked at, and nobody has.

## The request

> Subject: Permission to reproduce four figures from the PowerStore Hardware Information Guide in a free teaching tool
>
> We maintain DigitalTwinSim, a free, non-commercial teaching tool that explains how data-centre hardware works through interactive diagrams. We would like to show the following figures from *Dell PowerStore Hardware Information Guide for PowerStore 1000, 1200, 3000, 3200, 5000, 5200, 7000, 9000, and 9200* (Version 5.x, October 2026, Rev. A13) beside our own diagram of the same enclosure:
>
> - Figure 1, "Base enclosure front view", page 7
> - Figure 5, "Base enclosure rear view with hardware component locations", page 10
> - Figure 8, "Rear view with component locations", page 13
> - Figure 10, "Rear view with component locations", page 15
>
> Each would appear unaltered apart from resizing, captioned with the manual's title, revision, figure number and page, credited "© Dell Inc. Reproduced with permission", and linked to the manual on dell.com. The tool is published as a static website and its source is public.
>
> Could you tell us whether Dell permits this, and on what terms? If a different credit line or a narrower use is required we will follow it. If permission is not available we will keep to our own drawings.

Add the R760 and Alienware figures to the list once their numbers are filled in above. Before sending, check the sentence "free, non-commercial" against how the site is actually published.

## Permissions held

None.

| Date | From | Figures covered | Terms | Where the written permission is kept |
|---|---|---|---|---|

A vendor-authored figure may be committed only after its row is here. `DellPowerStore/backend/tests/test_line_art.py` holds the redraws to their side of that line: each SVG must be byte-identical to what the repo's own generator draws and may embed no image.
