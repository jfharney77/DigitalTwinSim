# Dell Connected Provisioning: loads a company's programs in the factory, and then the laptop mustn't lie on a shelf for half a year

- **Twin:** [`DellConnectedProvisioning/`](../DellConnectedProvisioning/README.md) · **Family:** lifecycle · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** the spec for `DellPCaaS` is about how long a laptop stays, and the one for `DellSafeSupplyChain` about who opened its box. Here the box holds something that goes off.

## The idea

A new employee gets a laptop sent home. It is empty except for Windows, and the company's programs have to come over the line in the living room. That is seven gigabytes, and the first morning at work is spent watching a bar. Dell offers to load these seven gigabytes in the factory. The laptop is signed in to the company's management there, gets its programs and rules, and is sealed again. At home only the things are missing that belong to this one person, and they are few. But a laptop that has been prepared this way carries passes with a date. Microsoft says that the person should sign in within six months. After that some of the passes may no longer be valid, and the programs report errors. So the service saves the most for a company that hires every week, and the least for one that keeps fifty laptops in a cupboard to be safe.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Dell loads Windows, registers the device, enrols it, and adds programs, updates, rules and security settings, all in its own building | read from Dell, summarised ([data sheet](https://www.delltechnologies.com/en-bh/collaterals/unauth/data-sheets/services/connected-provisioning-data-sheet.pdf)) |
| The user finishes with a few keystrokes in a few minutes | Dell's claim, on the same sheet. No measurement is given |
| Dell still offers the service | seen in the [US pages](https://www.dell.com/en-us/lp/connected-provisioning), in a copy from 2026-12-22 |
| A customer's image is 17 GB on average, about 10 of them Windows and 7 programs | read from Dell, summarised ([blog on Autopilot](https://www.dell.com/en-au/blog/autopilot-white-glove-comes-of-age/)). The post is some years old |
| Most of Autopilot runs at Dell, and the user does the user's part at the first start | read in the same post |
| The user's part should come within six months. Later, certificates may be invalid and programs may fail to install | read from Microsoft, summarised ([pre-provisioning](https://learn.microsoft.com/en-us/autopilot/pre-provision)) |
| It should also not come sooner than 90 minutes after sealing | read on the same page |
| In the user's part come the rules and programs that are meant for this person | read on the same page |
| Dell's service is bound to the same six months | inferred, because it uses Autopilot. With other management programs it may be different |
| 0.5 GB for the personal part, and a home line of 50 megabits a second | illustrative |
| A laptop that waited too long is set back and loads its programs over the line | assumed for the twin |

**Added up:** 10 and 7 are 17. Of the 7, the factory loads 6.5. Over 50 megabits a second, 0.5 GB takes 1.3 minutes and 7 GB takes 18.7, if the line is free and nothing goes wrong. For 500 laptops in one office, 7 GB each are 3.5 terabytes.

## The picture

Dell's page for the ProDeploy services has a picture at `https://i.dell.com/is/image/DellContent/content/dam/ss2/page-specific/dell-com-landing-page/services-migration/connected-provisioning-980x666.png?fmt=png-alpha&wid=980&hei=666`. The address comes from Dell's page; the picture was not looked at. Pair it with a drawing of the way from the factory to the table. Show it live from Dell (skill, step 8). Do not copy it.

## The map

A road from left to right. On the left is the factory with a bench, and **above the bench a thick pipe**. In the middle is a shelf with boxes, and **over the shelf hangs a calendar with six leaves**. On the right is a living room with a table, a laptop and **a thin pipe that comes out of the wall**. **On the laptop's lid is a tank with a mark at 17, and it can be seen which pipe has filled which part.** On every box is a small seal with a date. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `load`. **Ledger:** the 17 GB of one laptop: loaded in the factory, loaded at home, still missing. The total is 17 on every step.

| Step | What happens | Factory / home / missing | Minutes on the home line |
|---|---|---|---|
| 1 | The laptop is built, and its drive is empty | 0 / 0 / 17 | 0 |
| 2 | Windows is put on | 10 / 0 / 7 | 0 |
| 3 | The company's programs and rules follow. Then it is sealed | 16.5 / 0 / 0.5 | 0 |
| 4 | The employee unpacks it a week later and signs in | 16.5 / 0.5 / 0 | 1.3 |
| 5 | Its twin from the same delivery is unpacked after seven months and has to begin again | 10 / 7 / 0 | 18.7 |

Step 4 makes the claim: at the table, 97 percent is already there. Step 5 is the cost, and it is the living-room morning that the company had paid to avoid. Nothing on the outside of the box says that it is too late.

## Components, builds and tour

- **Categories:** laptop, drive, Windows, programs, rules, certificates, management service, TechDirect, factory bench, shelf, home line.
- **Builds:** A firm that hires every week and has each laptop sent straight home. A school that orders in spring and hands out in autumn, which is close to the limit. A firm without the service, where all seven gigabytes go over the line.
- **Signature step:** `seven-gigabytes-before-the-door`
- **Question:** A company keeps prepared laptops in a cupboard. Which one will give trouble? A: one from last week. B: one from last month. C: one from eight months ago. Answer: C.

## Tests that only this twin has

- The three figures add to 17 on every step.
- The minutes are the gigabytes loaded at home divided by the speed of the line, always.
- A laptop signed in within six months never loads the common programs again.
- A sealed laptop never gains a gigabyte on the shelf.

## Open questions

- What does Dell itself say about the longest time on the shelf? The figure is Microsoft's, and the rest is inferred.
- What really happens after seven months? Perhaps the sign-in works and only some programs fail. The twin shows the worse case and says so.
- How old are the programs when the box is opened? Updates since the sealing would have to come over the home line too, and the twin leaves them out.
