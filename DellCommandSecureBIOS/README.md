# DellCommandSecureBIOS

A twin of Dell Command | Secure BIOS Configuration. Its one idea: **Signed orders for the settings below Windows: a thousand PCs hold a pattern that checks the seal and cannot make one, so what is stolen from any of them opens nothing.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellCommandSecureBIOS.md`](../product_specs/DellCommandSecureBIOS.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellCommandSecureBIOS        # backend :8293, frontend :5466
```

Trace endpoint: `GET /api/order` (8 steps, the last 6 of them the act, `order`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-found-letter-opens-nothing` (`#tour/the-found-letter-opens-nothing`); the beat before it, `the-first-order`, carries the question.

## The act

Where the company's PCs stand, in PCs. The rows add to the last column on every step.

| Step | Label | Have carried out the newest order | Have a lock and wait | Have no lock | All PCs of the company |
|---|---|---|---|---|---|
| 2 | Nothing is prepared yet | 0 | 0 | 1,000 | 1,000 |
| 3 | The pattern goes out | 0 | 900 | 100 | 1,000 |
| 4 | The first order: no start from USB | 900 | 0 | 100 | 1,000 |
| 5 | A found order opens nothing | 900 | 0 | 100 | 1,000 |
| 6 | The safe is lost, and nobody can seal | 0 | 900 | 100 | 1,000 |
| 7 | The same day, with a second safe | 900 | 0 | 100 | 1,000 |

Under the map the reader sets "PCs that know the seal" (5 choices) and "Safes, each with its own key" (4 choices) and "Safes lost before the order" (3 choices). The page looks up one of 60 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "Whatever configuration that is being made must be signed by a private key that the BIOS will verify through a public key." [Dell Command | Secure BIOS Configuration data sheet](https://www.delltechnologies.com/asset/en-us/solutions/business-solutions/technical-support/dell-command-secure-bios-configuration-data-sheet.pdf), read 2026-12-30.
- "BIOS passwords are stored, which implies they can be intercepted by others." No program has to be installed on the PC for signed orders. [Dell Command | Secure BIOS Configuration data sheet](https://www.delltechnologies.com/asset/en-us/solutions/business-solutions/technical-support/dell-command-secure-bios-configuration-data-sheet.pdf), read 2026-12-30.
- Every order carries a random number that "expires as soon as any payload reaches the BIOS", so an order cannot be played a second time. [Dell Command | Secure BIOS Configuration data sheet](https://www.delltechnologies.com/asset/en-us/solutions/business-solutions/technical-support/dell-command-secure-bios-configuration-data-sheet.pdf), read 2026-12-30.
- An order is made for one PC. That PC fetches it from the company's server, and no BIOS password is needed. [Dell Command | Secure BIOS Configuration white paper](https://delltechnologies.com/asset/en-us/solutions/business-solutions/industry-market/dell-command-secure-bios-configuration-white-paper.pdf), read 2026-12-30.
- One PC holds one key for setting up and at most seven for orders. [Dell support article 000227845, Secure BIOS Configuration with Dell Command | Configure](https://www.dell.com/support/kbdoc/en-us/000227845/dell-command-secure-bios-configuration-support-with-dell-command-configure), read 2026-12-30.
- The cloud version: the private key stays in the customer's own safe at Microsoft, and Dell has no access. A signed order can remove all keys from a PC again. [Dell support article 000502117, Secure BIOS Configuration in the cloud](https://www.dell.com/support/kbdoc/en-us/000502117/dell-command-secure-bios-configuration), read 2026-12-30.

**Worked out from those**

- If the only private key is lost, no new order can be sealed. This follows from how seals work. Dell's four pages do not say what to do then, so ask Dell before you depend on one key.

**Chosen for this example**

- The company: 1,000 PCs, 100 of them too old or out of reach. Dell says that a PC needs a BIOS that knows the procedure; no list of models was found.
- The old way for comparison: one password for all 1,000 PCs, sent out inside the package that changes the setting.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- A sixth step was added: the same loss with a second order key in a second safe, because the spec names that remedy and the map can show it.
- The spec's note that an order is made for one PC is now read from Dell's white paper, which adds that the PC fetches its order from the company's server.
- Left open: which models know the procedure, whether a BIOS password already set is needed once, and what Dell can do when every key is lost. Four Dell pages were read on 2026-12-30 and none says.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every step sorts the same thousand pcs
- an order needs the right address a new number and the seal
- the found order moves nobody
- no step puts the private key on a pc
- without a key nobody moves from waiting to done
- a second key saves the day and seven is the most
- the squares show every pc

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
