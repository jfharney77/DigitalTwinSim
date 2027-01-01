# DellConnectedProvisioning

A twin of Dell Connected Provisioning. Its one idea: **A laptop that gets its company's programs in the factory, so only half a gigabyte is left for the first morning, unless the box has waited more than six months and everything may have to be loaded again.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellConnectedProvisioning.md`](../product_specs/DellConnectedProvisioning.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellConnectedProvisioning        # backend :8317, frontend :5490
```

Trace endpoint: `GET /api/load` (8 steps, the last 6 of them the act, `load`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `seven-gigabytes-before-the-door` (`#tour/seven-gigabytes-before-the-door`); the beat before it, `in-the-factory`, carries the question.

## The act

Where the laptop's 17 GB were loaded, in GB. The rows add to the last column on every step.

| Step | Label | In the factory | Over the home line | Not there yet | Windows and the company's programs |
|---|---|---|---|---|---|
| 2 | The laptop is built | 0 | 0 | 17 | 17 |
| 3 | Windows goes on | 10 | 0 | 7 | 17 |
| 4 | The company's programs follow, and the box is sealed | 16.5 | 0 | 0.5 | 17 |
| 5 | The first morning, a week later | 16.5 | 0.5 | 0 | 17 |
| 6 | Its twin stays in the cupboard | 16.5 | 0 | 0.5 | 17 |
| 7 | It has to begin again | 10 | 7 | 0 | 17 |

Under the map the reader sets "Programs are loaded" (2 choices) and "Time on the shelf" (5 choices) and "The line at home" (5 choices). The page looks up one of 50 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- In its factory Dell loads Windows and drivers, registers and enrolls each PC, and adds programs, updates, rules and security settings. The user finishes with "just a few keystrokes". [Dell, Connected Provisioning data sheet](https://www.delltechnologies.com/en-bh/collaterals/unauth/data-sheets/services/connected-provisioning-data-sheet.pdf), read 2026-12-30.
- "Productive in minutes, not hours." That is Dell's claim, and the page gives no measurement and no limit on storage. [Dell, Connected Provisioning](https://www.dell.com/en-us/lp/connected-provisioning), read 2026-12-30.
- The average image customers asked for was 17 GB: about 10 GB of Windows and 7 GB of programs. The post is from about 2020. [Dell, Autopilot White Glove Comes of Age](https://www.dell.com/en-au/blog/autopilot-white-glove-comes-of-age/), read 2026-12-30.
- Loading a PC this way in Dell's building must not take longer than four hours. [Dell, ProDeploy Suite for PCs, service description](https://i.dell.com/sites/csdocuments/Legal_Docs/en/pro-deploy-suite-for-pcs-sd-en.pdf), read 2026-12-30.

**Read elsewhere**

- "Run the user flow within six months after the technician flow finishes." Later, certificates may no longer be valid, and programs then report errors. [Microsoft Learn, Windows Autopilot for pre-provisioned deployment](https://learn.microsoft.com/en-us/autopilot/pre-provision), read 2026-12-30.
- The user's part should also not start sooner than 90 minutes after the factory's. It brings the rules and programs meant for that person. [Microsoft Learn, Windows Autopilot for pre-provisioned deployment](https://learn.microsoft.com/en-us/autopilot/pre-provision), read 2026-12-30.
- A PC that was prepared this way can't enroll a second time until somebody deletes its old record in Microsoft Intune. [Microsoft Learn, Windows Autopilot for pre-provisioned deployment](https://learn.microsoft.com/en-us/autopilot/pre-provision), read 2026-12-30.

**Worked out from those**

- Gigabytes times 8,000, divided by the megabits a second and by 60, are minutes: 1.3 for 0.5 GB at 50 Mb/s, and 18.7 for 7 GB. For 500 laptops 7 GB each are 3.5 TB.

**Chosen for this example**

- 0.5 GB for the personal part, and a free home line of 50 Mb/s. Installing takes longer than the download that is counted here.
- A laptop that waited too long is set back to Windows and loads all programs at home. Microsoft only says that programs may fail, so this is the worse case. That Dell's service is bound to the six months is inferred from its use of Autopilot; other management programs may have other limits.
- The three customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The act has six steps and not five: the months on the shelf are a step of their own, because nothing moves then and that is the trap.
- The question on the tour is how much still comes over the home line, because it stands right before the beat that answers it. The spec's question about the cupboard became the text of the next beat.
- New since the spec: Microsoft says that an old record has to be deleted before the laptop can enroll again, so the late laptop also needs somebody in the company's IT. The twin says so.
- New since the spec: Dell allows up to four hours for the loading in its factory. So the minutes here are download time and no promise about the morning.
- Open: Dell's own pages give no longest time on the shelf. The six months are Microsoft's.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- seventeen gigabytes on every step
- the squares agree with the ledger
- minutes are the gigabytes at home divided by the line
- within six months the common programs are never loaded again
- a sealed laptop gains nothing on the shelf
- without the service the shelf does not matter
- the school and the five hundred
- every answer of the panel is a whole laptop

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
