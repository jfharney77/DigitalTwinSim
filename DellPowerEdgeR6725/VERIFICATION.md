# Verification: DellPowerEdgeR6725

What was read, how, and where Dell's own pages disagree with each other.
Read 2026-12-05.

## Sources and how they were read

| Source | How read | Carries |
|---|---|---|
| Dell PowerEdge R6725 Installation and Service Manual, Rev. A06 (November 2025), PDF, from a third-party mirror (`https://www.team.ru/manuals/dell/poweredge-r6725-ism.pdf`) | Opened; text extracted page by page with pypdf, Tables 35 to 44 re-extracted in layout mode and read cell by cell | Every verdict cell, the air tables, ASHRAE ranges, chassis dimensions, memory, PSU and fan specifications |
| The same manual on dell.com (`https://www.dell.com/support/manuals/en-us/poweredge-r6725/r6725_ism/about-this-document`) | Not opened: dell.com returned Access Denied to automated reads of the section pages. The address was confirmed through a web search result. | Cited as the canonical home of the manual |
| Dell UK store, `https://www.dell.com/en-uk/shop/ipovw/poweredge-r6725` | Read for the DCI-042 spec on 2026-12-05 (part through a summary); not reopened by this agent | Processor list and TDPs, the 240 W heat-sink label, ASHRAE options, PSU ratings, price |

The mirror PDF is labelled as a mirror wherever the twin cites it. Its
title page reads "Dell PowerEdge R6725 Installation and Service Manual,
Regulatory Model E113S, November 2025, Rev. A06". Someone with a browser
should open the dell.com section pages and confirm the Rev. A06 tables
match; the guids of those section pages were not confirmed, so the twin
does not link them.

## Quoted rows

- Table 37 (pages 42 and 43): every processor row, eight chassis columns.
  Legend: no mark "Support at 35 °C"; `**` "Components that support max
  30 °C"; "Require DLC".
- Tables 38 to 44 (pages 43 to 46): per chassis, the A2 line ("Maximum 30 °C
  for CPU > N W", "CPU > N W is not supported"), the A3 and A4 processor
  limits or "Not supported", and the conditions (HPR Silver fan, no RDIMMs of
  64 GB or more, no GPU, two PSUs, no PCIe card over 25 W, OCP optics or DAC;
  at A4 also no OCP NIC in some chassis and no BOSS N1).
- Table 36: "T-type HSK: Supports all TDP".
- Tables 27 to 29: A2 10 to 35 °C, A3 5 to 40 °C, A4 5 to 45 °C at or below
  900 m; maximum reduced 1 °C per 300 m above 900 m.
- Table 12: width 434.0 mm, height 42.8 mm.
- Table 16: "24, 288-pin, One DIMM Per Channel", 6400 MT/s (1 DPC).
- Cooling fan specifications: "up to four sets of ... cooling fans ... each
  consisting of a dual fan module"; fans rotate slowly in standby.
- PSU table: 800 W, 1100 W, 1400 W -48 V DC and 1800 W units; the 1800 W
  unit is marked "not available at product launch". The twin uses only the
  ratings the UK store listed.

## Disagreements and readings

1. **Group G is printed with nine cells for eight columns** (the first cell
   sits under the OPN column, which is empty for group G). The twin drops the
   first cell. That reading, and only that one, agrees with Tables 38 to 44 on
   all eight chassis (`test_group_g_agrees_with_the_air_tables_on_every_chassis`).
2. **Table 37 and the air tables disagree in 16 cells** for A2. The twin
   follows Table 37; the list is pinned in
   `test_known_disagreements_between_dells_two_tables`:
   - 4 x 3.5-inch, all ten group E processors (320 to 400 W): Table 37 says
     Require DLC; Table 39 allows air up to 400 W with a 30 °C cap.
   - 4 x 3.5-inch and 20 x E3.S, EPYC 9355 (280 W): Table 37 marks 30 °C;
     the air tables cap only above 300 W.
   - 10 x 2.5-inch and 20 x E3.S, EPYC 9175F and 9275F (320 W): the air
     tables cap at 30 °C above 300 W; Table 37 has no mark.
3. **Heat sink.** The UK store labels its heat sink "CPU less than or equal
   to 240W"; Table 36 lists one T-type heat sink that "Supports all TDP". The
   twin quotes both and does not decide what a part above 240 W gets.
4. **Two store-listed processors have no matrix row**: EPYC 9455 and 9535
   (300 W). The twin gives no verdict for them and refuses the order.
5. **Memory typo.** Table 15's last row reads "6.14 GB" for 24 x 256 GB; it
   is almost certainly 6.14 TB. The twin computes slots x module size and
   never quotes the cell.
6. **A3 and A4 fan.** The air tables say the HPR Silver fan is needed;
   Table 37 sometimes asks for HPR Platinum. Neither says how they combine;
   the twin reports the stronger fan.

## Re-read for DCI-110, 2026-12-09

The mirror PDF was downloaded again and its title page read ("November 2025,
Rev. A06"). Tables 27, 28 and 29 on page 39 were extracted in layout mode
and read line by line. Each of the three prints the same altitude line:
"Maximum temperature is reduced by 1°C/300 m (1.8°F/984 ft) above 900 m
(2953 ft)." So the single 300 m slope the twin used for A2, A3 and A4 is
what this manual says for each class, and no verdict or trace changed.
dell.com's own copy was still not opened, so this is a check against the
mirror, as before.

In the same pass the air tables' titles were read from pages 43 to 46 and
each chassis now names its table: 38 no backplane, 39 4 x 3.5-inch, 40
8 x 2.5-inch (both configuration pairs), 41 8 x E3.S, 42 10 x 2.5-inch, 43
16 x E3.S, 44 20 x E3.S + 2 rear.

`backend/app/matrix.py` now also holds the tables as a
`twinkit.restrictions.Matrix` (`RESTRICTIONS`), with the slope as a field of
each class and a table number on every cell, and `verdict()` reads its answer
from that. `test_every_one_of_the_480_verdicts_is_what_it_was_before_the_shared_type`
compares all 480 answers with the earlier rule, written out in the test.

## Re-read for TI-102, 2026-12-12

To see whether the 16 cells of item 2 had been resolved, three sources were
read. dell.com's thermal restriction matrix page and its thermal air
restrictions page (the latter in the XL R6725 copy of the manual) both opened,
through a fetch tool that summarises, so this is a summarised read. Neither
prints a revision number or date beyond a 2026 copyright line. The matrix rows
asked for (9175F, 9355, 9375F, 9575F) read as transcribed, and the seven air
tables' A2 processor lines read as transcribed, so the disagreement stands on
dell.com. The mirror's Rev. A06 PDF was downloaded again and pages 42 to 46
extracted; its title page and those tables are unchanged. The air page also
ends with a loose note, "Maximum 30°C for CPU > 300 W", outside any table,
which the twin does not use. No newer revision was found by web search.

The twin keeps following Table 37 and now shows both readings: `conflict` on
the order and on the alternative cells (`matrix.table_conflict`), on the
verdict card and as a split corner in the 24-cell grid. In the ten group E
cells Table 37 is the stricter table; in the 9175F and 9275F cells it is the
looser one.

## Open questions

- Whether a DLC build may run at A3 or A4 (the air tables are about air).
- The DLC loop's coolant range and flow; the cold plates' capture fraction.
- Fan airflow and pressure for each fan type.
