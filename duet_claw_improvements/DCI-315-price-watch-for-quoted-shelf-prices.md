# DCI-315 Watch the prices the twins quote, as `status_watch.json` already watches announcements: a `price_watch.json` of every shelf price a twin states (seven products to start), each with where and when it was seen and a recheck date, and the first drift it would have caught: dell.com now lists the AW3926QW at $1,049.99, while DellAlienwareOLED39 states $1,099.99 in nine places

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** S
- **Added:** 2026-12-14

## Summary

The repo already has two guards on facts that go stale:
`status_watch.json` with `scripts/status_watch.py` (26 entries: claims
about products announced but not shipping, each with `checked` and
`recheckBy`) and `scripts/scan_facts.py` with `facts.json` (one product
fact stated two ways). Neither covers **shelf prices**, which change
fastest of all. Several twins state a price as a fact in their copy, their
anatomy stats and their `sources.json`, and nothing reminds anyone to look
again.

The first one checked for this item has already moved. DellAlienwareOLED39
states "$1,099.99" for the Alienware 39 5K OLED Gaming Monitor (AW3926QW)
in its README (1), `backend/app/anatomy.py` (7) and `sources.json` (1),
from TFTCentral and Notebookcheck reports of the US launch; dell.com's US
4K monitor listing, read 2026-12-14, shows the AW3926QW at **$1,049.99**.

This item adds `price_watch.json` and `scripts/price_watch.py`, modelled
on the status watch: one entry per stated price, with what was seen, where
(dell.com, the vendor, or a reported outlet figure), when, and when to look
again (90 days for a retail price, 180 for a list or launch price kept as
history).

## Motivation

- A twin that quotes a price is making a claim a reader can check in
  thirty seconds; a wrong price undermines the sourced numbers around it.
- The cost is small: the shape, the script and the rule already exist for
  status claims.
- Catalog runs keep adding New product items with a dell.com price
  (DCI-282, DCI-302, DCI-307, DCI-312 and others); each would register its
  price here when built, so the repo's price claims stay countable.

## Current state

On `add-ai-factory-twins` (head `5f368ec`):

- `status_watch.json` (26 entries, all announcement or shipping claims)
  and `scripts/status_watch.py` (`--all`, `--strict` past 120 days).
- `scripts/scan_facts.py` and `scripts/facts.json` (cross-twin fact
  registry, gating in the root suite through `twinkit/tests/test_facts.py`).
- `scripts/gen_sources.py` writes `<Component>/sources.json` with
  `howRead` and `dateAccessed`, but no price field and no recheck date.
- Shelf prices stated as facts in twin copy, from a search of README and
  backend files for dollar amounts:

  | Twin | Price stated | Seen where, when |
  |---|---|---|
  | DellAlienwareOLED39 | US $1,099.99 (AW3926QW) | outlet reports, late August 2026 |
  | DellProP27Conferencing | US$599.99 | Dell US, 2026-12-05 |
  | DellUltraSharp52 | US$2,899.99 with stand, $2,799.99 without | reported at launch |
  | NvidiaGSync | from $599; $650 in March 2026 | NVIDIA; TFTCentral |
  | NvidiaGeForceNOW | $19.99 and $9.99 a month; $2.99 and $5.99 add-ons | NVIDIA blog, 2025 |
  | NvidiaJetsonAGXThor | $3,499 | NVIDIA, August 2025 |
  | NvidiaJetsonOrinNanoSuper | $399 since July 2026 ($249 at launch) | CNX Software |

  Launch prices kept as history (the RTX 5090's $2,000 original price,
  the Orin Nano Super's $249) are entered with `kind: "launch"` and a long
  recheck.
- `scenarios/prices.json` is out of scope: its comment says every price
  there is illustrative, not a list price.

## Proposed design

`price_watch.json`:

```json
{
  "_comment": "Shelf and list prices stated in twin copy...",
  "entries": [
    {
      "twin": "DellAlienwareOLED39",
      "product": "Alienware 39 5K OLED Gaming Monitor (AW3926QW)",
      "kind": "retail",
      "stated": "US $1,099.99",
      "statedIn": ["README.md", "backend/app/anatomy.py", "sources.json"],
      "seenAt": "outlet report (TFTCentral, Notebookcheck)",
      "checked": "2026-12-14",
      "recheckBy": "2027-03-14",
      "history": [{"date": "2026-12-14",
                   "note": "dell.com US listing shows $1,049.99; copy not yet updated"}]
    }
  ]
}
```

`scripts/price_watch.py`: same flags as `status_watch.py` (`--all`,
`--strict` past 120 days overdue), plus `--check`, which fails when a
registered `stated` string is no longer found in every file of
`statedIn` (so a copy edit cannot silently orphan the entry) or when a
twin's README or backend states a dollar amount next to a product name
that has no entry (a heuristic, report only, like `scan_facts.py`'s scan).

## Implementation steps

1. Write `price_watch.json` with the seven twins above (kinds `retail`,
   `list`, `launch`, `subscription`), each `stated` string copied exactly.
2. Write `scripts/price_watch.py` with tests in `twinkit/tests/` for due,
   overdue and orphaned entries, on a fixture file.
3. Re-read the AW3926QW price on dell.com and correct DellAlienwareOLED39's
   nine statements (keeping $1,099.99 as the launch price in `history`);
   re-read the other six where a vendor page exists.
4. Add `--check` to the root suite and one line to the repo's contributor
   notes: a twin that states a price registers it.

## Acceptance criteria

- `price_watch.py --check` passes with the seven entries, and fails on a
  fixture where a `stated` string was edited out of one file.
- `price_watch.py` lists nothing due on the day the file is written, and
  lists the retail entries 90 days later.
- DellAlienwareOLED39 states the price dell.com shows on the day step 3
  is done, with the date.

## Effort estimate

S (about 1.5 to 2 hours): a JSON file, a script that copies
`status_watch.py`'s shape, a check and a fixture test. Step 3's re-reads
are a few page loads.

## Risks

- Dell's prices move with promotions week to week; a 90-day recheck will
  often find a sale price. The entry records the price with its date, and
  the copy says "on the day it was read", as DellProP27Conferencing
  already does.
- The heuristic scan will flag dollar amounts that are not shelf prices
  (token prices, budgets); it is report only.

## Status history

- 2026-12-14: Proposed (catalog run, sixty-third batch). Price statements
  found by searching `add-ai-factory-twins` (`5f368ec`) README and backend
  files; the AW3926QW's current price read from dell.com's US 4K monitor
  listing on 2026-12-14.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
