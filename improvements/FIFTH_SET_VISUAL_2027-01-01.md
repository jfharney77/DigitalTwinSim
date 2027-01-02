# Visual improvements, fifth set: IMP-1301 to IMP-1400

Written 2027-01-01. One hundred proposals. Nothing here is built, and nothing in the repository was changed to write it.

## What was asked

"Come up with 100 new visual improvements, which include zooming in on individual components especially in the isometric and 3 dimensional views."

## What exists today

- **An isometric view on four twins.** `DellPowerEdgeR760`, `DellPowerEdgeR760xa`, `DellPowerEdgeXE9680` and `NvidiaVeraRubinNVL72` can redraw their flat map as extruded boxes, with an "Explode layers" button. It is one SVG drawing from one fixed angle. Heights are illustrative and the page says so.
- **No three-dimensional view.** I searched every tracked `.ts`, `.tsx`, `.css` and `package.json` for three.js, react-three, Babylon, a WebGL context, and CSS `perspective` or `preserve-3d`. There are none. So "3 dimensional views" is treated here in two ways: what the existing drawing can do that feels three-dimensional without a library (turning, orbit, perspective, cutaways: the section on orbit), and one item that tries a real WebGL view on one twin and measures its cost before anyone commits to it.
- **Zoom on the flat maps, not on the isometric one.** The flat maps have wheel, pinch, drag, buttons and an overview. The isometric view has none. On either, zoom only enlarges: at 3x a box is a bigger box with bigger letters.
- **IMP-192 is not built.** It is the earlier proposal nearest to this set (fit the isometric frame to the machine, labels with leader lines). `IsoView.tsx` still reserves the head-room it complains about, and my screenshots show the same empty stage. This set does not repeat it; four items depend on it and it heads the build-first list.

## How these were chosen

I read the isometric, pan-and-zoom, tour, photo and one-idea-twin code in `packages/twin-ui`, the anatomy data of the four isometric twins, and the earlier proposal sets. Then I opened the live site in Chrome through Playwright and looked at every screenshot before writing an item. Each item's **Now** line is something I saw in a screenshot or read in a named file. The items name their screenshots (for example `iso2/r760-tour-iso-sig.png`); the files are not in the repository.

The heart of the set is the request itself: choose a part, travel to it, see inside it. That needs a camera in the isometric view, a way to select and fly, a data model for a part's inside that keeps the repo's rule about sourced and illustrative facts, and then the same idea on named twins. The last section is what else the screenshots showed.

Rules every item keeps: drawn values come from the anatomy or the trace, never from the frontend; an interior is sourced or stamped illustrative; new anatomy fields are optional so untouched twins serve byte-identical answers and the happy-path trace never changes; everything works as static files, since anatomy is already a snapshot and no item adds an endpoint; shared code goes in `packages/twin-ui` or `twinkit`; every movement has a keyboard path and a reduced-motion form; no eyebrow text, step numbering, divider lines or serif type.

## What I opened, and what I did not

Opened on the live site (`digitaltwinsim-frontend-production.up.railway.app`), 81 captures in all, most at 1440 px and eight at 390 px or in dark mode:

- The four isometric twins: top-down, isometric, exploded, in the tour at the signature step, on a 390 px phone, and in dark mode (not every combination for every twin: R760 has all six, the others three to five).
- Servers and accelerators: R770, R750, R740xd, R940, R760xd2, R7725, XE9685L, XE8640, XE9785L, C6600, MX7000, Grace, RTX 5090, A100, DDR5 DIMM, PERC 13, GPU (anatomy and simulator).
- Racks and facility: XE9712, IR7000, PowerRack, Kyber. Storage: PowerStore, H710, PowerMax. Network: Z9964F, E3200, SN6600, Quantum-X Photonics.
- Client devices: XPS 14, Pro Precision 5, Pro Rugged 14, Area-51, Pro Max Tower T2, UltraSharp 52, Alienware OLED 39, Pro 5 Wireless Headset.
- One-idea twins: ME5284, A3100, XE7100, sFlow, Alienware Pro Headset, Alienware 34 QD-OLED, Pro 14, Z9864F, DS7730B.
- Physics and composition: PhysicsCDU, PhysicsRackPower, PhysicsCompute, R760Thermal, compose.

Not done, so treat with care:

