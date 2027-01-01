# DellCableLock

A twin of Dell cable lock. Its one idea: **One kind of cable lock bought for a whole office: it holds the laptops and falls out of the monitors, because the two have slots of different shapes.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellCableLock.md`](../product_specs/DellCableLock.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellCableLock        # backend :8415, frontend :5588
```

Trace endpoint: `GET /api/one-lock-for-all` (7 steps, the last 5 of them the act, `one-lock-for-all`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `as-many-locks-as-things` (`#tour/as-many-locks-as-things`); the beat before it, `good-locks`, carries the question.

## The act

The 300 things, in things. The rows add to the last column on every step.

| Step | Label | Held | Lock lying beside it | No lock at all | Laptops, docks and monitors |
|---|---|---|---|---|---|
| 2 | The office is new | 0 | 0 | 300 | 300 |
| 3 | 100 wedge locks for the laptops | 100 | 0 | 200 | 300 |
| 4 | As many locks as things | 200 | 100 | 0 | 300 |
| 5 | 100 of the other kind | 300 | 0 | 0 | 300 |
| 6 | 20 tablets without a slot | 280 | 20 | 0 | 300 |

Under the map the reader sets "Wedge locks" (4 choices) and "Standard locks" (5 choices) and "Laptops without a slot" (3 choices). The page looks up one of 60 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The wedge slot is "3/16 in x 1/8 in (about 4.8 mm x 3.2 mm)". The Kensington slot, called standard here, is "1/4 in x 1/8 in (about 6.4 mm x 3.2 mm)". [Dell article 000179489, security slots and locks, changed 18 November 2026](https://www.dell.com/support/kbdoc/en-au/000179489/&), read 2027-01-01.
- Most laptops of today have the wedge slot, and some older ones a Kensington slot. Monitors have a slot of the Kensington kind, and so do most desktops. [Dell article 000179489, security slots and locks, changed 18 November 2026](https://www.dell.com/support/kbdoc/en-au/000179489/&), read 2027-01-01.
- Many docks have both, for example the WD19 series, WD22TB4, WD25 and SD25. "You can use either slot." [Dell article 000179489, security slots and locks, changed 18 November 2026](https://www.dell.com/support/kbdoc/en-au/000179489/&), read 2027-01-01.
- "A standard lock does not fit a wedge slot, and a wedge lock does not fit a standard slot." Locks for the wedge are marked Wedge, Noble Wedge or N17. [Dell article 000179489, security slots and locks, changed 18 November 2026](https://www.dell.com/support/kbdoc/en-au/000179489/&), read 2027-01-01.
- "Forcing a lock that does not match can scratch or damage the chassis, and it does not secure the device." [Dell article 000179489, security slots and locks, changed 18 November 2026](https://www.dell.com/support/kbdoc/en-au/000179489/&), read 2027-01-01.
- "Some ultra-thin devices and tablets do not include a security slot." "You cannot add one." Dell names a locked cabinet, drawer or room, or a locking case made for the device. [Dell article 000179489, security slots and locks, changed 18 November 2026](https://www.dell.com/support/kbdoc/en-au/000179489/&), read 2027-01-01.
- "Some universal locks include interchangeable heads for several slot types." [Dell article 000179489, security slots and locks, changed 18 November 2026](https://www.dell.com/support/kbdoc/en-au/000179489/&), read 2027-01-01.
- Dell sells one that fits "standard, nano, or wedge-shaped laptop security slots, regardless of brand or generation." [Dell's shop, Kensington Universal 3-in-1 Combination Laptop Lock](https://dell.com/en-us/shop/kensington-universal-3-in-1-combination-laptop-lock-resettable-security-cable-lock-6-ft/apd/ab564492/pc-accessories), read 2027-01-01.
- Prices in Dell's list in the United States, all for locks with a number to dial: ACCO Slim N17 for wedge slots $24.99, Kensington T-Bar $32.99, Kensington Universal 3-in-1 2.0 $38.99. The T-Bar is taken to be the one for the standard slot; the list doesn't say so. [Dell's shop, list of locks](https://www.dell.com/en-us/shop/locks/ar/7670), read 2027-01-01.
- The same list has locks with a key, some of which also open with a master key, from $32.99 to $57.99. [Dell's shop, list of locks](https://www.dell.com/en-us/shop/locks/ar/7670), read 2027-01-01.
- An owner of a Latitude 7340 scratched it with a wedge lock because the manual left a step out. Put in the right way it held, and was "a little wobbly, even with the provided shims." [Dell community, Latitude wedge shape security lock](https://www.dell.com/community/en/conversations/latitude/dell-latitude-wedge-shape-security-lock/6655cf76ad28f65cc4f9d56d), read 2027-01-01.

**Worked out from those**

- 100 desks with three things each are 300 things. Wedge locks can hold 200 of them, the laptops and the docks. For all 300 it takes 200 wedge locks and 100 standard ones: $8,297. 300 universal ones are $11,697, and the 400 locks that the story ends up with are $10,796, about $2,500 more than the count needed. Universal ones cost about $3,400 more than counting.

**Chosen for this example**

- 100 desks, each with a laptop, a monitor and a dock that has both slots, and the 20 tablets that come later. Every desk can be locked by one cable for each thing.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asks whether Dell sells a lock with several heads, and at what price. It does, and its price was read, together with one lock of each kind. So the map also shows what has been spent.
- The spec's question, which thing to lock with an unknown lock, would have asked about the dock and not about the idea. The tour now asks how many things 300 equal locks hold. The dock with its two slots is in the last beat.
- Forcing a lock is told and isn't a step or a count of scratches, since Dell says what it does and nobody says how often.
- The owner in the forum had the right lock and scratched the laptop because the manual lacked a step. The spec's short version sounded as if the lock itself was at fault.
- Whether one cable can go through a dock and a laptop together was not found, so each thing gets a cable of its own.
- The two slots are drawn to scale with each other, 4.8 and 6.4 mm wide.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- all things are the total on every step
- the five states
- a wedge lock never holds a monitor and a standard one never a laptop
- the dock takes either kind
- nobody holds more things than there are locks
- the prices
- the slots are drawn to scale
- the panel has an order with nothing loose and nothing left

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
