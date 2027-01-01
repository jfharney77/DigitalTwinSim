# DellImageAssist

A twin of Dell Image Assist. Its one idea: **One finished Windows for every model in the company, built on a PC that has no real parts: it fits everywhere because the drivers are missing, so somebody has to add them at the end.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellImageAssist.md`](../product_specs/DellImageAssist.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellImageAssist        # backend :8340, frontend :5513
```

Trace endpoint: `GET /api/image` (7 steps, the last 5 of them the act, `image`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `fits-everywhere-because-it-lacks-something` (`#tour/fits-everywhere-because-it-lacks-something`); the beat before it, `a-new-model`, carries the question.

## The act

The year's new PCs, in PCs. The rows add to the last column on every step.

| Step | Label | Ready to use | Drivers missing | Waiting for an image | All PCs bought in the year |
|---|---|---|---|---|---|
| 2 | One image for each model | 1,000 | 0 | 0 | 1,000 |
| 3 | One model is replaced | 950 | 0 | 50 | 1,000 |
| 4 | One image with the drivers left out | 1,000 | 0 | 0 | 1,000 |
| 5 | An order without the option | 900 | 100 | 0 | 1,000 |
| 6 | IT adds the drivers itself | 1,000 | 0 | 0 | 1,000 |

Under the map the reader sets "Models in the company" (6 choices) and "The image" (4 choices) and "Changes in a year" (3 choices). The page looks up one of 72 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "A static image captures one configuration." A dynamic one "is hardware agnostic and can be updated with the latest drivers at the factory". Dell offers it to companies that don't set up their PCs from the cloud, and still advises testing on the PCs that will be used. [Dell Image Assist](https://www.dell.com/imageassist), read 2026-12-30.
- Version 11.2.0 is from February 2026 and handles 64-bit Windows 10 and 11. [Dell ImageAssist 11.2.0 Release Notes, February 2026](https://dl.dell.com/topicspdf/dell-imageassist_Release-Notes_en-us.pdf), read 2026-12-30.
- Dell's moderator, October 2021: an image made in a virtual machine without drivers can work on different hardware. A static one holds the drivers of one model "and works only on that model". [Dell Community, Dynamic v Static using Dell Image Assist](https://www.dell.com/community/en/conversations/image-assist/dynamic-v-static-using-dell-image-assist/647f9762f4ccf8a8dea5694f), read 2026-12-30.
- The factory installs the newest drivers as they come out. "Customers must opt in for these updates." [Dell ImageAssist data sheet, July 2021](https://www.dell.com/content/dam/digitalassets/active/en/unauth/data-sheets/services/ImageAssist_Datasheet.pdf), read 2026-12-30.
- Image Assist is one of the ways of installing that can have drivers added at the factory. [Dell, Factory Dynamic Driver Injection](https://www.dell.com/support/kbdoc/en-bb/000147394/factory-dynamic-driver-injection), read 2026-12-30.
- Driver packs hold the drivers for a whole generation of models and work with Image Assist. There are packs for the newest Windows 11. [Dell Family Driver Packs](https://www.dell.com/support/kbdoc/en-us/000180534/dell-command-deploy-driver-packs), read 2026-12-30.
- A customer whose PCs were set up without their drivers wrote that the image itself went on without trouble, that drivers were missing afterward, and that Windows Update brought some of them later. [Dell Community, Drivers are being ignored during Image Assist deployment](https://www.dell.com/community/ImageAssist/Drivers-Are-Being-Ignored-During-Image-Assist-Deployment/m-p/7731420), read 2026-12-30.

**Worked out from those**

- 20 models times 50 are 1,000 PCs. With one change a month, 20 images mean 240 rebuilds a year and one image means 12.

**Chosen for this example**

- The company with 20 models and 50 PCs of each, the monthly change, the model that is replaced, and the order for 100 PCs without the option.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked what a PC looks like when nobody added the drivers. A customer's report on Dell's forum says that Windows brings some of them later, so the step says that these PCs start and that parts of them don't work, and not that they are dead.
- The spec asked whether the service is still sold. Dell's page still offers the download and version 11.2.0 is from February 2026, so the twin was built.
- That the customer has to ask for the drivers is read only in the data sheet of July 2021. The newer pages don't mention it either way.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every pc of the year is counted on every step
- a fixed image never makes another model ready
- an image without drivers makes a pc ready only if somebody adds them
- rebuilds are images times changes
- with one model the old way is no more work

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
