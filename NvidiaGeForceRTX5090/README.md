# NVIDIA GeForce RTX 5090 — one connector carries the card

A narrative digital twin of the GeForce RTX 5090 graphics card: the card,
not the die (`GPU/` already draws the GB202 die). Same architecture as the
other twins in this repo: a pure-engine FastAPI backend, a React/Vite
frontend in the house clean-design skin, and a trace the frontend plays on
its own clock.

## The one idea

**One connector carries the whole card, and two sense pins state its limit
before the card draws anything.** NVIDIA rates the card at 575 W. A PCIe
slot can deliver 75 W. Everything else arrives through a single 16-pin
12V-2x6 connector rated 600 W, and two of its sideband pins, SENSE0 and
SENSE1, are strapped by the supply (or in the plug of a fixed cable or
adapter) to say what the supply and cable are good for: 600, 450, 300 or 150 W, or nothing.

The idea is carried three ways:

- **Hero counter** `wattsDrawnAboveSensedLimit`, shown as "sustained watts
  above the sensed limit", which exists to be 0. The limit is a one-second
  average. It is
  `max(0, connector − limit in force)`, constrained to 0 in the wire model
  and computed positive for a card that ignores a smaller sense code.
- **Geometry**: one cable spans six identical 12 V pins and two shorter
  sense pins; the six power pins meet in one input plane; the sense pins sit
  under the power logic and outside that plane.
- **Signature tour step** `sense-pins-set-the-limit`, pinned to the trace
  step where the pins are read while the connector still carries nothing.

**The honest half.** The sense pins bound a total. They say nothing about how
the total divides between six pins rated 9.2 A each, and the Founders
Edition, as the published board analyses describe it, joins the six pins
before measuring current. So a second counter, `pinsMonitoredIndividually`,
is 0 on every step, and there zero is a limitation. The `sharing` table runs
a current divider over even and uneven contacts: same total, same counter,
two pins at 19.85 A. The longest stage of the trace is the hours at full
power, because that is where this cost is paid.

**Each pin's current, drawn (DCI-364).** Under the map on the trace page,
`PinCurrentPanel` draws the `sharing` rows as six bars on a 20 A scale with a
tick at the 9.2 A rating, a wire under each bar coloured by its heating, and
the card's one reading beside them. A two-way toggle switches between even
and uneven contacts: the bars move (7.82 A on each pin; 19.85 A on two and
1.80 A on four) and the reading stays at 46.92 A. On the `full` and
`sustained` steps the same marks appear on the map, a bar at each pin's foot
and a wire down to the cable. Before any current flows the bars are empty and
the panel says the sense pins set the limit first; on steps that carry less
than full load the bars are outlines of the full-load figures.

