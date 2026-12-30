# PowerScale SmartQuotas: promises 500 terabytes out of 200, and can be full while nobody has taken too much

- **Twin:** [`DellPowerScaleSmartQuotas/`](../DellPowerScaleSmartQuotas/README.md) · **Family:** storage · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerScale` shows how a cluster grows, and `PhysicsStorage` how full a system may get before it slows down. The spec for `DellStorageResourceManager` finds storage that was given away and not used. This one gives it away on purpose.

## The idea

A thousand people get 500 gigabytes each. That makes 500 terabytes, and in the cellar there are 200. This isn't cheating. Most people never use a tenth of what they are given, and whoever buys all 500 at the start pays for years for empty disks. So everybody has a limit, and the limit is a promise. The software watches that nobody goes over it. What it can't watch is the sum. If a hundred people fetch what was promised to them, each is well within the rules, and the cluster is full for all the others too. That is why the important number isn't on any single user. It is the alarm at 75 percent, and the time between the alarm and the day when new disks arrive.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Three kinds of limit. A hard one can't be passed. A soft one can be passed for a time, and then writing stops. An advisory one only reports | read from Dell, summarised ([paper on SmartQuotas](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h10575-wp-powerscale-onefs-smartquotas.pdf)) |
| More may be promised than is there. Dell's own example has 1,000 users with 500 GB each on 200 TB, and an alarm at 75 percent | read in the same paper |
| Besides limits there are quotas that only count | read in the same paper |
| It can count what lies on the disks, with the extra data that protects it, or only the files themselves | read in the same paper |
| Up to 500,000 quotas in a cluster | read in the same paper, for version 8.2 and later |
| The root user and system work can pass a limit | read in the same paper |
| A folder with files can't simply be moved into an area with other limits | read in the same paper |
| Protection takes a quarter on top of the files | illustrative. The real share depends on how many nodes there are and on the setting |
| Who uses how much, and when | illustrative |

**Added up:** 1,000 times 500 GB are 500 TB, two and a half times the 200. With a quarter on top, 200 TB on the disks hold 160 TB of files. So on average everybody may fill 160 GB before it is full, which is 32 percent of the promise. If 100 people take their whole 500 GB, that is 50 TB of files alone. At 120 GB each they had 12, so 38 come on top.

## The picture

No address of a picture was seen for this software. Use the picture of the cluster from the `DellPowerScale` twin and a drawing of the thousand glasses. Do not copy anything.

## The map

**Above, a wall of small glasses, one for each user, all of the same size, and each with a line at 500. Below, a single tank with a line at 200. From every glass a thin pipe leads into the tank, and what is poured into a glass appears in the tank.** The tank has two colours: files, and the extra data that protects them. **At three quarters of its height sits a bell.** Beside the tank stands an empty place for more nodes, and on a lorry far to the left are the nodes that have been ordered. **Over the wall of glasses is a counter: "over the limit: 0".** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `promise`. **Ledger:** the 200 TB on the disks: files, protection, free. The total is 200 on every step.

| Step | What happens | Files / protection / free | People over their limit |
|---|---|---|---|
| 1 | 1,000 folders are made, each with a limit of 500 GB. 500 TB are promised | 0 / 0 / 200 | 0 |
| 2 | After a year people have used 80 GB on average | 80 / 20 / 100 | 0 |
| 3 | The bell at 75 percent. New nodes are ordered | 120 / 30 / 50 | 0 |
| 4 | Before they arrive, a project of a hundred people fills its folders to the limit, and the others add a little | 160 / 40 / 0 | 0 |
| 5 | Old projects are cleared out in a hurry, and people can write again | 112 / 28 / 60 | 0 |

Step 1 makes the claim: 500 have been promised, and not one disk has been bought for the other 300. Step 4 is the cost. Nobody can save anything any more, not even someone with 480 GB left of their promise, and the counter for broken rules stands at nought.

## Components, builds and tour

- **Categories:** cluster, nodes, folders, hard limit, soft limit, advisory limit, alarm, protection, report, order.
- **Builds:** Generous promises with an early bell. Promises that add up to exactly what is there. Soft limits with a week of grace, which give people time to tidy up themselves.
- **Signature step:** `full-with-nobody-over`
- **Question:** The cluster is full. How many people must have gone over their limit? A: at least one. B: about a hundred. C: none. Answer: C.

## Tests that only this twin has

- The three figures add to 200 on every step.
- Protection is always a quarter of the files.
- With hard limits, the number of people over their limit is 0 on every step, also when it is full.
- If the promises add up to no more than 160 TB of files, step 4 can't happen.

## Open questions

- What does a user see in their folder: the promise or what is really left? The paper that was read doesn't say, and it decides how much of a surprise step 4 is.
- How long do new nodes take to arrive? That time, and not the 75 percent, decides whether the bell is early enough.
- How much slower does the cluster get when it is nearly full? `PhysicsStorage` may have the answer.
