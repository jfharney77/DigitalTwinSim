# PowerFlex for Public Cloud: keeps a third of its disks empty, so that every block can get its second copy back after a whole zone goes dark

- **Twin:** [`DellPowerFlexPublicCloud/`](../DellPowerFlexPublicCloud/README.md) · **Family:** platform · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerFlex` rebuilds after one server is lost in one room. Here the rooms are three availability zones of a cloud region, and the thing that is lost is one of the zones. `DellPowerScaleAzure` runs file storage in a cloud and is about the first copy across the link.

## The idea

A cloud region is several separate sites called zones. Dell's block storage software, earlier sold as APEX Block Storage for AWS, runs on rented servers in three of them. Each block is written twice, and never twice in the same zone. When a zone goes dark, every block has a copy somewhere else, and work carries on without a restore and without a second system standing by. Then the software makes the missing copies again in the two zones that are left. For that it needs room, and the room has to be there before the bad day. Two copies and one empty third mean that of three terabytes rented, one holds data.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Sold today as "Dell PowerFlex for Public Cloud", for AWS and Microsoft Azure, with one or several zones | read from Dell, summarised ([product page](https://www.dell.com/en-us/shop/data-storage/block-storage/sl/dell-powerflex-for-public-cloud)) |
| Across zones, each zone is one fault set. Three zones need at least six storage servers, and more are added three at a time | read from Dell, summarised ([design paper](https://www.dell.com/en-us/infohub/articles/dell-apex-block-storage-for-aws)), last revised in February 2024 |
| Two copies of each block, on different servers. With fault sets, "in the rare event of a total AZ failure, no storage data loss occurs" | read from the same paper |
| Spare room must be large enough to rebuild the largest server or fault set. Dell gives no percentage | read from the same paper |
| An i3en.12xlarge server has four local 7.5 TB drives, 30 TB. What is on them does not survive the server being shut down | read from the same paper |
| Dell switched off one of three zones under a running database. The speed dipped and came back | read from Dell, summarised ([SQL Server test](https://www.dell.com/en-us/infohub/articles/dell-apex-block-storage-for-aws-microsoft-sql-server-2022-on-linux-with-multi-az-resiliency)) |
| In Dell's test of a lost zone, four servers of this kind rebuilt at about 5,439 MB/s | read from Dell, summarised ([performance paper](https://i.dell.com/AssetLink/gbab2j1f743a5004v243qyoekk4h6rvv.pdf)) |
| Traffic between zones is charged by the cloud | Dell's page says to plan for data-transfer costs. The price was not looked up |
| Six servers, filled to the last terabyte | illustrative. Nobody should run it that full |

**Added up:** six servers of 30 TB are 180 TB, 60 in each zone. One zone's worth, 60, stays empty. The other 120 hold two copies of 60 TB. A lost zone takes 40 TB of copies with it. At 5,439 MB/s those are written again in 7,354 seconds, about 2 hours and 3 minutes.

## The picture

- **One region, three zones:** [Dell's page](https://www.dell.com/en-us/infohub/articles/dell-apex-block-storage-for-aws), [the drawing](https://i.dell.com/assetlink/img/global/-dl12udys-original.jpg), titled the logical design for several zones.
- **Two copies of a volume:** the same page, [the drawing](https://i.dell.com/assetlink/img/global/5093-011-v1-dl12udyu-original.png).

The addresses come from Dell's page; the drawings were not looked at. They show a design and not a machine. Pair the zones, the storage servers and the clients. Show them live from Dell (skill, step 8). Do not copy them.

## The map

Three columns, one for each **zone**, with two storage servers in each. Every server is a bar in three parts: copies, **kept empty**, free. Under the columns the servers that run the applications, each with a line to every storage server. One block is drawn as a pair of dots, **always in two different columns**. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `zone`. **Ledger:** TB rented: holding copies, kept empty for a rebuild, free, out of reach. The total is 180 on every step.

| Step | What happens | Copies / kept empty / free / out of reach |
|---|---|---|
| 1 | Six servers in three zones, nothing stored | 0 / 60 / 120 / 0 |
| 2 | 60 TB of data written, each block in two zones | 120 / 60 / 0 / 0 |
| 3 | One zone goes dark. 40 TB of copies and 20 of empty room go with it. Every block has at least one copy left | 80 / 40 / 0 / 60 |
| 4 | About two hours later the 40 TB have been written again, in the room kept for them | 120 / 0 / 0 / 60 |
| 5 | The zone comes back. Its local drives come back empty, so it takes a share of the copies again | 120 / 60 / 0 / 0 |

Step 4 makes the claim. Its zero is the cost: until the zone is back there is no room for a second loss. And on every other day a third of the bill is for disks with nothing on them.

## Components, builds and tour

- **Categories:** zones and fault sets, two copies, room kept empty, server types with local drives or rented volumes, clients, how a block finds its copies, charges between zones, one zone or three, AWS and Azure.
- **Builds:** A payments database that must stay up when a zone fails and cannot wait for a restore. A test system that can be rebuilt from last night's copy, where one zone is cheaper and nobody should pay for the empty third.
- **Signature step:** `the-room-kept-for-the-bad-day`
- **Question:** You rent 180 TB across three zones and want every block to have two copies again after losing a zone. How much data can you store? A: 90 TB. B: 60 TB. C: 180 TB. Answer: B.

## Tests that only this twin has

- The four figures add to 180 TB on every step.
- No block has both copies in one zone. The test looks at every block and not at a sample.
- After any one zone is taken away, every block has at least one copy. All three zones are tried.
- The hours of step 4 are TB divided by Dell's measured speed and never typed in.

## Open questions

- Dell's table gives 90 TB as the smallest advised cluster for this server type, which is three servers, and its text asks for six across zones. The twin uses six. Ask Dell which is meant.
- The papers read are from 2023 and 2024 and describe two copies. PowerFlex 5 on premises stores data with parity in place of copies. Whether the cloud version does so now would change every figure here.
- Whether the software counts a client's traffic between zones in any figure it shows. The bill does.
- Whether a returned zone is filled again without anyone asking.
