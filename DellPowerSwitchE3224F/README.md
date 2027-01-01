# DellPowerSwitchE3224F

A twin of PowerSwitch E3224F-ON. Its one idea: **A switch with 24 sockets for glass fibre that reaches a gatehouse kilometres away, where copper ends after 100 m: it brings the network there and no electricity.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerSwitchE3224F.md`](../product_specs/DellPowerSwitchE3224F.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerSwitchE3224F        # backend :8322, frontend :5495
```

Trace endpoint: `GET /api/reach` (8 steps, the last 6 of them the act, `reach`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `a-line-and-no-light` (`#tour/a-line-and-no-light`); the beat before it, `six-are-easy`, carries the question.

## The act

The outposts of the site, in outposts. The rows add to the last column on every step.

| Step | Label | Working | Connected, no electricity | Not connected | Outposts that need a camera |
|---|---|---|---|---|---|
| 2 | Nothing is laid yet | 0 | 0 | 24 | 24 |
| 3 | Copper to everything near | 6 | 0 | 18 | 24 |
| 4 | Fibre to all the others | 6 | 18 | 0 | 24 |
| 5 | The electrician has been to most of them | 20 | 4 | 0 | 24 |
| 6 | The electricity fails at the gate | 19 | 5 | 0 | 24 |
| 7 | The whole street goes dark | 6 | 18 | 0 | 24 |

Under the map the reader sets "Outposts beyond 100 m" (5 choices) and "Sockets put in out there" (6 choices) and "The moment" (3 choices). The page looks up one of 90 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- 24 sockets for 1 Gb/s over fibre, four for 10 Gb/s and two for 100 Gb/s. One rack unit high. [Dell PowerSwitch E3200-ON series spec sheet](https://www.delltechnologies.com/asset/en-ca/products/networking/technical-support/dell-powerswitch-e3200-specsheet.pdf), read 2026-12-30.
- The sheet lists power over the cable for two sister models with copper sockets, 30 W a socket on the E3248P-ON and 90 W on the E3248PXE-ON. For this one it lists none. [Dell PowerSwitch E3200-ON series spec sheet](https://www.delltechnologies.com/asset/en-ca/products/networking/technical-support/dell-powerswitch-e3200-specsheet.pdf), read 2026-12-30.
- One supply of 550 W, a second one can be added. 230 W at most. [Dell PowerSwitch E3200-ON series spec sheet](https://www.delltechnologies.com/asset/en-ca/products/networking/technical-support/dell-powerswitch-e3200-specsheet.pdf), read 2026-12-30.
- Dell's shop lists the E3224F-ON without a price and without a note that it is ending. [Dell, PowerSwitch E3224F-ON](https://www.dell.com/en-us/shop/ipovw/networking-e3224f-on), read 2026-12-30.
- Dell's plug for 10 km is listed at $730, and the E3200-ON series is on its list of switches. [Dell, SFP 1000BASE-LX transceiver, 10 km](https://www.dell.com/en-us/shop/dell-networking-transceiver-sfp-1000base-lx-1310nm-wavelength-10km-reach/apd/407-bboo/networking), read 2026-12-30.
- Dell has a shorter plug too, for 550 m. No price in American dollars was found for it. [Dell New Zealand, SFP 1000BASE-SX transceiver, 550 m](https://www.dell.com/en-nz/shop/dell-networking-transceiver-sfp-1000base-sx-850nm-wavelength-550m-reach-kit/apd/407-bbor/networking), read 2026-12-30.

**Read elsewhere**

- Network cable of copper reaches 100 m at most. Over fibre only the data travel: power needs copper wires, and there are cables with both in one sheath. [Security Magazine, Extending the reach of PoE](https://www.securitymagazine.com/articles/91944-extending-the-reach-of-poe-powered-devices-100-meters-is-no-longer-the-limit), read 2026-12-31.
- A camera for copper cable needs a small converter at the far end of a fibre, and the converter "still needed a local source of power". [Security Magazine, Extending the reach of PoE](https://www.securitymagazine.com/articles/91944-extending-the-reach-of-poe-powered-devices-100-meters-is-no-longer-the-limit), read 2026-12-31.

**Worked out from those**

- 18 far outposts need 18 of the 24 sockets and a plug at both ends of each fibre, 36 in all. At $730 each that is $26,280, before any trench is dug.

**Chosen for this example**

- That the cameras in this story are made for copper cable, as the converters suppose.
- The site, its 24 outposts, how many are near, the electrician's 14 sockets and the two power failures.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- A sixth step was added, in which the whole street loses its electricity. It shows most clearly what the battery in the house does and doesn't reach.
- The copper switch beside this one is Dell's E3248P-ON, the sister model on the same sheet with 30 W a socket.
- The converter at the far end of a fibre is mentioned in words and isn't a block. It needs electricity as the camera does, so it changes nothing in the count.
- The price of the 550 m plug is still open. Dell's New Zealand page has one with tax in local dollars and says sold out, so no saving is worked out.
- The older name N3224F-ON is left out, because the link between the two names is only inferred.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the year in outposts
- fibre connects everybody and switches nobody on
- copper ends at 100 metres
- a far outpost never works without its own live socket
- no power failure outside touches the near ones
- the lines fit and the plugs cost what the page says
- a site with nothing far away doesn t need this switch

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