- Every amp value is the API's (`sharing[*].pinAmps`); `src/pinGlyphs.ts`
  recomputes none. Its unit tests (`npm test`, Node's runner) read
  `test/fixtures/sharing.json`, which `backend/tests/test_frontend_fixture.py`
  keeps equal to `sharing_table()`.
- Wire heat is the twin's arithmetic: each wire's current squared over the
  even share's, assuming six equal wire resistances. A hot wire makes 6.44
  times the even share's heat, a cold one 0.053 times, and the six together
  2.18 times. The contacts themselves heat less when uneven (0.93 W against
  2.20 W on the illustrative resistances), because the two that carry the
  current are the good ones.
- The resistances are illustrative, the panel says so, and for the uneven
  case it also quotes the connector model's answer for the same contacts with
  the wire in the path (10.7 A and 6.4 A).
- The tour's map does not draw the marks, and no served answer changed.

## Run

- `./scripts/start_all.sh` (backend :8094 background, frontend :5267
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8094`. Trace endpoint is
  `GET /api/power`, returning `PowerResponse` (`trace`, `senseTable`,
  `sharing`, leveled intro). Pages: `/`, `#anatomy`, `#components`,
  `#usecases`, `#tour`, and `#phase=<name>` / `#step=N` deep links.

Phases: `seated → cabled → power → sense → boot → idle → ramp → full →
sustained → done`.

## Invariants (backend/tests)

Trace (`test_engine.py`):

- `assert_trace_invariants` with a real `TraceProfile`, determinism, engine
  purity (AST-checked).
- `wattsDrawnAboveSensedLimit == 0` on every step; the model refuses a
  positive value; the same subtraction is positive against the 450, 300,
  150 and 0 W codes.
- The limit is read before the connector carries anything: the `sense` step
  has zero connector watts, and every earlier step has a zero limit.
- Boot runs under the lower power-up limit (375 W); the limit in force only
  rises; once read, the sense code never changes.
- `card == slot + connector` exactly, and `card == gpu + memory + regulator
  loss + rest` exactly, on every step.
- No feed exceeds its specified limit (75 W slot, 600 W connector); full
  power is NVIDIA's 575 W and more than 95% of it is the connector.
- Pin arithmetic on every step; an even share stays under 9.2 A with a
  margin of 1.18 at full power (1.10 at 600 W); `pinsMonitoredIndividually
  == 0`.
- The current divider conserves the total; equal contacts share equally; the
  uneven case overloads two pins while the hero counter stays 0 and
  `visibleToTheCard` is false (both halves asserted).
- The sense table is the specification's; an obedient card is never above
  any code and an ignoring one is; only the 600 W code gives full power.
- The sustained stage is the unique longest (`cycleCost` and elapsed time).
- Power pins and the input plane light exactly when the connector carries;
  the six pins light together.

Geometry (`test_anatomy.py`): six identical power pins in one row; sense pins
on the same row and drawn shorter; one cable spans all eight and stands on
the supply; the input plane spans all six power pins and no sense pin;
nothing on the input path lines up with a single pin; the plane is the only
thing between the pins and the regulators; sense pins sit under the power
logic; the slot is a separate feed drawn one eighth the six-pin span (75 W
to 600 W, within 5%); heat leaves at the top.

Catalog (10 categories) and use cases (3) resolve against each other and
against the engine (`test_catalog.py`); the tour meets
`assert_tour_invariants` and its signature step is the `sense` trace step
(`test_tour.py`); reading levels are authored at all five on the overview
and every trace step, and at 1/3/5 on the tour (`test_leveling.py`).

## The six pins over time (`app/contact.py`)

`GET /api/connector`, shown as "Pins over time" on the use-case page, beside
an unchanged trace. It replaces the single divider with six paths (card
contact, wire, supply contact), lumped temperatures and heat-driven contact
wear. The derivations, tables and sources are in
[`spec_contact.md`](spec_contact.md); `tools/rtx5090_contact_tables.py`
recomputes them. The wire's resistance is from PowerStream's table
(https://www.powerstream.com/Wire_Size.htm).

What it finds, under estimated constants:

- With the wire in the path, the sharing table's 1 and 11 mΩ contacts give
  10.7 A on the good pins, not 19.85 A. 22 A needs four contacts that barely
  touch.
- One worsening contact's own heat peaks (17.9 mΩ here); all six wearing
  together reach a point with no steady temperature.
- "Wear evens the pins out" and "the last wire runs away with five open" hold
  at the estimates but not across their ranges.
- At the estimates the model's rise at 9.2 A is 33 K, over the design guide's
  30 K limit.

The aging rate is not calibrated: model years are not a forecast. The sharing
table's uneven case is outside the guide's contact limit (under 6 mΩ); the
"honest half" above has not been reworded.

## Where research changed the brief

- **Each sense code has two limits, not one.** The specification gives a
  figure for power-up and a higher one after software configuration (375 and
  600 W for the 600 W code). The trace gained a `boot` phase under the lower
  limit. Treating the driver loading as "software configuration" is the
  twin's reading.
- **There are five sense states.** 150 W is the two pins shorted to each
  other; both open is 0 W on 12V-2x6 (it was a low non-zero limit on
  12VHPWR). A half-inserted plug therefore reads as no power, because the
  sense pins were shortened by 1.25 mm.
- **Per-pin current: nothing is monitored on the Founders Edition.** The
  brief asked for an honest treatment; the research answer is that the six
  12 V pins are merged ahead of any measurement, so the card sees a total
  only. This became the second counter, the sharing table, the longest
  stage and a use case.
- **"575 W" is NVIDIA's rating, not a ceiling reviewers observe.** Published
  whole-card averages run from about 560 W to a little over 600 W by
  workload, with millisecond excursions far higher. The trace plays NVIDIA's
  figure; the two supply scenarios below model one excursion.
- **A smaller sense code is honoured in practice.** ComputerBase's tests of
  two partner cards on three of four 8-pin leads found a 450 W cap. That is
  not confirmed for the Founders Edition.
- **The pin rating is 9.2 A, not 9.5 A.** The verification pass read Intel's
  ATX 3.1 design guide, which gives 9.2 A per power pin; the build had used
  the 9.5 A the press quotes. Margins fell from 1.21 to 1.18 at full power
  and from 1.14 to 1.10 at 600 W.
- **The supply states the code, not always the cable.** Intel's guide
  requires a supply with detachable cables to set the sense pins inside the
  supply; only fixed cables and adapters may strap them in the plug.
- The suggested hero counter and signature step id were kept.

## Sourced, illustrative, unpublished

A source-verification pass on 2026-11-25 reopened everything the build could
not read. `VERIFICATION.md` has one row per source with the URL actually
read and what it settled.

**Sourced (opened)**

- NVIDIA product page: 575 W total graphics power; 1,000 W required system
  power (Ryzen 9 9950X basis; the same page's installation notes say 850 W
  minimum); "4x PCIe 8-pin cables (adapter in box) OR 1x 600 W PCIe Gen 5
  cable"; 32 GB GDDR7; 21,760 CUDA cores; 304 × 137 mm, 2-slot; 90 °C;
  display outputs. The page still shows placeholder price text.
- Intel, ATX Version 3 Multi Rail Desktop Platform Power Supply Design Guide,
  rev. 2.1a (ATX 3.1, November 2023). Public, and it reproduces PCIe CEM 5.1:
  Table 3-6, the sense-pin table (ground/ground 375/600 W, open/ground
  225/450, ground/open 150/300, shorted 100/150, open/open 0/0); 9.2 A per
  12V-2x6 power pin with all twelve contacts energized; 75 W from the slot,
  600 W from the connector, 675 W in all; 7.0 A per contact on the 8-pin
  connector; the sideband signal names; that a card must monitor the sense
  pins to draw any connector power; that a supply with detachable cables
  must set the code inside the supply; that power pins were lengthened and
  sideband pins shortened (no lengths given in the text).
- HWBusters: pin lengths in millimetres (power 4.2 → 4.45 mm, sense 4.0 →
  2.75 mm). Still second-hand for PCIe CEM 5.1; Intel's guide confirms the
  direction only.
- ComputerBase (in German): Asus ROG Astral and Zotac Solid on three of four
  8-pin leads start and are capped at 450 W, 5 percent slower on average at
  UHD; two leads give a black screen. No Founders Edition was tested this
  way.
- heise online: the Founders Edition has a single shunt resistor after the
  six 12 V pins join (from Actually Hardcore Overclocking's analysis); 9.2 A
  per wire; the Astral's six shunts report and do not switch off.
- Hackaday: der8auer's measurement on a Founders Edition (over 22 A in two
  wires, about 2 A in the others, 150 °C at the supply end); the 3090 Ti's
  three shunted groups; the pins tied together from the RTX 4090 on; the
  ASUS Astral's per-pin shunts without balancing. It quotes 9.5 A per pin,
  which the twin no longer uses.
- PCGamesN: der8auer's test again (over 20 A on one wire, 153 °C at the
  supply end and 90 °C at the card after about four minutes of FurMark, a
  third-party cable).
- Igor's Lab (German review, power page): peaks up to 900 W at 10 µs
  resolution on a Founders Edition; recommends a 1,000 W ATX 3.1 supply.
- SlashGear: Igor's Lab's binned figures, 738 W for up to 10 ms and 901.1 W
  under 1 ms.
- KitGuru (Palit GameRock): 13 W through the slot, about 607 W through the
  cable, 7.5 to 8.6 A per 12 V wire by clamp meter.
- LanOC: 613 W average and 648 W peak across its tests, slot included
  (550 W to 648 W by workload).
- Gamers Nexus: 569 W average in F1 24 at 4K with spikes to 580 to 590 W;
  46 W at the idle desktop; original price $2,000.
- Tom's Hardware (7 January 2025): 30-phase power delivery, up from 23 on
  the RTX 4090 Founders Edition; a three-piece PCB.
- Overclocking.com: 558.99 W average, Cyberpunk 2077 at 4K.

**Still not opened (2026-11-25)**

- TechPowerUp (403 on the news posts, the forum copies and the review) and
  Guru3D (403). Their reports of the 3× 8-pin test are superseded by
  ComputerBase's own article; TechPowerUp's review figures stay unread.
- Tom's Hardware's 150 °C article, its Founders Edition review and its
  follow-up on the back of the board (which a search summary says counts 34
  phases) returned navigation only. The twin says 30 phases, from the
  article that did open.
- The PCI-SIG CEM 5.1 specification is not public and was not read. The
  twin's table is Intel's reproduction of it.
- Igor's Lab's binned excursion chart is an image; the bins are second-hand.
- The Internet Archive could not be fetched from this environment.

**Illustrative (the twin's stand-ins)**

- The slot's share (12 W at load, 4 to 10 W earlier) and every per-step watt
  other than 575 W.
- The split of card power into GPU, memory, regulator loss and the rest.
- All contact resistances in the sharing table.
- All timings, including the three-hour sustained stage.

**Unpublished, and the twin's own reading**

- The card's start-up sequence. The trace wakes the card's logic on slot
  power and reads the sense pins before any connector current; NVIDIA
  publishes no sequence.
- What counts as "software configuration" (the twin uses the driver load).
- The Founders Edition's behaviour on a 450, 300 or 150 W cable. The table
  shows cap arithmetic and labels each row's basis.
- How NVIDIA's own adapter sets the code with a lead missing. ComputerBase
  says only that the adapter with three leads reports 450 W.
- Current price and retail availability were not verified. NVIDIA's page was
  live on 2026-11-25 with placeholder price text; the launch price is in
  Gamers Nexus's review ($2,000) and nowhere in the twin's copy.

## Related twins

`GPU/` (the GB202 die and an RTX 5090 profile), `DellProMaxTowerT2/` (the
supply-side budget a 600 W card is one term of), `DellAlienwareArea51/` (a
case built to remove this much heat), `DellThunderboltDock/` (a handshake
that decides a wattage by negotiation, where this one is a fixed strap).

## Photos

Each photograph is a local file under `frontend/public/photos/`, fetched from
Wikimedia Commons and locked by `scripts/fetch_images.py` (the repo's
[image pipeline](../docs/IMAGE_PIPELINE.md)); nothing is hotlinked. The manifest
is [`images.json`](images.json), the record of source, licence, author and
hashes is [`photos.lock.json`](photos.lock.json), and the credits are collected
in [`IMAGE_CREDITS.md`](../IMAGE_CREDITS.md). Each Commons page was read before
the file was added. A photograph shows on the tour beat named (behind the
"Show the photo" button) and on the anatomy page for the region named.

| Image | Tour beat | Region | What it actually shows | Credit |
|---|---|---|---|---|
| `plug-16-pin` | `one-plug-sixteen-pins` | `cable` | The 16-pin plug, end on: twelve large power contacts in two rows and four small sideband contacts in a short row of their own, two of which are the sense pins. This is the 12VHPWR end of the adapter NVIDIA shipped with RTX 4090 cards; the 12V-2x6 revision the RTX 5090 uses changed the socket on the card, not this layout. (Commons file "Nvidia 12VHPWR adapter, closeup of pins.jpg") | Benlisquare · CC BY-SA 4.0 · Wikimedia Commons |
| `rtx5090-socket` | `the-connector-takes-the-load` | `sense0` | The long edge of an RTX 5090 (a Palit GameRock), the edge that faces the side of the case. The card's one 12V-2x6 socket is in the notch at the centre. Everything the card draws beyond the slot's 75 W arrives there, and the sense pins are read there. (Commons file "Palit GeForce RTX 5090 Gamerock 20250530 HOF4015 RAW-Export.png") | PantheraLeo1359531 · CC BY 4.0 · Wikimedia Commons |
| `rtx5090-palit-card` | `full-power-under-the-limit` | `cooler` | A GeForce RTX 5090 as sold: a Palit GameRock, a partner card, not NVIDIA's Founders Edition. Nearly all of what you see is cooler; the 16-pin socket is in the notch on the top edge. (Commons file "Palit GeForce RTX 5090 Gamerock 20250530 HOF4166 RAW-Export.png") | PantheraLeo1359531 · CC BY 4.0 · Wikimedia Commons |

Searched on Commons, 2026-11-27 and 2026-11-30: "RTX 5090", "RTX 5090 Founders Edition", "GeForce RTX 5080", "12VHPWR", "12V-2x6" and the category "16-pin 12VHPWR connector". No licence-reviewed photograph of the Founders Edition card or its board was found, so the card shown is a partner card and the plug is the RTX 40-series adapter; both captions say so.

Looked at and declined (also under `declined` in `images.json`):

- "Nvidia RTX 5080 5090 FE PCB.png": A frame from a CC BY YouTube review (licence reviewed on Commons) that shows cut-out pictures of the Founders Edition boards on a white card. Nothing on the page establishes that the board pictures inside the frame are the channel's own photographs and not NVIDIA press material, which the channel's licence could not cover.
- "RTX 5090 - duża wydajność dużym kosztem (2160p 30fps VP9 LQ-96kbit AAC)-00.00.38.268.png": A frame of a Founders Edition card from a YouTube video said to be CC BY 3.0, but the file is still in Commons' 'License review needed' category: no reviewer has confirmed the video carried that licence. The same holds for the other frames from this video.

## The peak on the supply: `psu-rides-through` and `psu-trip`

`GET /api/power?scenario=psu-rides-through` or `psu-trip` (`app/psu.py`, pure)
plays the trace to full power, then one `peak` step of 1,000 µs with the card
at 900 W (888 W through the connector, 563 W as a one-second average), then
`ride` or `trip`. The two differ only in the supply, both rated 950 W (the
next 50 W step above the 925 W average): one follows Intel's excursion table
(1,710 W for 1 ms), one is an assumed older unit that trips above 130%
(1,235 W) and so switches off at 1,250 W, by 15 W. A 1,000 W older unit rides
through on the same estimates. The response carries `psuTable`, five ratings
against both kinds.

- Sourced: the excursion tables and the one-second definition of sustained
  power (Intel's ATX 3.1 guide, Tables 3-1 and 3-3, re-read 2026-12-12);
  900 W (Igor's Lab, read 2026-11-25; the site answered 403 on 2026-12-12) and
  the 901 W / 738 W bins (SlashGear, read 2026-12-12).
- Estimated or assumed: 250 W processor, 100 W rest, their landing on the same
  millisecond as the card's peak, the older unit and its 130% trip, the 1 ms
  length, and that a compliant supply trips just outside its table (the guide
  says what must be ridden through, not where a unit trips).
- The sum is a bad case. SlashGear reports a reviewer's whole-system peak of
  856 W.

## Failure scenario: `half-seated-connector`

`GET /api/power?scenario=half-seated-connector` (listed by
`GET /api/scenarios`, 404 for an unknown id, `#scenario=half-seated-connector`
in the UI). The plug stops short of home, the short sense pins never mate, and
the card reads open/open, the sense table's 0 W state. The connector carries
0 W and 0 A on every step, the card stays dark on 4 W from the slot, both
power ledgers close, and the hero counter is read against the sense table's
own counterfactual (a card that ignored the pins: 563 W over).
`backend/app/scenarios.py` is pure; `backend/tests/test_scenarios.py` pins the
fully seated trace to a digest at every level.

Documented (Intel's ATX 3.1 guide, HWBusters for lengths): open/open is 0 W, a
card reads the sense pins before it draws connector power, and the sense pins
are shorter than the power pins. The twin's reading: that this card stays dark
with its logic awake on the slot, the slot watts and the timings. The last
step says what the sense pins do not catch: poor power contacts on a plug
seated far enough to read ground/ground.
