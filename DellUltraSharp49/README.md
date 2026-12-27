# DellUltraSharp49: one cable, four pairs, two ways to spend them

The **Dell UltraSharp 49 Curved USB-C Hub Monitor (U4924DW)**: a $1,499.99,
49-inch IPS Black panel of 5120 x 1440 at 60 Hz whose upstream port is plain
USB-C with DisplayPort 1.4 Alt Mode and 90 W, with a seven-port USB hub and a
2.5 Gb/s network port behind it. Built from `duet_claw_improvements/DCI-362`.

The one idea: **a USB-C cable has four fast pairs, and the picture and the hub
share them.** Dell's menu setting for the split is USB-C Prioritization. High
Resolution gives all four pairs to DisplayPort and leaves the hub the cable's
USB 2.0 pair; High Data Speed gives two to DisplayPort and two to USB 3.2. The
twin plays one desk through both settings on a DisplayPort 1.4 laptop and a
DisplayPort 1.2 laptop, then on two cables. Signature tour step:
`four-pairs-two-ways`.

Backend 8154, frontend 5327 (`scripts/dev.sh DellUltraSharp49`). `GET /api/link`
is the trace and its tables; `#phase=<name>`, `#step=N`, `#anatomy`,
`#components`, `#usecases`, `#tour`. There are no scenarios: one fixed trace.

## What Dell's guide changed

DCI-362 was written before the user's guide had been read, and expected High
Data Speed to cost the picture its 10-bit colour. The guide (Rev. A00, read
2026-12-18) says something else, and the twin follows the guide, as the spec's
acceptance criteria ask:

| Laptop's port | Setting | Guide: picture | Guide: hub | Lanes (arithmetic) | Share used |
|---|---|---|---|---|---|
| DisplayPort 1.4 | High Data Speed | 60 Hz, 8 bits | USB 2.0/3.2 Gen2 | 2 x HBR3, 12.96 Gb/s | 86.9% |
| DisplayPort 1.4 | High Resolution | 60 Hz, 8 bits | USB 2.0 | 4 x HBR3, 25.92 Gb/s | 43.4% |
| DisplayPort 1.2 | High Data Speed | **30 Hz**, 8 bits | USB 2.0/3.2 Gen2 | 2 x HBR2, 8.64 Gb/s | 64.2% |
| DisplayPort 1.2 | High Resolution | 60 Hz, 8 bits | USB 2.0 | 4 x HBR2, 17.28 Gb/s | 65.1% |
| either, DisplayPort cable | not applicable | 60 Hz, 8 bits + 2 bits FRC | by the data-only port | 4 lanes | 81.4% on HBR2 |

- **Over USB-C the guide lists 8 bits under either setting.** The 10-bit
  picture (8 bits plus 2 dithered; the panel is 8 bits + A-FRC) is listed only
  for the DisplayPort and HDMI inputs. By arithmetic 10 bits would fit four
  lanes (54.3% on HBR3, 81.4% on HBR2) and not two HBR3 lanes (108.6%). The
  twin shows that arithmetic beside the guide's rows and delivers what the
  guide lists.
- **On a DisplayPort 1.4 laptop High Data Speed costs nothing the guide
  lists**, and High Resolution only slows the hub. The guide's own advice is
  High Data Speed on DP 1.4 and High Resolution on DP 1.2 or older.
- **The real trade is on a DisplayPort 1.2 laptop:** 60 Hz or a USB 3 hub.
- **The guide's pixel clock is 469.00 MHz**, not the 462.1 MHz the spec
  estimated with CVT reduced blanking v2. The streams are 11.26 and 14.07 Gb/s
  (spec: 11.09 and 13.86). Both clocks are in the page's last table and the
  conclusion is the same under both.
- **The second cable is not the one the spec drew.** The guide assigns the
  data-only USB-C port to the DisplayPort and HDMI inputs, and says there is
  "no need to set USB for USB-C". So the two-cable step is a DisplayPort cable
  for the picture plus the data-only USB-C port for the hub. Dell lists 90 W
  only on the other USB-C port, so that desk also needs the laptop's charger.

## The counter

`cableTradeOffs` counts how many of three things the desk goes without on the
cabling in use: 60 Hz, 10-bit colour, and a USB 3 hub (`givenUp` names them).
It is 1 or 2 on every one-cable step and 0 only on the two-cable step. The
other counters are `refreshHz`, `colourBits`, `ethernetUsableGbps` and
`dpLaneShare`.

