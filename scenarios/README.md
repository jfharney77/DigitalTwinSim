# scenarios — buying products for a situation

Seven buyers, each with a problem, a budget and a site. The reader fills a basket
from the products that have a twin in this repository, and the page checks the
basket against the brief as it is built: which needs are covered, which site
limits hold, what does not belong, and what it costs.

```
./scenarios/scripts/serve.sh      # http://localhost:5171/scenarios/
```

Static pages, no backend and no build step, on the same pattern as `Learn/`.
The server serves the repo root so `../CustomerSetup/shared/` resolves. Start a
twin with `scripts/dev.sh <Twin>` to follow a product's "Open the twin" link.

## The seven

| id | Buyer | The problem | Budget |
|---|---|---|---|
| `hospital` | Regional hospital | Replace storage under a live record system; know which backup is clean | $1,000,000 |
| `ai-pod` | Insurance company | 32 GPUs in an air-cooled hall with 80 kW spare and no facility water | $2,500,000 |
| `substations` | Electricity utility | A server at 24 outdoor sites with nobody on site; rugged laptops for crews | $1,600,000 |
| `law-firm` | Law firm | On-device AI for privileged documents; travelling partners; data-free front office | $270,000 |
| `private-cloud` | Software company | Storage grows, compute does not, and the hypervisor contract is up | $1,100,000 |
| `robot-startup` | Warehouse-robot start-up | A computer on twelve robots that needs no network; a stop function that survives a software hang | $240,000 |
| `gpu-pool` | University research computing | Sixteen GPUs shared by three departments in a 30 kW air-cooled row | $1,000,000 |

## What is real and what is not

- **Invented:** the organisations and their briefs.
- **Illustrative:** every price, budget, quantity and kW figure. They are round
  numbers chosen so the trade-offs bite. Dell and NVIDIA publish almost none of
  these prices, and none here is a quote.
- **The twins' own claims:** what each product does. Product names, families,
  ports and one-line descriptions are read from `components.json`, and every
  need links to the tour beat in the twin that makes the claim.

## Files

| File | Role |
|---|---|
| `data.js` | The seven briefs: needs, site limits, flagged products, one reference basket. Hand-authored. |
| `prices.json` | Label, price, unit, kW, liquid-cooled and shipping status per twin. Hand-authored. |
| `catalog.js` | **Generated** by `scripts/gen_catalog.py` from `components.json` + `prices.json`. |
| `evaluate.js` | The basket check. Pure: no DOM, storage or clock. The page and the tests call the same function. |
| `shop.js`, `shop.css` | Rendering. Draws synchronously, before `CustomerSetup/shared/setup.js` wires chips and the reading level. |
| `index.html`, `scenario.html?id=<id>` | The gallery and one page per brief. |

## How a basket is judged

A brief has **needs**, each met by any one of its options (a product in at least
a stated quantity); optional **site limits** (`powerKw`: summed kW at most a
maximum; `noLiquid`: nothing liquid-cooled); a **budget**; and **flags** on
products that draw a comment when added. A basket answers the brief when every
need is met, spend is within budget, every limit holds and nothing in it is
flagged `mismatch`. A `tradeoff` flag, or a product the brief never asked for,
is reported and costs money but does not fail the basket by itself.

A product marked `recurring` in `prices.json` is priced per year. A brief may
set `termYears`, and a recurring product then costs its price times that term;
a brief with no term charges one year.

The basket is kept per brief in `localStorage` (`scenario-cart-<id>`).

## Adding a product or a brief

- A new twin appears in the catalog once it is in `components.json` with status
  `built` or `reference` **and** has an entry in `prices.json`. Then run
  `python3 scenarios/scripts/gen_catalog.py`. Twins without a price are left
  out and listed by the generator.
- A new brief is one object in `data.js`. Give it a `reference` basket that
  passes and at least one `mismatch` flag.

## Tests

```
pytest -q scenarios          # or: python3 scenarios/tests/test_scenarios.py
```

The tests run `evaluate.js` under node (they skip, visibly, without it) and pin:
the catalog is fresh; every named product is in it; every "see" link names a
real tour step of a product the need offers; each reference basket passes, uses
at least 70% of its budget, and stops passing when any one need is removed;
every offered option meets its need; a mismatch fails the basket and a trade-off
only costs money; the AI pod's power and liquid limits bite; port 5171 is
reserved in `ports.json`.
