# DellFaultResilientMemory

A twin of PowerEdge Fault Resilient Memory. Its one idea: **A setting that keeps an eighth of a server's memory twice, for the one program that forty virtual machines stand on: a bad spot there stops nothing, and the forty themselves are as exposed as before.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellFaultResilientMemory.md`](../product_specs/DellFaultResilientMemory.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellFaultResilientMemory        # backend :8367, frontend :5540
```

Trace endpoint: `GET /api/footing` (8 steps, the last 6 of them the act, `footing`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-house-not-the-guests` (`#tour/the-house-not-the-guests`); the beat before it, `the-same-spot`, carries the question.

## The act

What the memory is used for, in GB. The rows add to the last column on every step.

| Step | Label | Ordinary memory | Kept twice, for the hypervisor | The copy | All the memory in the server |
|---|---|---|---|---|---|
| 2 | The setting is off, and all is well | 512 | 0 | 0 | 512 |
| 3 | A spot breaks under the hypervisor | 512 | 0 | 0 | 512 |
| 4 | The setting is turned on | 384 | 64 | 64 | 512 |
| 5 | The same spot breaks again | 384 | 64 | 64 | 512 |
| 6 | A spot breaks in one of the rooms | 384 | 64 | 64 | 512 |
| 7 | Put right, and what it costs | 384 | 64 | 64 | 512 |

Under the map the reader sets "Kept twice" (3 choices) and "The spot breaks" (2 choices) and "Modules a processor, 32 GB each" (3 choices). The page looks up one of 18 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The setting keeps a part of the memory twice, "specifically for hypervisors". One can choose "12.5% or 25% memory redundancy". Keeping everything twice would cost 50%. [Dell EMC PowerEdge YX4X Server Memory RAS white paper](https://dl.dell.com/manuals/common/dellemc_poweredge_yx4x_memoryras_v1_1.pdf), read 2026-12-30.
- The hypervisor puts its critical work there, and faults "that might normally crash the system should be otherwise averted". It is off when the server is delivered. [Dell EMC PowerEdge YX4X Server Memory RAS white paper](https://dl.dell.com/manuals/common/dellemc_poweredge_yx4x_memoryras_v1_1.pdf), read 2026-12-30.
- On the R960 the protected zone starts at the lowest memory address, and the size is set as a percentage. A second mode makes a zone at each processor. [Dell PowerEdge R960 Installation and Service Manual, Memory Settings](https://www.dell.com/support/manuals/en-us/poweredge-r960/per960_ism_pub/memory-settings?guid=guid-a00c86b4-1194-430a-8de6-0d5f19118c1f&lang=en-us), read 2026-12-30.
- "Fault Resilient Memory supports only eight and sixteen DIMMs per processor." A DIMM is a memory module. [Dell PowerEdge R960 Installation and Service Manual, General memory module installation guidelines](https://www.dell.com/support/manuals/en-us/poweredge-r960/per960_ism_pub/general-memory-module-installation-guidelines?guid=guid-841ca5c9-cf8d-4c22-9ea0-761296b8c5d7&lang=en-us), read 2026-12-30.
- On the generation that Dell calls YX5X, keeping all of the memory twice was dropped, and this setting stayed. [Dell EMC PowerEdge YX5X memory RAS white paper](https://dl.dell.com/manuals/common/dellemc_poweredge_yx5x_memoryras.pdf), read 2026-12-30.
- It is turned on under Memory Operating Mode, and the server starts again. VMware's side of it needs a vSphere Enterprise or Enterprise Plus license. [Dell support video, How to enable and configure Fault Resilient Memory](https://www.dell.com/support/contents/en-ca/videos/videoplayer/how-to-enable-and-configure-fault-resilient-memory-for-os/6079804660001), read 2026-12-30.

**Read elsewhere**

- When a bad spot is caught in time, VMware ESXi 7 and 8 shut down "the Virtual Machine consuming that page", and the server stays up. Other servers can then start the machine again. [Broadcom, Virtual machine powered off after a recoverable machine check](https://knowledge.broadcom.com/external/article/404366/virtual-machine-powered-off-with-error-v.html), read 2026-12-30.
- In a test by Lenovo with the same technique, a bad spot outside the protected part stopped the whole server. Of 128 GB with 25% kept twice, 96 can be used. Single machines can be let into the protected part. [Lenovo Press, Using Memory Mirroring and Address Range Mirroring in ESXi](https://lenovopress.lenovo.com/lp1877.pdf), read 2026-12-30.

**Worked out from those**

- The copy takes 12.5% of 512 GB, which is 64. The part it copies is another 64, and that can still be used. So 384 GB are ordinary and 448 can be used.

**Chosen for this example**

- A server with two processors and sixteen modules of 32 GB, forty machines of 9 GB each, and the two buyers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec doubted its own sum, because the split came from Lenovo. Dell's white paper settles it: the share that is chosen is what the copy costs, 12.5% or 25%, against 50% for everything.
- The spec's three houses side by side are one house that changes from step to step.
- A sixth step was added for what it costs every day, so that the step about the guests is followed by the price.
- The spec asked what happens today when a spot breaks in a guest. VMware shuts down that one machine if the fault is caught in time. In Lenovo's test the whole server stopped. The twin says 39 at best.
- Whether the newest servers, such as the R770, still have the setting was not found. The pages read are for the R960 and older ones.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the memory in the server is the total on every step
- the copy is always as large as what it copies
- the share is what the copy costs as in lenovos example
- the same fault stops all forty or none
- no share protects a guest
- only eight or sixteen modules are taken
- the forty still fit beside the copy
- the squares say what the ledger says

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