## Invariants (`backend/tests/`)

- `link.cvt_rb2(5120, 1440, 60)` is 462.072 MHz, and under that clock
  `prioritization_table()` reproduces DCI-362's two rows: four lanes 25.92
  Gb/s with 10 bits at 53.5% and 8 bits at 42.8%; two lanes 12.96 Gb/s with 10
  bits at 107.0% (does not fit) and 8 bits at 85.6%.
- 10 bits fits four HBR3 lanes and not two, without compression, under either
  pixel clock. `DSC_STATED` is False and no step uses compression.
- What arrives on every step is the guide's row for that laptop, cabling and
  setting; every mode the guide lists fits the lanes the setting gives it; the
  one row the guide lists at 30 Hz is the one where 60 Hz does not fit.
- On the DisplayPort 1.2 laptop no one-cable step has both 60 Hz and USB 3.
- `cableTradeOffs` is 0 only when the data-only upstream port is in use.
- The four pairs are always four, and the count carrying picture is the lane
  count.
- Nothing delivered exceeds the lanes; the network port never exceeds 2.5 Gb/s.
- Every product figure in `catalog.FACTS` carries a source, an address and
  2026-12-18 as its read date.
- The frontend's pair labels have unit tests (`frontend/test/pairs.test.ts`).

## Sources

- **Dell's US product page for the U4924DW**, fetched from dell.com on
  2026-12-18: price, panel, ports, power delivery, the 2.5G port, operating and
  standby power, weights and VESA patterns. It mentions neither Display Stream
  Compression nor USB-C Prioritization.
- **Dell's U4924DW User's Guide, Rev. A00 (February 2023)**, read on 2026-12-18
  as the PDF a distributor (Ingram Micro) hosts. Dell's own support and manual
  pages returned 403. It is Dell's document on someone else's server, and
  `sources.json` marks it `mirror`. A later revision may differ.
- **VESA's announcements** of DisplayPort Alt Mode on USB Type-C (2014) and of
  DisplayPort 1.4 (2016), read 2026-12-18: four lanes or two beside SuperSpeed
  USB, USB 2.0 on separate pins, 5.4 and 8.1 Gb/s a lane.
- **Not read:** Dell KB 000131273 (the Mac table DCI-362 quotes) and KB
  000210712 returned 403 and are not cited.

## Sourced, estimated, unpublished

- **Sourced:** resolution, refresh, colour depth and its dithering, inputs,
  hub ports, 2.5G, 90 W, 45 W / 0.3 W / 290 W, the two pixel clocks, both
  bandwidth tables, the menu text, the price.
- **Where the two disagree:** pixel pitch is 0.23240 mm on the page and 0.234
  mm in the guide. The page's weight text says "5.93 lb (16.30 kg)" with the
  stand where its table says 35.93 lb; the guide says 16.30 kg (35.93 lb). The
  mount record in `twinkit/mount.py` keeps the page's words.
- **Standards and arithmetic:** lane capacity after 8b/10b coding (the coding
  and USB 2.0's 0.48 Gb/s are from memory of the standards, not re-read), the
  stream rates, every share.
- **Estimated or illustrative:** 0.3 Gb/s of usable USB 2.0 throughput, and so
  the network port's speed on High Resolution; the 8 W draw while awake with no
  picture; step timings; the CVT reduced-blanking clock in the comparison row.
  The page and the tour say "estimate" beside each.
- **Unpublished:** whether the monitor accepts Display Stream Compression, the
  factory setting of USB-C Prioritization, how the 45 W splits inside the
  monitor, whether the data-only port supplies any power, and why the guide
  lists 8 bits over USB-C where 10 would fit.
- **Simplified:** the trace gives the older laptop USB 3.2 Gen2 on the hub. A
  laptop of that age may offer 5 Gb/s, which still carries the 2.5 Gb/s port.
  The `wallWatts` series is the monitor's own draw and leaves out what it
  passes to the laptop.

No photographs ship.

Cross-references: `DellUltraSharp52/` (the same desk-hub idea on Thunderbolt
4, where picture and data are tunnelled together and nothing is traded),
`Dell27Plus4K/` (the same lane arithmetic on a display-only monitor),
`DellThunderboltDock/` (what one cable's handshake decides).
