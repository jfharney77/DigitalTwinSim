# DellForeignCardCooling

A twin of PowerEdge cooling for third-party cards. Its one idea: **A server that blows hard at a card it doesn't recognise, because it can't know what the card needs: the noise can be turned off slot by slot, and then nobody is watching that card.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellForeignCardCooling.md`](../product_specs/DellForeignCardCooling.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellForeignCardCooling        # backend :8368, frontend :5541
```

Trace endpoint: `GET /api/stranger` (8 steps, the last 6 of them the act, `stranger`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `loud-because-unsure` (`#tour/loud-because-unsure`); the beat before it, `a-hungry-guest`, carries the question.

## The act

What the fans could give, in % of speed. The rows add to the last column on every step.

| Step | Label | Asked for | Blown on suspicion | Not blown | Full speed |
|---|---|---|---|---|---|
| 2 | The last slot is empty | 12 | 0 | 88 | 100 |
| 3 | A card from Dell's list | 25 | 0 | 75 | 100 |
| 4 | A stranger, and the fans howl | 12 | 88 | 0 | 100 |
| 5 | Somebody switches the guess off | 12 | 0 | 88 | 100 |
| 6 | The stranger gets to work | 12 | 0 | 88 | 100 |
| 7 | A number from the card's data sheet | 60 | 0 | 40 | 100 |

Under the map the reader sets "In slot 4" (4 choices) and "For a foreign card" (6 choices). The page looks up one of 24 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- For a card that Dell knows and that has a thermometer, the server reads the temperature and adjusts the air to it. A known card without one gets a fixed amount that is on record. [Dell, PCIe cooling in 14th generation PowerEdge servers, white paper, December 2019](https://dl.dell.com/manuals/common/poweredge_pcie_cooling.pdf), read 2026-12-30.
- For a third-party card the server guesses the air from the electrical power that the slot is expected to deliver, so that the air reaching the card is no warmer than 55 °C. The paper says that the guess can be too high or too low. [Dell, PCIe cooling in 14th generation PowerEdge servers, white paper, December 2019](https://dl.dell.com/manuals/common/poweredge_pcie_cooling.pdf), read 2026-12-30.
- The guess can be switched off, one slot at a time, or replaced by a number for that slot. Dell advises against switching it off unless you know what the card needs. Other fans still move some air past it. [Dell, PCIe cooling in 14th generation PowerEdge servers, white paper, December 2019](https://dl.dell.com/manuals/common/poweredge_pcie_cooling.pdf), read 2026-12-30.
- A message in the server's log says that a third-party card was found. Without that message the server doesn't treat the card as foreign, and there is nothing to set. [Dell, PCIe cooling in 14th generation PowerEdge servers, white paper, December 2019](https://dl.dell.com/manuals/common/poweredge_pcie_cooling.pdf), read 2026-12-30.
- If a maker builds in the industry's MaxTherm standard, the server can read from a foreign card how much air it needs. [Dell, PCIe cooling in 14th generation PowerEdge servers, white paper, December 2019](https://dl.dell.com/manuals/common/poweredge_pcie_cooling.pdf), read 2026-12-30.
- On servers of the 13th generation the same response was switched on and off with a typed command. [Dell article 000135682, third-party PCIe card default cooling response](https://www.dell.com/support/kbdoc/en-us/000135682), read 2026-12-30.
- The limit of 55 °C can be lowered to 45 for a foreign card that wants cooler air. The page asks for an Enterprise or Datacenter license. Read in a copy from 2026-10-12. [Dell article 000257346, how to change the server thermal and fan settings](https://www.dell.com/support/kbdoc/en-us/000257346/poweredge-how-to-change-the-fan-speed-offset), read 2026-12-30.
- Words of a customer with a T640 and foreign graphics cards: "all the 6 fans dedicated to PCI slots are running full speed". After the change they ran "at 12%, which is almost inaudible". Dell's staff added that the normal cooling can't be switched off. [Dell Community, iDRAC9 and the fan response for 3rd party PCI cards, 2018](https://www.dell.com/community/Systems-Management/iDRAC9-impossible-to-modify-Fan-Response-for-3rd-Party-PCI-cards/td-p/5975729), read 2026-12-30.
- The rules by which the fans are set are part of iDRAC, the small computer inside a PowerEdge server that looks after it. For a slot left on automatic, the amount of air is "controlled by iDRAC". [Dell, PCIe cooling in 14th generation PowerEdge servers, white paper, December 2019](https://dl.dell.com/manuals/common/poweredge_pcie_cooling.pdf), read 2026-12-31.

**Read elsewhere**

- Newer servers do it too. On a PowerEdge XE7745 a foreign storage card sent its fans to full speed. The card's maker shows how to switch that off for one slot and warns that it bypasses Dell's safeguard. [Graid support article, PowerEdge servers run fans at maximum speed](https://support.graidtech.com/portal/en/kb/articles/linux-dell-poweredge-servers-run-fans-at-maximum-speed-due-to-pcie-thermal-policy), read 2026-12-30.

**Worked out from those**

- If 12 percent of fan speed is enough and the fans run at 100, 88 percent are blown on suspicion.

**Chosen for this example**

- What each card needs: 12, 10 and 8 percent for the three known ones, 25 for the one from Dell's list, 12 and 60 for the foreign one idle and at work. Percent of fan speed stands in for the airflow that Dell gives in feet per minute.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec says that the server assumes the worst. Dell's paper says that it guesses from the power the slot can deliver, and that the guess can also be too low. The twin says so.
- A sixth step was added: an amount of air set by hand for the slot. It is the answer Dell's paper gives to the problem in step five.
- The spec asked how a foreign card could report its needs and what newer servers do. Dell's paper names the MaxTherm standard, and a card maker's article shows the same behavior on an XE7745. No Dell page on the newest servers was found.
- Full speed is what one customer and one card maker saw. A slot that delivers little power gets a smaller guess, and the twin says so.
- Whether Dell gives support with the response switched off is still open.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the three figures are all the fans can give
- known cards never cause suspicion
- no setting lowers what a known card asks for
- the servers figures are the same whether the stranger works or not
- the question mark outlives every setting
- the least safe number is the cards own need

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
