# DellPowerSwitchN3248TE

A twin of PowerSwitch N3248TE-ON. Its one idea: **A 48-port campus switch that joins up to twelve into one with a single name: seven cables join eight switches, and the eighth, from the last back to the first, is what keeps them one when a cable in the middle fails.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerSwitchN3248TE.md`](../product_specs/DellPowerSwitchN3248TE.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerSwitchN3248TE        # backend :8190, frontend :5363
```

Trace endpoint: `GET /api/stack` (7 steps, the last 5 of them the act, `stack`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-cable-that-seems-to-do-nothing` (`#tour/the-cable-that-seems-to-do-nothing`); the beat before it, `one-more-cable`, carries the question.

## The act

Who is in charge of the switches, in . The rows add to the last column on every step.

| Step | Label | Under the first boss | Under another boss | Not working | Switches in the pile |
|---|---|---|---|---|---|
| 2 | A cable in the middle fails | 5 | 3 | 0 | 8 |
| 3 | A new cable, and the eighth one too | 8 | 0 | 0 | 8 |
| 4 | The same cable fails again | 8 | 0 | 0 | 8 |
| 5 | The boss itself fails | 0 | 7 | 1 | 8 |
| 6 | New software, and all restart together | 0 | 0 | 8 | 8 |

Under the map the reader sets "Switches in the pile" (7 choices) and "Cables" (2 choices) and "What goes wrong" (4 choices). The page looks up one of 56 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- 48 copper ports at 1 Gb/s, four at 10 Gb/s, and two at 100 Gb/s on the back for joining. One 550 W supply, a second one is extra. [Dell PowerSwitch N3200 series spec sheet, June 2023 (in German)](https://www.delltechnologies.com/asset/de-ch/products/networking/technical-support/dell-networking-n3200-powerswitch-specsheet.pdf), read 2026-12-29.
- Up to 12 switches of this series are looked after from one address, joined at 400 Gb/s. [Dell PowerSwitch N3200 series spec sheet, June 2023 (in German)](https://www.delltechnologies.com/asset/de-ch/products/networking/technical-support/dell-networking-n3200-powerswitch-specsheet.pdf), read 2026-12-29.
- This switch has a lamp named Stack Master: green on the one in charge, dark on the others. Its two 100 Gb/s ports are "for stacking". [Dell N3200-ON Installation Guide](https://dl.dell.com/topicspdf/networking-n3200-on_install-guide3_en-us.pdf), read 2026-12-29.
- "It is therefore recommended to always use a ring topology when stacking." A chain that loses a middle switch or cable can end with "multiple masters and ip address conflicts". Said of the older N4000. [Dell, Stacking Dell Networking N4000](https://i.dell.com/sites/csdocuments/Shared-Content_data-Sheets_Documents/en/Stacking_Dell_Networking_N4000.pdf), read 2026-12-29.
- The switch in charge names the one that stands ready. When it fails there is "no more than a 50 ms interruption". Said of the N4000. [Dell, Stacking Dell Networking N4000](https://i.dell.com/sites/csdocuments/Shared-Content_data-Sheets_Documents/en/Stacking_Dell_Networking_N4000.pdf), read 2026-12-29.
- New software goes to the one in charge, which passes it on. Then "All switches in the stack reloads." Said of the N4000. [Dell, Stacking Dell Networking N4000](https://i.dell.com/sites/csdocuments/Shared-Content_data-Sheets_Documents/en/Stacking_Dell_Networking_N4000.pdf), read 2026-12-29.
- The sheet of this series also promises firmware upgrades without time offline, and lists a way to run switches as a pair. It does not say that a joined pile can be upgraded that way. [Dell PowerSwitch N3200 series spec sheet, June 2023 (in German)](https://www.delltechnologies.com/asset/de-ch/products/networking/technical-support/dell-networking-n3200-powerswitch-specsheet.pdf), read 2026-12-29.
- The steps for the older N2000 and N3000 end with a cable from the last switch back to the top one. [Dell support, How to stack N2000 or N3000 switches](https://www.dell.com/support/kbdoc/en-us/000116644/dell-emc-networking-how-n2000-lub-n3000?lang=en), read 2026-12-29.
- The series was still shown on Dell's page for Hong Kong in October 2026. [Dell Hong Kong, N3200 series](https://www.dell.com/en-hk/shop/ipovw/networking-n3200-series), read 2026-12-29.
- This switch can run three systems: OS6, OS10 or SONiC. Written by a Dell moderator in July 2024. [Dell community, N3248TE-ON](https://www.dell.com/community/en/conversations/networking-general/n3248te-on-dac-100g-vlt-domain/668fbfe745b2fb6eebfb8b94), read 2026-12-30.
- OS10 can't join switches into a stack. Written by a Dell moderator in October 2023, about another switch. [Dell community, stacking and OS10](https://www.dell.com/community/en/conversations/networking-general/stack-2x-4148t-on-switches/652eb3fb35c28c5d4c079fe9), read 2026-12-30.

**Worked out from those**

- 8 × 48 = 384 sockets. A chain of eight has 7 cables and a ring has 8. One cut turns a ring into a chain of eight, and a chain into two pieces.

**Chosen for this example**

- The twin assumes that this switch runs OS6, and that it hands over and restarts the way Dell describes for the older N4000. Dell's guide for this model could not be opened.
- The office with eight switches, the name and address on the plate, and which cable fails.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The guide for the older N4000 is still the only place found that says what happens when a chain is cut and that all switches restart together. The N3200 install guide confirms the two joining ports and a lamp for the switch in charge, and nothing more.
- The N3200 sheet promises firmware upgrades without time offline but does not say how, so the last step says to ask Dell.
- What the desks on the cut-off piece notice was not read anywhere, and the twin says so.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every switch is counted once on every step
- the same fault splits the chain and not the ring
- a ring with one cut never has two bosses
- a chain with one cut always has two and so has a ring with two
- when the boss dies the rest of a ring stays together
- a restart for new software takes every switch
- two plates are orange only when two bosses are alive

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
