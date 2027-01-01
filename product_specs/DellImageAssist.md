# Dell Image Assist: builds one Windows for twenty kinds of PC by leaving the drivers out, and trusts the factory to put them in

- **Twin:** [`DellImageAssist/`](../DellImageAssist/README.md) · **Family:** management · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** the spec [`DellConnectedProvisioning`](DellConnectedProvisioning.md) has programs loaded into a ready-made Windows. [`DellCommandSecureBIOS`](DellCommandSecureBIOS.md) sets what lies below Windows. This one is about the Windows itself, and about how many copies of it a company has to look after.

## The idea

A company wants its PCs to be alike: the same Windows, the same programs, the same background. So it makes a finished Windows once and has it copied onto every PC. But PCs differ inside, and each needs the drivers for its own parts. In the old way there is therefore one copy for each model, and a company with twenty models has twenty. When the mail program gets an update, someone builds twenty again. Image Assist turns this round. The Windows is built on a virtual PC that has no real parts at all, and no drivers are put in. That makes it fit everywhere, and equally ready for nowhere. The missing piece is added at the end by Dell's factory, where they know which model is on the belt. The one copy depends on that last hand, and one has to ask for it.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "Static" fixes one configuration. "Dynamic" is independent of the hardware, and the factory adds the newest drivers | read from Dell, summarised ([service page](https://www.dell.com/imageassist)), in a copy from 2026-12-28 |
| Dynamic images are built on a virtual machine and without drivers. Static ones hold the drivers of one model and work only there | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/image-assist/dynamic-v-static-using-dell-image-assist/647f9762f4ccf8a8dea5694f)) |
| Dell's factory installs the newest drivers as they come out, but the customer has to choose this | read from Dell, summarised ([data sheet](https://www.dell.com/content/dam/digitalassets/active/en/unauth/data-sheets/services/ImageAssist_Datasheet.pdf)), from July 2021 |
| A checking tool looks through settings, services, programs and drivers and warns of whatever would tie the image to one model | read on the service page and in the data sheet |
| Dell still advises testing on the models that will be used | read on the service page |
| Dell names it for companies that don't set up their PCs from the cloud | read on the service page |
| There are packs of drivers for whole families of models | read from Dell, summarised ([article on drivers from the factory](https://www.dell.com/support/kbdoc/en-bb/000147394/factory-dynamic-driver-injection)) |
| 1,000 PCs a year of 20 models, 50 of each | illustrative |

**Added up:** 20 models times 50 are 1,000 PCs. With one image for each model and one change a month, that is 240 rebuilds a year. With one image for all it is 12. A 21st model costs one more image in the old way and one test in the new one.

## The picture

A program has no front to photograph, and no address of a picture was seen. Use a drawing of a mould and a belt. Do not copy anything.

## The map

On the left hangs a wall of twenty moulds, one for each model, with a small cog in each. In front of them someone is busy filling the same dough into all twenty. **On the right hangs a single mould, and the place for the cog is empty.** From there a belt leads to a hall with Dell's name on it. **Twenty kinds of laptop stand on the belt, and at the end somebody puts the fitting cog into each.** Beside the belt is a box on the order form. **If it is not ticked, the last person does not come.** In a corner stands a crate with the cogs for whole families, for those who have to help themselves. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `image`. **Ledger:** 1,000 PCs in a year: ready to use, drivers missing, waiting for an image. The total is 1,000 on every step.

| Step | What happens | Ready / drivers missing / waiting | Images to look after |
|---|---|---|---|
| 1 | The old way: one image for each of the 20 models | 1,000 / 0 / 0 | 20 |
| 2 | Dell replaces one model by a new one, and its image does not exist yet | 950 / 0 / 50 | 20 |
| 3 | One image without drivers, and the factory adds them | 1,000 / 0 / 0 | 1 |
| 4 | An order for 100 PCs goes out, and nobody has ticked the box | 900 / 100 / 0 | 1 |
| 5 | IT helps itself with Dell's packs of drivers | 1,000 / 0 / 0 | 1 |

Step 3 makes the claim, and the last column shows it. Step 4 is the cost. An image that suits every PC is one in which something is missing on every PC, and it is only complete if the last station knows about it.

## Components, builds and tour

- **Categories:** Windows, programs, drivers, virtual PC, checking tool, factory, order option, packs of drivers, test.
- **Builds:** A company with two models, for which two fixed images are quite enough. A university with thirty. A company that sets everything up from the cloud and needs no image at all.
- **Signature step:** `fits-everywhere-because-it-lacks-something`
- **Question:** Why can one image serve twenty kinds of PC? A: because it holds the drivers for all twenty. B: because it holds none, and they are added at the end. C: because the PCs have the same parts. Answer: B.

## Tests that only this twin has

- The three figures add to 1,000 on every step.
- A fixed image never makes a PC of another model ready.
- An image without drivers makes a PC ready only if somebody adds them, the factory or IT.
- The number of rebuilds is always the number of images times the number of changes.

## Open questions

- What does a PC look like on which the drivers were not added? Windows brings many of its own and fetches more over the network, so step 4 may be milder than drawn. It should be tried or looked up.
- Is the service still sold with new orders? The page is up and was changed in December 2026, but the data sheet is from 2021.
- How often do images have to be made anew for a new edition of Windows itself? That would put a second column of work beside the first.