- About 50 of 380 twins were opened. Items that name a twin I did not open say what the code or the component table states, not what the page looks like.
- The live site may be behind `main`. The local `site/` folder is from 19 December and lacks the newer twins, so I did not use it.
- No real phone or touch screen: phone captures are Chrome at 390 px with touch emulation.
- Headless Chrome only. The five "Dell's picture could not be loaded" pages may load for a person; one item asks for that check.
- I did not run the frontend builds, the gallery or any test, and I measured no frame rate. Where an item gives a speed or size target it is a target.
- I did not measure the size of any 3D library. The item on WebGL exists to do that.
- Use cases, Components and Labs pages, `Learn/`, `scenarios/`, `CustomerSetup/` and the hub were not looked at.
- Earlier proposals were compared by script on titles and by keyword search of their text; I read the near matches (IMP-004, 006, 007, 009, 192, 309, 1239, 1271, the third set's R940 item, future_enhancements 15 and 21). I did not read all 1,700 earlier items in full.

## Counts

| Section | Items | IDs |
|---|---|---|
| The isometric stage: framing, camera and honest depth | 12 | IMP-1301 to IMP-1312 |
| Select a part and fly to it | 10 | IMP-1313 to IMP-1322 |
| Inside a part: levels of detail and cutaways | 12 | IMP-1323 to IMP-1334 |
| Orbit and a real third dimension | 8 | IMP-1335 to IMP-1342 |
| Zoom tied to the trace, the tour, the photo and the link | 9 | IMP-1343 to IMP-1351 |
| Phones, keyboard and reduced motion | 8 | IMP-1352 to IMP-1359 |
| More twins and more product shapes in the isometric view | 12 | IMP-1360 to IMP-1371 |
| Close-ups on named twins | 14 | IMP-1372 to IMP-1385 |
| Other things the screenshots showed | 15 | IMP-1386 to IMP-1400 |
| Total | 100 | IMP-1301 to IMP-1400 |

85 items are about zooming in on components (the first eight sections); 15 are other visual improvements.

| Priority | Items |
|---|---|
| P1 | 30 |
| P2 | 53 |
| P3 | 17 |

| Effort | Items |
|---|---|
| S, up to a day | 39 |
| M, a few days | 52 |
| L, a week or more | 9 |

## Build first

In this order. Each line says why it is where it is.

- **IMP-192, the isometric frame and labels.** Not in this set and not built. It fits the frame to the machine and gives labels leaders; the items that frame and label the isometric view stand on it directly, and the rest look poor without it.
- **IMP-1360, one helper that gives a chassis depth by kind of part.** An afternoon's work that makes every later adoption one line.
- **IMP-1302, frame what the camera points at, not its floor rectangle.** Makes the tour's isometric steps worth looking at; the fault is visible in two screenshots.
- **IMP-1301, give the isometric view the reader's pan and zoom.** The reader's zoom. Fly-to, deep links, touch and the overview all need it.
- **IMP-1357, turn every new movement into a cut under reduced motion, and check it.** Set the reduced-motion rule before the movements exist, not after.
- **IMP-1313, fly the camera to a part when it is chosen.** The owner's request in one item: choose a part, go to it.
- **IMP-1308, ghost whatever stands in front of the selected part.** Without it a flown-to part can still be hidden behind its neighbour.
- **IMP-1343, offer the isometric view on the trace page.** Small, and it puts the view where the trace is played.
- **IMP-1355, one keyboard model for moving among parts in the isometric view.** Keyboard access has to arrive with fly-to, or the isometric view gets worse for keyboard users as it gets better for the mouse.
- **IMP-1323, let a region carry a map of its own inside.** The data model for insides. Nothing in the close-up sections can be drawn honestly before it.
- **IMP-1326, draw a count as that many things.** The cheapest real detail: counts the twins already state, drawn as things.
- **IMP-1336, turn the machine in quarter turns.** Quarter turns give the far side of the machine for no new dependency, and settle whether a 3D library is still wanted.

After these, the PowerEdge family adoption (IMP-1361) and the upright racks (IMP-1362, IMP-1363) carry the view to the twins where stacking is the story, and the named close-ups can be built one at a time.

## Decisions for the owner

- **A 3D library, yes or no.** The median frontend is about 92 KB gzipped and `budgets.json` fails a bundle 20% over its size. A WebGL library would be a separate, lazily loaded chunk larger than the page. My recommendation: build quarter turns and orbit in SVG first (IMP-1336, IMP-1338), run the one-twin spike (IMP-1341), and decide on its measurements. If the answer is yes, `budgets.json` needs a rule for lazy chunks.
- **Illustrative interiors.** May a part's inside be drawn when it is labelled illustrative, as heights are today, or only when sourced? This set assumes the first (IMP-1323, IMP-1325). If only sourced interiors are allowed, the counts item (IMP-1326) and the named close-ups that use counts still stand; the processor stack (IMP-1374) and the shapes item (IMP-1340) do not.
- **IMP-192's priority.** It was filed P3. This set makes it a prerequisite. Raise it, or accept that the isometric items start with it.
- **Which twins get the isometric view next.** I propose the ten shared-module PowerEdge twins, then racks. The alternative is the newest flagships (XE9685L, XE9785L, XE8640) first.
- **Golden digests.** Every twin that gains depth, a count or a detail changes its `/api/anatomy` digest and needs `scripts/golden.py --accept` with a reason. That is by design, but it is one acceptance per twin.
- **Dell's photos in close-ups.** IMP-1348 shows a crop of a photo the page already displays, with its credit. It does not store or restyle the photo. Say if even that is too much.
- **The default view.** Top-down stays the default and the reference drawing throughout. Say if the isometric view should open first on twins that have it.

## The isometric stage: framing, camera and honest depth

The isometric drawing today is a fixed picture: it cannot be zoomed, it is small on its stage, and it leaves out things the top-down map shows. These items make it a stage the reader can move in. IMP-192 (fit the frame to the machine, labels with leaders) is not built; several items here stand on it.

#### IMP-1301. Give the isometric view the reader's pan and zoom

- **Where:** `packages/twin-ui/src/components/isometric/IsoView.tsx`, `packages/twin-ui/src/components/panzoom/usePanZoom.ts`, `packages/twin-ui/src/components/panzoom/PanZoomControls.tsx`; the `IsoMap.tsx` of `DellPowerEdgeR760`, `DellPowerEdgeR760xa`, `DellPowerEdgeXE9680`, `NvidiaVeraRubinNVL72`
- **Now:** The top-down map has plus, minus, Reset, wheel, pinch, drag and an overview. `IsoView` takes a camera only from the tour, so on the anatomy page the isometric drawing has no zoom control at all (screenshots `iso1/r760-iso.png`, `iso2/xe-iso.png`).
- **Change:** Feed `usePanZoom`'s camera (map coordinates) to `IsoView` outside a tour and draw `PanZoomControls` over the stage. Same limits: 8x, clamped to the map.
- **Done when:** On all four twins plus zooms the isometric drawing to 8x; Reset gives back the exact default view box; the hit-target survey in `e2e/isometric.check.mjs` passes at 3x.
- **Priority:** P1
- **Effort:** M
- **Depends on:** IMP-192

#### IMP-1302. Frame what the camera points at, not its floor rectangle

- **Where:** `packages/twin-ui/src/components/isometric/IsoView.tsx`
- **Now:** A camera box is projected by its four floor corners plus head-room for every possible lift. On `#tour/memory-training` the top-down map fills the stage with the lit DIMM banks; in the isometric view the same step shows the whole server at about 40% of the stage width with the lit banks a sixth of it (`iso2/r760-tour-iso-sig.png` against `zoom/r760-tour-top.png`).
- **Change:** Compute the view box from the projected eight corners of the regions the camera box contains, at their current lift, plus padding. Head-room is added only for lifts that are on screen.
- **Done when:** In the isometric tour the lit regions span at least 60% of the stage width on R760 `memory-training`, XE9680 `domain-stops-at-eight` and NVL72 `tray-without-cables`; nothing lit is clipped.
- **Priority:** P1
- **Effort:** M
- **Depends on:** IMP-192

#### IMP-1303. Hold label size steady while zooming, so zoom makes room instead of big letters

- **Where:** `packages/twin-ui/src/components/isometric/IsoView.tsx`, `packages/twin-ui/src/components/panzoom/camera.ts`, the map components that take `camera`
- **Now:** Zoom scales everything. At 3x on the XE9712 anatomy the stage shows three boxes with 40 px letters, "2x Grace" and "Tray 3", and nothing new (`zoom/xe9712-zoom3.png`).
- **Change:** A shared `labelScale(camera)` helper: label font size in screen pixels stays between 11 and 16 while the camera zooms, in both views. The freed space is what the detail items in the next section fill.
- **Done when:** At 1x, 2x, 4x and 8x no map label renders above 18 px or below 11 px on the four isometric twins and on `DellPowerEdgeXE9712`.
- **Priority:** P2
- **Effort:** M

#### IMP-1304. Print front and rear on the isometric floor

- **Where:** `packages/twin-ui/src/components/isometric/IsoView.tsx`; `DellPowerEdgeR760/frontend/src/components/ChassisView.tsx` (where the captions are today)
- **Now:** The top-down map prints "FRONT — drive bay" and "REAR — power & I/O". The isometric floor is a bare diamond; nothing says which end is the front.
- **Change:** Pass the two captions to `IsoView` and set them along the front and rear floor edges, in the floor's plane. Move the caption text from the frontend to the anatomy response while doing so, since drawn words should come from the backend.
- **Done when:** Both captions are readable in the isometric view of all four twins, at 1440 and 390 px, and the strings come from `/api/anatomy`.
- **Priority:** P2
- **Effort:** S

#### IMP-1305. Draw the map's links in the isometric view

- **Where:** `packages/twin-ui/src/components/isometric/IsoView.tsx`; `NvidiaVeraRubinNVL72`, `DellPowerEdgeXE9680`, `DellPowerEdgeR760xa`
- **Now:** The NVL72 top-down map draws dashed mate lines from each bay and superchip to the manifold and midplane, and the XE9680 tour draws the NVLink lines to the switch (`iso2/vr-top.png`, `zoom/xe-tour-top.png`). The isometric view of the same twins draws boxes only: the tray's one idea, ten mates and no cable, is not in the picture.
- **Change:** `IsoView` takes `links`: polylines in map coordinates with a height, projected and painted after the boxes they join. Each `IsoMap.tsx` passes the links its top-down map already draws.
- **Done when:** The isometric view shows as many links as the top-down map on all three twins, and a lit link in a tour step is lit in both.
- **Priority:** P1
- **Effort:** M

#### IMP-1306. Explode by a slider, and leave footprints where parts came from

- **Where:** `packages/twin-ui/src/components/isometric/IsoView.tsx`, `packages/twin-ui/src/components/isometric/isometric.css`
- **Now:** "Explode layers" is on or off. On the R760 the lifted DIMM banks and processors float in front of the fan wall and hide fans 1 to 4, and nothing ties a lifted part to its place (`iso1/r760-explode.png`).
- **Change:** Replace the button's two states with a 0 to 100% separation slider (the button stays and toggles 0 and 100). Each lifted box leaves a dashed outline of its footprint on the level below, with a thin vertical line at one corner.
- **Done when:** At any slider value every lifted region has a footprint outline; the slider works with arrow keys and has a label; under reduced motion it moves in steps without a transition.
- **Priority:** P1
- **Effort:** M

#### IMP-1307. Lift one level at a time

- **Where:** `packages/twin-ui/src/components/isometric/IsoView.tsx`
- **Now:** All levels lift together. To see the system board the reader must explode the whole machine.
- **Change:** One chip per stacking level (from `levelsOf`), named by the kinds on it, for example "Cards and risers". Pressing a chip lifts and ghosts that level and everything above it.
- **Done when:** On the R760, pressing the top level's chip shows all six fans and the board beneath; chips are buttons with `aria-pressed`; the chassis floor level has no chip.
- **Priority:** P2
- **Effort:** M
- **Depends on:** IMP-1306

#### IMP-1308. Ghost whatever stands in front of the selected part

- **Where:** `packages/twin-ui/src/components/isometric/IsoView.tsx`
- **Now:** Boxes are painted back to front, so a part behind a taller one is covered: on the exploded R760 fans 1 to 4 disappear behind the lifted DIMM banks. A keyboard user can select such a part without being able to see it. Two of my scripted clicks on isometric boxes timed out; I did not establish why.
- **Change:** When a region is selected or focused, every region painted after it whose screen box overlaps it is drawn at 25% opacity with no pointer events.
- **Done when:** For every region of the four twins, selected by keyboard, at least 70% of its top face is unobstructed (sampled with `isPointInFill`, as the check already does).
- **Priority:** P1
- **Effort:** M

#### IMP-1309. Give thin plates an edge and a shadow so height can be read

- **Where:** `packages/twin-ui/src/components/isometric/IsoView.tsx`, `packages/twin-ui/src/components/isometric/isometric.css`
- **Now:** Side faces are the top colour under a flat black overlay. Where most regions are thin plates, as on the NVL72 tray, the drawing reads as a flat floor plan turned 45 degrees (`iso2/vr-iso.png`).
- **Change:** A lighter top edge on every box and a soft shadow on the level below, offset by the box's height. Colours still come from the twin's `paint`.
- **Done when:** In the NVL72 isometric view the superchips and the midplane are visibly at different heights in a screenshot at 1440 px; contrast of every label against its face is unchanged.
- **Priority:** P3
- **Effort:** S

#### IMP-1310. Put the view controls on the stage

- **Where:** `packages/twin-ui/src/components/isometric/IsoView.tsx` (`IsoSwitch`), `packages/twin-ui/src/components/tour/TourPlayer.tsx`
- **Now:** On the anatomy page the three buttons sit above the stage and the "Heights are illustrative" sentence touches its top edge. In the tour they sit in the step-list column, wrap onto two rows and push the trace line and sources down (`iso2/r760-tour-iso-sig.png`).
- **Change:** One compact segmented control in the stage's top-left corner, opposite the zoom buttons, in both places. The sentence becomes the stage's caption underneath.
- **Done when:** The tour's side column holds no view buttons; the control is reachable by Tab before the first region; the sentence is still on screen whenever the isometric view is.
- **Priority:** P2
- **Effort:** S

#### IMP-1311. Keep the top-down overview as the isometric view's compass

- **Where:** `packages/twin-ui/src/components/panzoom/PanZoomControls.tsx`, `packages/twin-ui/src/components/isometric/IsoView.tsx`
- **Now:** The overview that appears when the top-down map is zoomed has no counterpart in the isometric view.
- **Change:** When the isometric view is zoomed or turned, show the same small top-down overview with the visible window, the selected part and an arrow for the direction of view.
- **Done when:** Clicking a part in the overview selects it in the isometric view; the overview is hidden at the default view.
- **Priority:** P2
- **Effort:** S
- **Depends on:** IMP-1301

#### IMP-1312. Say which heights are measured and which are drawn for order

- **Where:** `DellPowerEdgeR760/backend/app/models.py`, `DellPowerEdgeR760/backend/app/anatomy.py` (`_DEPTH`), `packages/twin-ui/src/components/isometric/IsoView.tsx`
- **Now:** Every `z` and `height` is illustrative and one sentence says so for the whole drawing. A 2U chassis height or a DIMM's height are published figures the twins could cite.
- **Change:** An optional `depth_source` beside `z` and `height`: absent means illustrative, otherwise a source label and URL. Illustrative boxes keep today's look; sourced ones get solid vertical edges, and the caption counts them ("3 of 19 heights are from Dell's manual").
- **Done when:** A test fails a `depth_source` without a URL; with none set, `/api/anatomy` is byte-identical to today's.
- **Priority:** P2
- **Effort:** M

## Select a part and fly to it

Selecting a part today outlines it and fills a side panel. The camera does not move. These items make selection a movement toward the part, in both views.

#### IMP-1313. Fly the camera to a part when it is chosen

- **Where:** `packages/twin-ui/src/components/panzoom/usePanZoom.ts`, `packages/twin-ui/src/components/panzoom/camera.ts`, `packages/twin-ui/src/components/tour/motion.ts`, `packages/twin-ui/src/components/isometric/IsoView.tsx`
- **Now:** Click or Enter on a region selects it and the view stays where it was. Small parts such as BOSS-N1, the PERC or the battery stay a few pixels wide.
- **Change:** A shared `focusRegion(id)`: tween the camera (the tour's `motion.ts`) until the part and a margin fill about 60% of the stage, in 400 ms. Escape, or a click on empty floor, returns to the view before.
- **Done when:** On the four isometric twins and three top-down twins, choosing any region leaves it between 40% and 70% of the stage width; Escape restores the previous view box exactly.
- **Priority:** P1
- **Effort:** M
- **Depends on:** IMP-1301

#### IMP-1314. Dock the part's card beside the part

- **Where:** `DellPowerEdgeR760/frontend/src/components/AnatomyPage.tsx` and its siblings; a new shared `PartCard` in `packages/twin-ui`
- **Now:** The pinned description appears in the right column, a screen-width away from the part and below the overview text.
- **Change:** When the camera has flown to a part, show its name, kind and description in a card on the stage beside it, joined by a short line. The side column keeps the overview.
- **Done when:** The card never covers the focused part; it has a close button and closes on Escape; at 390 px it is a sheet under the stage.
- **Priority:** P2
- **Effort:** M
- **Depends on:** IMP-1313

#### IMP-1315. Show where the reader is: machine, then part

- **Where:** new shared component in `packages/twin-ui`; `packages/twin-ui/src/components/panzoom/PanZoomControls.tsx`
- **Now:** Once zoomed, nothing names what is on screen or offers the way back except Reset.
- **Change:** A small path in the stage toolbar, "PowerEdge R760 / System board / CPU 1", each name a button that flies to that level. It is part of the toolbar, not a line above the page title.
- **Done when:** The path always matches the focused region; every segment is a button with an accessible name; it is absent at the default view.
- **Priority:** P2
- **Effort:** S
- **Depends on:** IMP-1313

#### IMP-1316. Step to the next part without zooming out

- **Where:** `packages/twin-ui/src/components/a11y/neighbour.ts`, `packages/twin-ui/src/components/panzoom/usePanZoom.ts`
- **Now:** To look at six fans one after another the reader must return to the whole map six times.
- **Change:** While a part is focused, Previous and Next in the part card, and the arrow keys, fly to the neighbouring part in that direction, using the rule `neighbour.ts` already has.
- **Done when:** From Fan 1 on the R760, pressing Down five times visits Fan 2 to Fan 6 in order, each framed.
- **Priority:** P2
- **Effort:** S
- **Depends on:** IMP-1313

#### IMP-1317. Make the parts list a way to travel

- **Where:** `packages/twin-ui/src/components/legend/Legend.tsx`; the anatomy pages
- **Now:** The "Blocks" card lists kinds, not parts, and sits below the fold under Overview and Specs.
- **Change:** Under each kind, list its parts by label. Choosing one selects it and flies to it. Hovering one outlines it on the map.
- **Done when:** Every region of the anatomy is in the list exactly once; choosing any of them frames it; the list is a real list for screen readers.
- **Priority:** P2
- **Effort:** M
- **Depends on:** IMP-1313

#### IMP-1318. Find a part by typing its name

- **Where:** `GPU/frontend/src/components/AnatomyPage.tsx` (has "find a region"); move to `packages/twin-ui`
- **Now:** Only the GPU twin has a search box on its anatomy map. On the other twins a reader who wants the iDRAC has to read every label.
- **Change:** Share GPU's box. Matches in labels and descriptions are listed as the reader types; Enter flies to the first.
- **Done when:** Typing "boss" on the R760 and pressing Enter frames BOSS-N1; no match says so in words.
- **Priority:** P3
- **Effort:** M
- **Depends on:** IMP-1313

#### IMP-1319. Double-click to go in, double-click the floor to come out

- **Where:** `packages/twin-ui/src/components/panzoom/usePanZoom.ts`
- **Now:** Double-click and double-tap do nothing on the maps.
- **Change:** Double-click or double-tap on a part flies to it; on empty floor it steps out one level, then to the default view.
- **Done when:** Covered in `e2e/keyboard.spec.ts` with mouse and touch; a single click still only selects.
- **Priority:** P2
- **Effort:** S
- **Depends on:** IMP-1313

#### IMP-1320. Frame every part of one kind

- **Where:** `packages/twin-ui/src/components/legend/Legend.tsx`, `packages/twin-ui/src/components/panzoom/usePanZoom.ts`
- **Now:** The legend's kinds are labels. There is no way to ask "where is all the cooling".
- **Change:** A kind in the legend is a button: it frames the bounding box of all parts of that kind and ghosts the rest.
- **Done when:** Pressing Cooling on the R760 frames the six fans and fades every other part; pressing it again restores the view.
- **Priority:** P2
- **Effort:** S
- **Depends on:** IMP-1313

#### IMP-1321. Stay on the same part when switching between top-down and isometric

- **Where:** `packages/twin-ui/src/components/isometric/IsoView.tsx` (`useIsoMode`), `packages/twin-ui/src/components/panzoom/usePanZoom.ts`
- **Now:** Switching views redraws from the default frame, and the isometric view has no camera to carry over.
- **Change:** Keep the focused region across the switch and frame it in the new view.
- **Done when:** With CPU 2 focused top-down, pressing Isometric shows CPU 2 framed and still selected, and back again.
- **Priority:** P2
- **Effort:** S
- **Depends on:** IMP-1301

#### IMP-1322. Tilt from the flat map into the isometric view

- **Where:** `packages/twin-ui/src/components/isometric/IsoView.tsx`, `packages/twin-ui/src/components/tour/motion.ts`
- **Now:** The switch is a cut: one drawing is replaced by another and the reader has to match the parts up again.
- **Change:** Interpolate the projection from straight-down to isometric over 500 ms, heights growing from zero. Under reduced motion it stays a cut.
- **Done when:** A recording at 10 frames shows every region moving along a continuous path; with `prefers-reduced-motion` there is one frame before and one after.
- **Priority:** P2
- **Effort:** M

## Inside a part: levels of detail and cutaways

Zooming today enlarges the same rectangle. These items give a part an inside, and keep the repo's rule: what is drawn comes from the anatomy, and an interior is either sourced or labelled illustrative.

#### IMP-1323. Let a region carry a map of its own inside

- **Where:** `twinkit/models.py` (shared model), `DellPowerEdgeR760/backend/app/models.py` as the first adopter
- **Now:** A region is a rectangle with a label and a description. `IdeaRegion` has `parent` and `grid`; the chassis twins have neither.
- **Change:** An optional `detail` on a region: child regions in the part's own coordinates, plus `provenance`, which is either `illustrative` or a source label and URL. A shared check: children lie inside the part and do not overlap.
- **Done when:** A twin with no `detail` serves a byte-identical `/api/anatomy`; the check runs in `twinkit.testing`; the R760 has one part with a detail.
- **Priority:** P1
- **Effort:** L

#### IMP-1324. Show a part's inside when it is large enough on screen

- **Where:** `packages/twin-ui/src/components/isometric/IsoView.tsx`, the top-down map components, `packages/twin-ui/src/components/panzoom/camera.ts`
- **Now:** There is one level of detail at every zoom.
- **Change:** When a part with a `detail` passes about 40% of the stage width, fade its label to the top edge and draw its children; below 25%, draw it as one box again. Three levels at most: machine, assembly, component.
- **Done when:** On the R760, flying to a part with a detail shows its children and flying out hides them; no child is drawn under 6 px wide; the step works with the keyboard alone.
- **Priority:** P1
- **Effort:** L
- **Depends on:** IMP-1323, IMP-1303, IMP-1313

#### IMP-1325. Stamp every interior with where it comes from

- **Where:** the shared part card (new, `packages/twin-ui`); `twinkit/testing.py`
- **Now:** One sentence covers all heights. Interiors would add many more drawn facts.
- **Change:** Whenever a detail is on screen, its card says "Interior: illustrative" or "Interior: from" and the source link. A test refuses a detail without provenance.
- **Done when:** No detail can be served without one of the two; the words are on screen in the e2e check whenever children are drawn.
- **Priority:** P1
- **Effort:** S
- **Depends on:** IMP-1323

#### IMP-1326. Draw a count as that many things

- **Where:** `twinkit/models.py`; first `DellPowerEdgeR760`, `DellPowerEdgeXE9680`, `DellPowerStore`
- **Now:** "8x DDR5 DIMM", "24x 2.5" drive bay", "6x PSU" and "2x Xeon + 32 DIMM" are single boxes with a number in the label.
- **Change:** An optional `grid` on a chassis region, columns by rows, as `IdeaRegion` already has. When zoomed in, the box is drawn as that many equal units; zoomed out, as today. The number comes from the anatomy, never from parsing the label.
- **Done when:** The R760's DIMM bank shows eight sticks when framed; a test checks `grid` against the count the catalog or spec gives for the same part.
- **Priority:** P1
- **Effort:** M

#### IMP-1327. Cut the machine open along a plane

- **Where:** `packages/twin-ui/src/components/isometric/IsoView.tsx`
- **Now:** To see under a tall part the reader must explode everything.
- **Change:** A "Cut" slider moves a vertical plane from front to rear. Boxes in front of it are removed, boxes it crosses are drawn cut with a hatched face.
- **Done when:** On the XE9680, moving the plane past the fan wall shows the GPU field's full side; the slider has keyboard steps and a label; under reduced motion it snaps.
- **Priority:** P2
- **Effort:** L

#### IMP-1328. Draw the lid and the air shroud as parts that come off

- **Where:** `DellPowerEdgeR760/backend/app/anatomy.py`, `DellPowerEdgeR760/backend/app/tour.py`
- **Now:** The R760 tour says "Lid off" and "With the air shroud off", but neither is drawn; the machine is open from the first step.
- **Change:** Two regions of a `cover` kind at the top level, drawn translucent in the isometric view and as an outline top-down. The tour's steps remove them; on the anatomy page they start removed with a "Lid on" button.
- **Done when:** At the tour's first step the lid is on; at "Lid off: six fans at full roar" it lifts away; the top-down map's default picture is unchanged.
- **Priority:** P2
- **Effort:** M

#### IMP-1329. Open one part without exploding the whole machine

- **Where:** `packages/twin-ui/src/components/isometric/IsoView.tsx`
- **Now:** Explode acts on the chassis as a whole.
- **Change:** A focused part with a `detail` gets its own "Open": its children lift apart in place, for example heat sink above processor above socket, while the rest of the machine stays assembled and ghosted.
- **Done when:** Opening CPU 1 on the R760 moves only its children; closing restores it; the chassis explode state is untouched.
- **Priority:** P2
- **Effort:** M
- **Depends on:** IMP-1323

#### IMP-1330. Magnify a small part in a round inset

- **Where:** new shared component in `packages/twin-ui`; `packages/twin-ui/src/components/isometric/IsoView.tsx`
- **Now:** Flying in loses the whole machine from view. For a quick look at a small part that is more than the reader asked for.
- **Change:** Hover or focus for half a second on a part under 40 px wide shows a 4x round inset beside it with a line to the part. It is a second view of the same SVG, not a picture.
- **Done when:** On BOSS-N1 and the battery of the R760 the inset appears for mouse and keyboard; it never covers the part; it is off under reduced motion unless the reader presses a key for it.
- **Priority:** P2
- **Effort:** M

#### IMP-1331. Give labels a long form for close range

- **Where:** `twinkit/models.py`; anatomy modules of the adopting twins
- **Now:** A label is one string for every zoom: "CPU 1 · Xeon Scalable" is too long at overview size and says little when the part fills the stage.
- **Change:** An optional `label_long`, shown when the part is framed: for the R760's CPU 1, the socket's processor family and core limit as the Specs card gives them.
- **Done when:** Where `label_long` exists it is shown only above the size threshold; a test checks every number in it also appears in the twin's catalog or specs.
- **Priority:** P2
- **Effort:** S
- **Depends on:** IMP-1303

#### IMP-1332. Offer the levels as a ladder

- **Where:** `packages/twin-ui/src/components/panzoom/PanZoomControls.tsx`
- **Now:** Nothing tells the reader that a deeper level exists before they zoom into it.
- **Change:** A stepper beside the zoom buttons naming the levels this twin has, for example "Chassis, Board, Part". A level with no data is not listed.
- **Done when:** The ladder lists only levels present in the anatomy; choosing one frames the focused part at that level.
- **Priority:** P3
- **Effort:** S
- **Depends on:** IMP-1324

#### IMP-1333. Continue from a part into the twin that models it

- **Where:** `twinkit/models.py`; `crossrefs.json` (built by `scripts/gen_crossrefs.py`); the shared part card
- **Now:** The R760 draws a PERC, a DIMM bank and an iDRAC; `DellPERC13`, `DDR5DIMM` and `DellIDRAC` are twins of those parts. The close-up of the part and the twin of the part do not know each other.
- **Change:** An optional `twin` on a region. At the deepest level the card offers "Open the PERC 13 twin", which opens that twin's anatomy page. Links are relative, so the static site works.
- **Done when:** Every `twin` value names a built component (checked against `components.json`); the link works on the static build.
- **Priority:** P2
- **Effort:** M
- **Depends on:** IMP-1313

#### IMP-1334. Add a side view made from the same heights

- **Where:** `packages/twin-ui/src/components/isometric/IsoView.tsx`
- **Now:** Stacking is shown only in projection, where rear parts hide behind front ones.
- **Change:** A third view, "Side": the machine in profile from `x`, `z` and `height`, with the same colours and the same illustrative caption. It is where "what sits over what" is plainest.
- **Done when:** The side view draws every region of the four twins; selection and the lit set match the other views.
- **Priority:** P3
- **Effort:** M

## Orbit and a real third dimension

There is no three-dimensional view in the repository: no WebGL, no three.js, no CSS 3D. The isometric view is one fixed projection of boxes. These items say what can be had without a 3D library, and what a library would add and cost. The order is deliberate: the first four need no new dependency.

#### IMP-1335. Describe the scene once, for any renderer

- **Where:** new pure module beside `packages/twin-ui/src/components/isometric/IsoView.tsx`
- **Now:** `IsoView` turns regions straight into polygons. A second renderer would have to repeat the lift, level and paint rules.
- **Change:** A pure `buildScene(regions, state)` that returns boxes, links, lifts and labels in three coordinates. `IsoView` draws from it. It is the seam the repo's design principle asks for: the renderer is swappable.
- **Done when:** `IsoView`'s output is pixel-identical before and after on the four twins; the scene function has unit tests and imports no React.
- **Priority:** P2
- **Effort:** M

#### IMP-1336. Turn the machine in quarter turns

- **Where:** `packages/twin-ui/src/components/isometric/IsoView.tsx` (`project`, `paintOrder`)
- **Now:** The viewer always looks from the front-right corner. The rear of the R760, where the power supplies, risers and network card are, is always the far side.
- **Change:** Four viewpoints, one per corner, with "Turn left" and "Turn right" buttons. `project` and `paintOrder` take the viewpoint; the visible side faces change with it.
- **Done when:** From each of the four corners the hit-target survey passes on all four twins; two turns from the default put the R760's PSUs nearest the viewer.
- **Priority:** P1
- **Effort:** M

#### IMP-1337. A small cube that shows and sets the direction of view

- **Where:** new shared component in `packages/twin-ui`
- **Now:** There is no cue for which way the reader is looking.
- **Change:** A cube in the stage corner with Front, Rear, Left, Right and Top on its faces. Clicking a face turns to that view; Top is the existing top-down map.
- **Done when:** The cube always agrees with the view; each face is a button with a name; it is hidden at 390 px, where the turn buttons remain.
- **Priority:** P2
- **Effort:** S
- **Depends on:** IMP-1336

#### IMP-1338. Orbit freely by dragging, still in SVG

- **Where:** `packages/twin-ui/src/components/isometric/IsoView.tsx`
- **Now:** The projection is one fixed matrix.
- **Change:** Let yaw take any angle and pitch run between 20 and 70 degrees. Boxes are axis-aligned and do not intersect, so painting back to front stays exact from any angle. Labels turn upright when their face is too oblique to read.
- **Done when:** Dragging orbits at 30 frames a second or better on the NVL72 tray and the R760; at every 15 degrees of yaw the hit-target survey passes; the keys `[` and `]` turn by 15 degrees.
- **Priority:** P2
- **Effort:** L
- **Depends on:** IMP-1336

#### IMP-1339. Offer perspective as well as the parallel view

- **Where:** `packages/twin-ui/src/components/isometric/IsoView.tsx`
- **Now:** Isometric drawings show far parts as large as near ones, which is right for a diagram and wrong for a sense of depth in a deep 2U chassis.
- **Change:** A "Perspective" toggle that adds a perspective divide to the projection. Parallel stays the default.
- **Done when:** In perspective the rear edge of the R760's floor is visibly shorter than the front edge; hit targets still match faces.
- **Priority:** P3
- **Effort:** M
- **Depends on:** IMP-1338

#### IMP-1340. Allow shapes other than boxes

- **Where:** `twinkit/models.py`; the scene module
- **Now:** Every part is a box. Fans, capacitors and heat pipes are not, and a laptop hinge or a headset band cannot be a box at all.
- **Change:** An optional `shape`: box, cylinder, rounded slab or L-shape, each drawn from a few polygons. Illustrative unless sourced, like heights.
- **Done when:** The R760's fans are drawn as cylinders in a frame in the isometric view; a twin with no `shape` is unchanged.
- **Priority:** P3
- **Effort:** L
- **Depends on:** IMP-1335

#### IMP-1341. Try a WebGL view on one twin, measure it, then decide

- **Where:** `DellPowerEdgeR760/frontend`; `budgets.json`, `scripts/check_budgets.py`; `docs/STATIC_HOSTING.md`
- **Now:** The median frontend is about 92 KB gzipped (382 entries in `budgets.json`, largest 117 KB) and ceilings sit 20% above each. A WebGL library would be larger than the page that loads it. I did not measure one; that is the point of this item.
- **Change:** A spike on the R760 only: a "3D" button that loads a separate chunk on first press and draws the same scene (IMP-1335) with real occlusion, perspective and lighting. Keep the SVG views as the default and the fallback. Write down the chunk size, first-frame time on a mid-range phone, and what broke in the static build and in headless tests.
- **Done when:** A page of measurements exists; no page downloads the chunk before the button is pressed; with WebGL unavailable the button is absent and every existing check passes.
- **Priority:** P2
- **Effort:** L
- **Depends on:** IMP-1335

#### IMP-1342. Play one slow turn of the machine

- **Where:** `packages/twin-ui/src/components/isometric/IsoView.tsx`
- **Now:** A reader who does not think to drag never sees the far side.
- **Change:** A "Turn once" button: one full orbit in 12 seconds, stopping where it began. Any input stops it.
- **Done when:** It never starts by itself; under reduced motion the button steps through the four quarter views instead.
- **Priority:** P3
- **Effort:** S
- **Depends on:** IMP-1338

## Zoom tied to the trace, the tour, the photo and the link

The isometric view exists on the anatomy page and in the tour only, and a close-up cannot be linked to.

#### IMP-1343. Offer the isometric view on the trace page

- **Where:** `DellPowerEdgeR760/frontend/src/App.tsx` and the same file in the other three isometric twins
- **Now:** The power-on page, where the trace is played, is top-down only. A reader who chose Isometric on the anatomy page gets the flat map back there (`iso2/r760-main-iso.png`).
- **Change:** Show `IsoSwitch` on the trace page and pass the step's lit regions to `IsoMap` as `active`.
- **Done when:** On each of the four twins, stepping through the whole trace in the isometric view lights the same region ids as top-down on every step.
- **Priority:** P1
- **Effort:** S

#### IMP-1344. Raise the lit part out of the machine on its step

- **Where:** `packages/twin-ui/src/components/isometric/IsoView.tsx`
- **Now:** A lit part gets a yellow outline. In the isometric view a lit part behind others is an outline the reader cannot see.
- **Change:** Lit parts rise by a fifth of the explode gap and their occluders ghost, for as long as the step lights them.
- **Done when:** On R760 step "DDR5 memory training" the four DIMM banks stand clear of the processors; under reduced motion they are raised without a transition.
- **Priority:** P2
- **Effort:** S
- **Depends on:** IMP-1343, IMP-1308

#### IMP-1345. Let a tour step name its view

- **Where:** `twinkit/tour.py`, `twinkit/testing.py` (`assert_tour_invariants`), `packages/twin-ui/src/components/tour/TourPlayer.tsx`
- **Now:** A tour step carries a camera box and a layer to reveal. Whether the reader sees it top-down or isometric is whatever they last chose, so an author cannot plan a step that needs the stack to be visible.
- **Change:** Optional `view` (`top` or `iso`), `explode` (0 to 1) and `turn` on `TourStep`. Absent means "as the reader chose", so every existing tour response is byte-identical. The reader's own switch still overrides.
- **Done when:** The invariants accept the fields and refuse `view: iso` on a twin with no depth; one R760 step uses them; all other tours' golden digests are unchanged.
- **Priority:** P1
- **Effort:** M

#### IMP-1346. Let the tour go inside a part

- **Where:** `twinkit/tour.py`, `packages/twin-ui/src/components/tour/TourPlayer.tsx`
- **Now:** A tour camera stops at the outside of a part.
- **Change:** A step's `region_ids` may name a child, written `cpu1/socket`. The camera flies into the parent first, then frames the child, and the narration's captions stay on.
- **Done when:** The invariants resolve child ids; one step of one tour uses a child and stays within the two-to-six-minute total.
- **Priority:** P2
- **Effort:** M
- **Depends on:** IMP-1323, IMP-1345

#### IMP-1347. Put the view, the part and the zoom in the address

- **Where:** `packages/twin-ui/src/shareLink.ts`; the anatomy pages
- **Now:** `#anatomy/<regionId>` selects a part. The view (top or isometric), exploded state, turn and zoom are lost on reload and cannot be sent to someone.
- **Change:** Extend the hash: `#anatomy/cpu1&view=iso&explode=1&turn=2`. Add "Copy link to this view" to the stage toolbar. Unknown values fall back to the default view, not to an error.
- **Done when:** Opening a copied link shows the same part framed in the same view on the live and the static site; a plain `#anatomy/<regionId>` link still opens as it does today.
- **Priority:** P1
- **Effort:** S
- **Depends on:** IMP-1301

#### IMP-1348. Show the photo's crop of the part beside its close-up

- **Where:** `packages/twin-ui/src/components/photokey/PhotoKey.tsx`, `packages/twin-ui/src/components/livecompare/crop.ts`
- **Now:** The R760 and PowerStore show a product photo with parts outlined, at the size of the whole machine. The photo does not follow the reader's zoom.
- **Change:** When a part with a photo hotspot is focused, the part card shows the photo cropped to that hotspot with the photo's own credit. Nothing new is downloaded or stored.
- **Done when:** Focusing the R760's fan wall shows the fans from Dell's picture in the card; a part with no hotspot shows no picture and no empty frame.
- **Priority:** P2
- **Effort:** M
- **Depends on:** IMP-1314

#### IMP-1349. Say the photo comparison's verdict for the focused part

- **Where:** `packages/twin-ui/src/components/photocompare/verdicts.ts`; the shared part card
- **Now:** Verdicts colour the outlines of all boxes at once, with a key under the view.
- **Change:** In the part card, one line for the focused part: the verdict's label in words. Shown only where verdicts exist, which excludes the static site.
- **Done when:** With verdicts loaded, the card of a part marked "moved" says so; without them the line is absent.
- **Priority:** P3
- **Effort:** S
- **Depends on:** IMP-1314

#### IMP-1350. Show the step's numbers for the part in its close-up

- **Where:** the anatomy and trace models of adopting twins; first `DellPowerEdgeR760`
- **Now:** Telemetry (power draw, fan speed) is a table beside the map. A framed fan shows no speed and a framed supply no watts.
- **Change:** An optional mapping in the anatomy from a region to the `SimState` fields that describe it. The part card prints those fields for the current step. Values come from the trace only; a part with no mapping shows none.
- **Done when:** On the R760, the fan wall's card shows the trace's fan speed for the current step and changes as the cursor moves; the trace response is byte-identical.
- **Priority:** P2
- **Effort:** M
- **Depends on:** IMP-1314, IMP-1343

#### IMP-1351. Use the isometric view for the share image of twins that have one

- **Where:** `scripts/gen_og_images.mjs`, `scripts/gen_thumbnails.py`
- **Now:** Share images and thumbnails are drawn from the top-down map for every twin.
- **Change:** For a twin whose anatomy has depth, render the share image from the isometric view, assembled, at the default turn.
- **Done when:** The four twins' `og.png` show the isometric drawing; every other twin's image is byte-identical.
- **Priority:** P3
- **Effort:** S
- **Depends on:** IMP-192

## Phones, keyboard and reduced motion

On a 390 px phone the isometric drawing in the tour is about 190 px wide and no label can be read (`iso2/xa-tour-iso-phone.png`). The isometric parts are separate tab stops with no arrow keys.

#### IMP-1352. Open the stage full-screen on a phone

- **Where:** new shared control in `packages/twin-ui`; `packages/twin-ui/src/components/isometric/isometric.css`
- **Now:** On a phone the stage is a short strip below a tall header, in both views.
- **Change:** An "Expand" button puts the stage over the whole viewport with the view controls along the bottom edge and the step caption above them. Back closes it.
- **Done when:** At 390 x 844 the expanded R760 isometric drawing is at least 350 px wide; focus is trapped inside while open and returns to the button on close.
- **Priority:** P1
- **Effort:** M

#### IMP-1353. Make touch work in the isometric view

- **Where:** `packages/twin-ui/src/components/panzoom/usePanZoom.ts`, `packages/twin-ui/src/components/isometric/IsoView.tsx`
- **Now:** Pinch and drag exist for the top-down map and, by the note on future_enhancements 21, were never tried on a real touch screen. The isometric view has neither.
- **Change:** Pinch zooms, two fingers pan, one finger scrolls the page, a tap selects and a second tap flies in. Test with Playwright's touch emulation and once on a real phone.
- **Done when:** A touch test in `e2e/` covers pinch, two-finger pan and tap on the R760; the page can still be scrolled with one finger starting on the stage.
- **Priority:** P1
- **Effort:** M
- **Depends on:** IMP-1301

#### IMP-1354. Choose the turn that fits a tall screen

- **Where:** `packages/twin-ui/src/components/isometric/IsoView.tsx`
- **Now:** The isometric diamond is wider than tall, so a portrait phone gives it the short side.
- **Change:** When the stage is taller than wide, start from the quarter turn whose projection is tallest for this anatomy.
- **Done when:** On a 390 px wide stage the default R760 view uses at least 80% of the width and more height than today's.
- **Priority:** P2
- **Effort:** S
- **Depends on:** IMP-1336

#### IMP-1355. One keyboard model for moving among parts in the isometric view

- **Where:** `packages/twin-ui/src/components/a11y/useAccessibleMap.ts`, `packages/twin-ui/src/components/a11y/neighbour.ts`, `packages/twin-ui/src/components/isometric/IsoView.tsx`
- **Now:** The top-down maps move between regions with arrow keys. In the isometric view each of 19 to 40 boxes is its own tab stop, in paint order, and Tab must pass them all to leave the drawing.
- **Change:** One tab stop for the drawing. Arrows move to the neighbour in that screen direction (projected centres), Enter flies in, Escape steps out, E explodes, T switches view, the brackets turn. A "Keys" button lists them.
- **Done when:** `e2e/keyboard.spec.ts` reaches every region of the four twins with arrows alone and leaves the drawing with one Tab.
- **Priority:** P1
- **Effort:** M
- **Depends on:** IMP-1313

#### IMP-1356. Tell a screen reader what a close-up shows

- **Where:** `packages/twin-ui/src/components/a11y/describe.ts`
- **Now:** An isometric box announces its label. Its level, what it sits on and what is inside it are not said.
- **Change:** Extend the description: "CPU 1, compute, on the system board, under its heat sink, part 7 of 19". Announce fly-in and fly-out in a polite live region.
- **Done when:** Unit tests cover the sentence for a part with and without a detail; the live region speaks once per move.
- **Priority:** P2
- **Effort:** S
- **Depends on:** IMP-1313

#### IMP-1357. Turn every new movement into a cut under reduced motion, and check it

- **Where:** `packages/twin-ui/src/components/tour/motion.ts`, `e2e/reduced_motion.check.mjs`
- **Now:** The tour honours reduced motion and the isometric lift has a CSS rule for it. Fly-to, tilt, orbit, the explode slider and the turntable do not exist yet and would each need the same care.
- **Change:** One `moveCamera` path for all of them that jumps when `prefers-reduced-motion` is set. Extend the reduced-motion check to the isometric view of one twin.
- **Done when:** `e2e/run_check.sh reduced_motion DellPowerEdgeR760` passes with the isometric view open, exploded and with a part focused.
- **Priority:** P1
- **Effort:** S

#### IMP-1358. Keep keyboard focus on a part when the paint order changes

- **Where:** `packages/twin-ui/src/components/isometric/IsoView.tsx`
- **Now:** Regions are rendered in paint order. A turn or an explode changes that order, and a focused element that moves in the DOM can lose focus.
- **Change:** Render in a stable order and set the stacking with SVG `<use>` or a separate paint list, or restore focus after each re-sort.
- **Done when:** With a part focused, exploding, collapsing and (once built) turning leave `document.activeElement` on the same region.
- **Priority:** P2
- **Effort:** S

#### IMP-1359. Give small parts a touch target a finger can hit

- **Where:** `packages/twin-ui/src/components/isometric/IsoView.tsx`
- **Now:** On a phone the R760's BOSS-N1 and battery are about 10 px across.
- **Change:** Parts whose on-screen top face is under 44 px get an invisible enlarged hit area where it does not overlap a neighbour's; all parts stay reachable from the parts list.
- **Done when:** At 390 px every region of the four twins can be selected by a tap in the touch test, or from the list.
- **Priority:** P2
- **Effort:** S

## More twins and more product shapes in the isometric view

Four twins have the isometric view. Most other chassis maps I opened are the same kind of drawing and could have it for the cost of heights. Racks, towers, laptops and drawers need one new idea each.

#### IMP-1360. One helper that gives a chassis depth by kind of part

- **Where:** `twinkit/models.py` or a new `twinkit` module; `DellPowerEdgeR760/backend/app/anatomy.py` (`_DEPTH`, `_DEPTH_BY_KIND`)
- **Now:** Each of the four twins wrote its own `_DEPTH` table and `_with_depth`.
- **Change:** A shared `with_depth(anatomy, by_kind, by_id)` with default heights per kind, all marked illustrative. A new twin gets an isometric view from one line and overrides where it knows better.
- **Done when:** The four twins use the helper and serve byte-identical anatomies; the helper is pure and tested.
- **Priority:** P1
- **Effort:** S

#### IMP-1361. Give the ten PowerEdge twins built on the shared module the isometric view

- **Where:** `twinkit/poweredge.py`; `DellPowerEdgeR640`, `DellPowerEdgeR650`, `DellPowerEdgeR6525`, `DellPowerEdgeR660`, `DellPowerEdgeR740`, `DellPowerEdgeR740xd`, `DellPowerEdgeR750`, `DellPowerEdgeR7515`, `DellPowerEdgeR7525`, `DellPowerEdgeR940`
- **Now:** These ten share their models and their chassis drawing, and several are about stacking: the R740xd's mid drive tray over the processors, the R940's second floor, the R750's air shroud. All are flat (`more/r740xd.png`, `more/r750.png`, `more/r940.png`).
- **Change:** Add `z` and `height` to the shared region model, depth through the helper, and `IsoSwitch` on their anatomy pages and tours.
- **Done when:** All ten pass `e2e/run_check.sh isometric`; each golden digest change is accepted with its reason.
- **Priority:** P1
- **Effort:** L
- **Depends on:** IMP-1360

#### IMP-1362. Stand a front-elevation map upright

- **Where:** `packages/twin-ui/src/components/isometric/IsoView.tsx`
- **Now:** `IsoView` assumes the map is a floor plan. The rack twins draw a front elevation (the XE9712's own module says so), and the towers draw a side view. Extruded as a floor plan, a rack would lie on its back.
- **Change:** An `orientation` for the anatomy: `plan` (today) or `elevation`, where the map's vertical axis becomes height and depth is the extruded axis. Explode then pulls trays forward out of the rack.
- **Done when:** The gallery demo (`packages/twin-ui/gallery/demos/IsoViewDemo.tsx`) shows one anatomy in both orientations; hit targets pass in both.
- **Priority:** P1
- **Effort:** M

#### IMP-1363. Draw the XE9712 rack upright with every tray, and zoom from rack to tray

- **Where:** `DellPowerEdgeXE9712/backend/app/anatomy.py`, `DellPowerEdgeXE9712/frontend/src/components/RackView.tsx`
- **Now:** The map draws four compute trays and two switch-tray blocks, and says a real rack carries 18 and 9, "drawn here to keep the pattern readable" (`other/xe9712-anat.png`).
- **Change:** In the upright isometric view draw all 18 compute trays and 9 switch trays as thin slabs at overview size. Flying to a tray shows what the flat map shows for one: its Blackwell, Grace and NIC blocks.
- **Done when:** The isometric rack has 27 trays counted from the anatomy; framing any compute tray shows its three blocks; the top-down map is unchanged.
- **Priority:** P1
- **Effort:** L
- **Depends on:** IMP-1362, IMP-1324

#### IMP-1364. Stand PowerRack's three racks side by side

- **Where:** `DellPowerRack/backend/app/anatomy.py`
- **Now:** Three racks are three columns of boxes on one flat map (`other/powerrack-anat.png`).
- **Change:** Upright isometric view of the three racks. The site's three connections (power, network, coolant) arrive at the rack edges as links; flying to one rack shows its trays or switches.
- **Done when:** Three racks stand in the view; the links drawn equal the ones on the flat map; each rack can be framed.
- **Priority:** P2
- **Effort:** M
- **Depends on:** IMP-1362, IMP-1305

#### IMP-1365. Open the Area-51 tower from its side panel

- **Where:** `DellAlienwareArea51/backend/app/anatomy.py`
- **Now:** The tower is a side view in boxes, with its three fan groups as long bars whose labels run sideways (`other/area51-anat.png`).
- **Change:** Upright isometric view with the side panel off. Flying to "Front fans · 2 x 180 mm · in" shows two fans, "Top fans" three and "Bottom fans" two, each with an arrow pointing into the case: the twin's idea, every fan blows in.
- **Done when:** Seven fans are drawn from counts in the anatomy; all seven arrows point inward; the rear vent has none.
- **Priority:** P2
- **Effort:** M
- **Depends on:** IMP-1362, IMP-1326

#### IMP-1366. Give the one-idea twins' shared map an isometric view

- **Where:** `packages/twin-ui/src/components/ideatwin/IdeaMap.tsx`, `packages/twin-ui/src/components/ideatwin/layout.ts`, `twinkit/oneidea.py`
- **Now:** About 200 twins are drawn by one component, flat. Their regions already have `parent` and `grid`, which is most of what a layered drawing needs.
- **Change:** Optional `z` and `height` on `IdeaRegion`; when any are set, `IdeaTwin` offers the isometric view, with grid cells as small boxes coloured by the step's `Look`. Pilot on two twins.
- **Done when:** A one-idea twin with no depth is byte-identical; two pilots pass the isometric check; `scripts/idea_preview.mjs` can draw the view without a browser.
- **Priority:** P2
- **Effort:** L
- **Depends on:** IMP-1360

#### IMP-1367. Slide the ME5284's drawer out of the box

- **Where:** `DellPowerVaultME5284/backend/app/anatomy.py`, `DellPowerVaultME5284/backend/app/engine.py`
- **Now:** The drawer being out is shown by moving the 42 cells to a block labelled "In front of the rack" (`other/me5284-idea-step.png`).
- **Change:** In the isometric view the upper drawer slides forward out of the enclosure on the step that opens it, its 42 disks as cells, the dead one marked, the cables drawn as the link that lets the other 41 keep working.
- **Done when:** On the step where the drawer is open, 42 cells are outside the box and 42 inside; counts come from the step's `Look`; the ledger is untouched.
- **Priority:** P2
- **Effort:** M
- **Depends on:** IMP-1366

#### IMP-1368. Lift the memory module out of the Pro Precision 5

- **Where:** `DellProPrecision5/backend/app/anatomy.py`
- **Now:** The laptop is a flat board with a bar at the bottom labelled "Base cover (shown removed)" (`more/precision5.png`).
- **Change:** Three levels: base cover, then the LPCAMM2 module on its compression connector, then the mainboard with the soldered parts. Exploding lifts the cover and the module and leaves the board: the twin's signature step, `module-out-board-stays`.
- **Done when:** The isometric view has three levels; at the signature tour step the module is lifted and no mainboard part moves.
- **Priority:** P2
- **Effort:** M
- **Depends on:** IMP-1360

#### IMP-1369. Show the DDR5 module standing, with both faces

- **Where:** `DDR5DIMM/backend/app/anatomy.py`
- **Now:** The module is a thin strip across the top of a stage that is nearly half empty (`other/dimm-anat.png`).
- **Change:** Draw the module upright as it sits in a slot, and let the quarter turn show the other face. Flying to the PMIC, the RCD or one subchannel's DRAMs frames them with their long labels. Which parts sit on which face needs a source or the illustrative stamp.
- **Done when:** Both faces can be reached; the 40 DRAM positions are drawn from a count in the anatomy (32 data, 8 ECC); provenance is shown.
- **Priority:** P2
- **Effort:** M
- **Depends on:** IMP-1362, IMP-1336, IMP-1326

#### IMP-1370. Peel the cold plates off the XE9685L

- **Where:** `DellPowerEdgeXE9685L/backend/app/anatomy.py`
- **Now:** Coolant supply and return are two bars at the top and bottom of a flat map; which parts have a cold plate is not visible (`more/xe9685l.png`).
- **Change:** A cold-plate level over the eight GPUs, the two processors and the NVLink switches, with the coolant lines as links. Lifting that level shows what is liquid-cooled; what stays is what the twelve fans cool. The 70 and 30 shares stay in the ledger, not in the drawing.
- **Done when:** The lifted level covers exactly the parts the anatomy marks as liquid-cooled; the tour's `seventy-liquid-thirty-air` step uses it.
- **Priority:** P2
- **Effort:** M
- **Depends on:** IMP-1360, IMP-1307

#### IMP-1371. Turn the RTX 5090 card over to its connector

- **Where:** `NvidiaGeForceRTX5090/backend/app/anatomy.py`
- **Now:** The card, the cable, the slot and the power supply are stacked bands on a flat map, with the connector's six 12 V pins as six small boxes (`other/rtx5090-anat.png`).
- **Change:** Isometric card with the cooler as a level that lifts off the board. Flying to the 16-pin connector shows the six 12 V pins, six grounds and four sideband pins, SENSE0 and SENSE1 named, with the cable as a link.
- **Done when:** Sixteen pins are drawn from the anatomy; the two sense pins light on the step that reads them.
- **Priority:** P3
- **Effort:** M
- **Depends on:** IMP-1360, IMP-1323

## Close-ups on named twins

Each item names the part to zoom into and what the reader then sees. Numbers quoted are ones the twin already shows; anything beyond them needs a source or the illustrative stamp.

#### IMP-1372. R760: zoom into a DIMM bank and see eight modules

- **Where:** `DellPowerEdgeR760/backend/app/anatomy.py`
- **Now:** Four boxes each say "8x DDR5 DIMM". The tour's longest step is about training all 32 modules, sixteen per processor.
- **Change:** Framing a bank shows eight sticks and which processor they belong to. During the memory-training step the card says how many modules this bank contributes to the 32.
- **Done when:** Four banks of eight, counted from the anatomy; the numbers 16 and 32 in the card are computed from the regions, not typed.
- **Priority:** P1
- **Effort:** M
- **Depends on:** IMP-1326

#### IMP-1373. R760: zoom into the drive bay and count 24 bays

- **Where:** `DellPowerEdgeR760/backend/app/anatomy.py`
- **Now:** The front is one tall box labelled "24x 2.5" drive bay · backplane".
- **Change:** Framed from the front quarter view, the bay shows 24 drive fronts with the backplane behind them as a second layer.
- **Done when:** 24 cells from the anatomy; the backplane is a child region with its own description.
- **Priority:** P2
- **Effort:** S
- **Depends on:** IMP-1326

#### IMP-1374. R760: open a processor into heat sink, processor and socket

- **Where:** `DellPowerEdgeR760/backend/app/anatomy.py`
- **Now:** "CPU 1 · Xeon Scalable" is one box.
- **Change:** A detail of three stacked children that "Open" separates. The card gives the processor options from the Components page. Sizes inside are illustrative and say so.
- **Done when:** Opening CPU 1 shows three children with the illustrative stamp; the options listed equal the catalog's.
- **Priority:** P2
- **Effort:** M
- **Depends on:** IMP-1323, IMP-1329

#### IMP-1375. R760xa: zoom into a GPU riser and see which processor owns it

- **Where:** `DellPowerEdgeR760xa/backend/app/anatomy.py`
- **Now:** Ownership is in the label text, "slot 36 · 350 W DW · CPU 1", at about 6 px in the isometric view (`iso2/xa-iso.png`).
- **Change:** Framing a front riser draws a link from it to its processor and ghosts the other socket's parts. Selecting two cards shows whether their traffic crosses between sockets, which is the twin's idea: four of the six pairs do.
- **Done when:** Each of the four front slots links to the processor the anatomy names; for the six pairs the card's "crosses" count is four.
- **Priority:** P1
- **Effort:** M
- **Depends on:** IMP-1313, IMP-1305

#### IMP-1376. XE9680: continue from an SXM GPU into the H100 die

- **Where:** `DellPowerEdgeXE9680/backend/app/anatomy.py`; `GPU/frontend/src/components/AnatomyPage.tsx`
- **Now:** "SXM GPU 1" to "SXM GPU 8" are eight plain boxes. The `GPU` twin has a full H100 die map with its own deep links.
- **Change:** At the deepest level of an SXM GPU the card offers "Open the H100 die", which opens the `GPU` twin's `#anatomy` page. The way back is the browser's Back.
- **Done when:** The link opens the GPU twin's anatomy on the H100 on the static site; Back returns to the same close-up (with the address item).
- **Priority:** P1
- **Effort:** M
- **Depends on:** IMP-1333, IMP-1347

#### IMP-1377. XE9680: zoom into the NVSwitch and see eight links become one domain

- **Where:** `DellPowerEdgeXE9680/backend/app/anatomy.py`
- **Now:** In the isometric view the switch is a green slab beside the GPUs with no lines (`iso2/xe-iso.png`).
- **Change:** Framing the switch draws its links to the eight GPUs. On the step where the domain forms they light together, and the card shows the trace's "GPUs in domain" going from 0 to 8.
- **Done when:** Eight links; they light on the trace step labelled "NVSwitch fuses eight GPUs into one domain" and not before.
- **Priority:** P2
- **Effort:** M
- **Depends on:** IMP-1305, IMP-1350

#### IMP-1378. Vera Rubin tray: zoom into the midplane and count the ten mates

- **Where:** `NvidiaVeraRubinNVL72/backend/app/anatomy.py`
- **Now:** The manifold and midplane assembly is one long bar. The trace's ledger counts ten blind mates, five for IO and five for liquid.
- **Change:** Framing the assembly shows ten mate points, two per module, named IO or liquid. Each lights on the step where its module slides home, and goes dark on the service step that undoes two.
- **Done when:** Ten points, from the anatomy; the number lit equals the ledger's mate count on every step.
- **Priority:** P1
- **Effort:** M
- **Depends on:** IMP-1323, IMP-1350

#### IMP-1379. Vera Rubin tray: slide a module out instead of lifting it

- **Where:** `NvidiaVeraRubinNVL72/backend/app/anatomy.py`; `packages/twin-ui/src/components/isometric/IsoView.tsx`
- **Now:** In the tour a removed module is lifted straight up and faded. A blind-mate module leaves along the tray, not upward.
- **Change:** An optional `slide` axis on a region. A peeled region with a slide axis moves along it, away from the midplane, and its two mates go dark.
- **Done when:** On the tour step "One module out, two joints undone" one module is displaced along the tray's length and nothing rises.
- **Priority:** P2
- **Effort:** M
- **Depends on:** IMP-1345

#### IMP-1380. R740xd: lift the mid drive tray to find the processors under it

- **Where:** `DellPowerEdgeR740xd/backend/app/anatomy.py`
- **Now:** The twin's idea is drives in three places, with four in the middle over the processors. The flat map draws the mid tray as a bar beside the processors (`more/r740xd.png`).
- **Change:** In the isometric view the mid tray sits above the processor row. Lifting its level shows the processors and DIMMs it covers, which is why those four drives are the ones the fans answer for.
- **Done when:** The mid tray's footprint overlaps the processors in the anatomy; with the tray's level lifted both processors are visible.
- **Priority:** P1
- **Effort:** M
- **Depends on:** IMP-1361, IMP-1307

#### IMP-1381. R750: slide a boot drive out of the back of a running server

- **Where:** `DellPowerEdgeR750/backend/app/anatomy.py`
- **Now:** "BOSS-S2 boot card" is a yellow box among the rear parts (`more/r750.png`). The twin's idea is that it slides out of the back with the server running.
- **Change:** Seen from the rear quarter view, the failed drive's carrier slides out of the card along the chassis depth on the step where the technician removes it, and the replacement slides in, while every other part stays lit.
- **Done when:** On that step one carrier is displaced rearward and the lit set of the other regions does not change.
- **Priority:** P2
- **Effort:** M
- **Depends on:** IMP-1361, IMP-1336, IMP-1379

#### IMP-1382. XPS 14: zoom into the compute tile and count the cores that sleep

- **Where:** `DellXPS14/backend/app/anatomy.py`
- **Now:** "E-cores A", "E-cores B" and "Low-power island" are boxes; four P-cores are drawn one by one (`other/xps14-anat.png`).
- **Change:** Framing the tile draws every core as a cell: four P-cores, four and four E-cores, four in the low-power island, as the overview text gives them. On the battery trace the cores the step reports asleep are dark.
- **Done when:** Sixteen cells from the anatomy; the number lit on each step matches the trace's own fields.
- **Priority:** P2
- **Effort:** M
- **Depends on:** IMP-1326, IMP-1350

#### IMP-1383. PowerStore: zoom into the drive bay and see 21 drives and 4 NVRAM

- **Where:** `DellPowerStore/backend/app/anatomy.py`
- **Now:** The bay is one box; the Specs card says 25 slots, 21 SSD and 4 NVRAM.
- **Change:** Framed, the bay shows 25 slots with the four NVRAM ones in their own colour. On the `mirrored-ack` tour step the NVRAM cells are the ones that light.
- **Done when:** 25 cells, four marked NVRAM, from the anatomy; the Specs card and the cells agree by test.
- **Priority:** P2
- **Effort:** S
- **Depends on:** IMP-1326

#### IMP-1384. Z9864F: zoom into one cage and split it

- **Where:** `DellPowerSwitchZ9864F/backend/app/anatomy.py`
- **Now:** The front is a grid of 64 cells (`more/z9864f.png`). What "splitting a cage into eight" means is told in words.
- **Change:** Framing one cage shows it as one 800 Gb/s port, or two, four or eight smaller ones, following the step. The card keeps the running count against the 320 the switch can number.
- **Done when:** The sub-ports drawn in the framed cage equal the step's split; the count in the card equals the ledger's.
- **Priority:** P2
- **Effort:** M
- **Depends on:** IMP-1324

#### IMP-1385. Quantum-X Photonics: zoom into an optical engine beside the switch chip

- **Where:** `NvidiaQuantumXPhotonics/backend/app/anatomy.py`
- **Now:** "OSA 1" to "OSA 6" are small boxes around the ASIC; the laser bank is a box at the faceplate (`more/photonics.png`).
- **Change:** Framing one optical sub-assembly shows two links: laser light arriving from the faceplate's laser modules, and data fibre leaving to the MPO connectors. The ghosted cage and board trace of a pluggable switch stay visible for contrast.
- **Done when:** Two links per framed sub-assembly, both from the anatomy; any lane count shown is one the twin already serves.
- **Priority:** P2
- **Effort:** M
- **Depends on:** IMP-1305, IMP-1313

## Other things the screenshots showed

Not about zoom. Each was seen on more than one page.

#### IMP-1386. Take the engine-loading notice off the map

- **Where:** `packages/twin-ui/src/staticApi.ts`
- **Now:** "Loading the simulator engine... One-time download, about 15 MB" is a white box over the lower part of the stage on nine of the pages I captured, including anatomy pages (`other/rtx5090-anat.png`, `other/a100-anat.png`, `other/kyber-anat.png`).
- **Change:** A thin progress line under the header with the same words beside it. Also find out why an anatomy page needs the engine at all, and stop it if a snapshot would do.
- **Done when:** The notice overlaps no `svg` at 1440 and 390 px; the anatomy page of `NvidiaA100` either does not start the download or the reason is written down.
- **Priority:** P1
- **Effort:** S

#### IMP-1387. Stop the photo squeezing the map to a third of the page

- **Where:** `packages/twin-ui/src/components/photokey/PhotoKey.tsx`
- **Now:** On the R760 and PowerStore anatomy pages the photo and the map share the card, and the map is about 360 px wide at 1440 with labels near 6 px (`iso1/r760-top.png`, `other/powerstore-anat.png`).
- **Change:** Map at full width; the photo as a strip above it that expands in place, or a "Photo / Map / Both" control. Pointing at a part in one still marks it in the other when both show.
- **Done when:** At 1440 px the R760's top-down labels render at 11 px or more with the photo visible.
- **Priority:** P1
- **Effort:** M

#### IMP-1388. Check why Dell's live picture did not load, and design the fallback

- **Where:** `packages/twin-ui/src/components/livecompare/LiveCompare.tsx`
- **Now:** All five live-picture twins I opened showed "Dell's picture could not be loaded, so only the drawing is shown": R740xd, R750, R940, Pro 14 and Z9864F. That was headless Chrome; I could not tell whether a person's browser gets the same.
- **Change:** Open the five in an ordinary browser. If the picture loads, make the headless smoke run say so. If it does not, the fallback should be the drawing at full width with a plain link to Dell's page, not an apology above the map.
- **Done when:** The outcome is recorded; in the fallback state no sentence about failure sits above the stage.
- **Priority:** P1
- **Effort:** S

#### IMP-1389. Put the colour key under the map

- **Where:** `packages/twin-ui/src/components/legend/Legend.tsx`; the anatomy pages
- **Now:** The "Blocks" key is the third card in the side column, below Overview and Specs, and off the first screen on every anatomy page I captured.
- **Change:** One row of colour chips directly under the stage. The side card goes, or becomes the parts list.
- **Done when:** At 1440 x 1000 the key is visible without scrolling on the R760, XE9680 and XPS 14 anatomy pages.
- **Priority:** P2
- **Effort:** S

#### IMP-1390. Keep the page links on one row

- **Where:** `packages/twin-ui/src/components/TwinLayout.tsx`, `packages/twin-ui/src/shell.css`
- **Now:** At 1440 px the header wraps on twins with a long name or more than five pages: "Guided tour" drops to a second row and "Standard" hangs under the level buttons (`iso2/vr-iso.png`, `other/h710-anat.png`, `more/sn6600.png`, `more/grace.png`).
- **Change:** Use the twin's short name in the header and fold Reading level and Theme into one "Display" button below 1600 px.
- **Done when:** No header is taller than one row at 1440 px across the smoke sample.
- **Priority:** P2
- **Effort:** S

#### IMP-1391. Measure the smallest label inside the maps

- **Where:** `e2e/smoke.spec.ts`
- **Now:** The 11 px rule (IMP-1267, built) skips text inside an `svg`, and its own status line says so. "Slot 1 profile" and "Mezz cards" on the MX7000, "Memory-side cache" on the XPS 14 and the riser labels on the R760xa render at about 5 to 7 px at 1440 (`other/mx7000-anat.png`, `other/xps14-anat.png`).
- **Change:** Report every SVG label under 9 rendered pixels at 1440. Start as a list per twin, then enforce for twins that reach zero, as the contrast check does.
- **Done when:** The report runs in the browser job; three twins are fixed and enforced.
- **Priority:** P2
- **Effort:** M

#### IMP-1392. Fit the stage to wide, short maps

- **Where:** the map card styles; first `DDR5DIMM`
- **Now:** The DDR5 module's map is a strip and the lower 45% of its stage is empty navy (`other/dimm-anat.png`).
- **Change:** The stage takes the map's aspect ratio, within limits, so no band is left empty.
- **Done when:** On `DDR5DIMM` the drawing's bounding box covers at least 80% of the stage height.
- **Priority:** P2
- **Effort:** S

#### IMP-1393. Give the stage an edge in the dark theme

- **Where:** `packages/twin-ui/src/components/isometric/isometric.css`; the map card styles
- **Now:** In dark mode the page, the card and the stage are three near-identical navies and the stage's edge is lost (`iso2/r760-iso-dark.png`).
- **Change:** A one-step-lighter border on the stage in the dark theme.
- **Done when:** The stage border has at least 1.3:1 contrast against the card in dark mode.
- **Priority:** P3
- **Effort:** S

#### IMP-1394. Fold the tour's sources away

- **Where:** `packages/twin-ui/src/components/tour/TourPlayer.tsx`
- **Now:** Six to eight long blue links under "Sources" take more of the tour's side column than the step list does (`iso2/r760-tour-iso-sig.png`).
- **Change:** A "Sources (7)" button that opens the list. The count stays visible.
- **Done when:** The step list and the trace line are on screen together at 1440 x 1000 on the R760 and XE9680 tours.
- **Priority:** P3
- **Effort:** S

#### IMP-1395. Separate how to use the map from what the map is

- **Where:** the anatomy pages; first `DellPowerEdgeR760/frontend/src/components/AnatomyPage.tsx`
- **Now:** Under every map one small grey paragraph mixes instructions ("Hover a block... click to pin") with the caveat that the layout is stylized.
- **Change:** The caveat stays as the stage's caption. The instructions move into the "Keys" button's panel.
- **Done when:** The caption is one sentence; the instructions are reachable from the stage toolbar.
- **Priority:** P3
- **Effort:** S
- **Depends on:** IMP-1355

#### IMP-1396. Stop long spec values stacking against the right edge

- **Where:** the Specs card styles of the narrative twins
- **Now:** In the 215 px Specs card, right-aligned bold values such as "1-2x Intel Xeon Scalable, <=64 cores ea." break into three short lines beside a one-word label (`iso1/r760-iso.png`).
- **Change:** When a value is longer than about 24 characters, put it under its label, left-aligned.
- **Done when:** No Specs row on the R760, R760xa or XE9680 has a value broken over more than two lines.
- **Priority:** P3
- **Effort:** S

#### IMP-1397. Make the idle GPU die readable

- **Where:** `GPU/frontend/src/components/DieView.tsx`
- **Now:** Before the first step the simulator's die is near-black cells on navy, with "shared mem" labels too faint to read (`more/gpu-sim.png`).
- **Change:** Raise the idle cell fill and label colour to the contrast floor the diagram check uses.
- **Done when:** The GPU twin passes the SVG contrast check on `#sim` at idle.
- **Priority:** P3
- **Effort:** S

#### IMP-1398. Replace sideways labels on narrow blocks with callouts

- **Where:** the chassis map components; `twinkit/poweredge.py` twins first
- **Now:** Tall narrow blocks carry text turned 90 degrees: "Backplane", "Mid drive tray", "NVSwitch", "Front fans · 2 x 180 mm · in" (`more/r740xd.png`, `other/area51-anat.png`).
- **Change:** Where a label fits only when turned, set it upright outside the block with a short leader, using the placement helper IMP-192 adds.
- **Done when:** No label on the R740xd or Area-51 maps is rotated; none overlaps a block.
- **Priority:** P3
- **Effort:** M
- **Depends on:** IMP-192

#### IMP-1399. Make the physics apps' machine picker readable

- **Where:** `PhysicsCompute/frontend`
- **Now:** The three machine cards are about 55 px wide with a thumbnail and a name too small to read (`more/physcompute.png`).
- **Change:** Cards at least 120 px wide with the name at body size; the chosen one keeps the long description.
- **Done when:** Each card's name renders at 12 px or more at 1440.
- **Priority:** P3
- **Effort:** S

#### IMP-1400. Give the heat colours a key that can be read

- **Where:** `DellPowerEdgeR760Thermal/frontend`, `PhysicsCompute/frontend`
- **Now:** The colour ramp under the thermal maps has tick labels at about 6 px and no unit beside it (`other/r760thermal.png`, `more/physcompute.png`).
- **Change:** Tick labels at the page's smallest text size, the unit at the end, and a marker for the hottest part's current value from the trace.
- **Done when:** The ramp's labels are 11 px or more and the marker moves with the cursor.
- **Priority:** P2
- **Effort:** S
