# PowerEdge Fault Resilient Memory: keeps a second copy of the one program that would take all the others down with it

- **Twin:** [`DellFaultResilientMemory/`](../DellFaultResilientMemory/README.md) · **Family:** server · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerEdgeR960` says in its notes that this setting exists and that it isn't full mirroring. The spec for [`DellTPMModule`](DellTPMModule.md) protects a server's secret. This one protects a server's footing.

## The idea

A server holds forty virtual machines, and under them runs one small program that keeps them apart, the hypervisor. Memory now and then has a spot that can't be read any more. If it lies in one of the machines, that is bad for this one. If it lies in the program underneath, all forty fall. One could keep everything twice, and then half of the dear memory would be gone. This setting is a middle way. It keeps only a small area twice, an eighth of the memory, and the hypervisor moves in there. If a spot breaks in it, the copy steps in and nobody notices. All the rest stays as it was. That is what one should know before one turns it on. It isn't the guests that are insured but the house.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The mode makes an area that shields the hypervisor from memory errors that can't be corrected and would stop the server | read from Dell, summarised ([VMware guide](https://www.dell.com/support/manuals/en-in/vmware-esxi-6.x/esxiiigpub-v1/overview-dell-fault-resilient-memory?guid=guid-aa3a377c-ee4f-46f9-8597-12838b421738&lang=en-us)) |
| It can take up to 25 percent of the memory on the 12th generation of servers and 12.5 on the 13th | read in the same guide |
| On the R960 one sets the percentage oneself. A second mode makes an area at each processor | read from Dell, summarised ([R960 memory settings](https://www.dell.com/support/manuals/en-us/poweredge-r960/per960_ism_pub/memory-settings?guid=guid-a00c86b4-1194-430a-8de6-0d5f19118c1f&lang=en-us)) |
| It works only with eight or sixteen memory modules for each processor | read from Dell, summarised ([R960 memory rules](https://www.dell.com/support/manuals/en-us/poweredge-r960/per960_ism_pub/general-memory-module-installation-guidelines?guid=guid-841ca5c9-cf8d-4c22-9ea0-761296b8c5d7&lang=en-us)) |
| It needs one of the larger VMware licences | read from Dell, summarised ([film from May 2025](https://www.dell.com/support/contents/en-ca/videos/videoplayer/how-to-enable-and-configure-fault-resilient-memory-for-os/6079804660001)) |
| With the same technique at Lenovo, 25 percent of 128 GB leaves 96. An error outside the area can stop the whole server too, and single machines can be let into the area | read at Lenovo, summarised ([paper on ESXi](https://lenovopress.lenovo.com/lp1877-using-memory-mirroring-and-address-range-mirroring-in-esxi)). That it is the same at Dell is inferred |
| 512 GB of memory and 40 virtual machines | illustrative |

**Added up:** 12.5 percent of 512 are 64 GB for the copy. 64 more are the area itself, which can still be used, and 384 are ordinary. So 448 GB can be used. Keeping everything twice would leave 256.

## The picture

No address of a picture was seen. Use a drawing of a house with many floors. Do not copy anything.

## The map

A house stands there, with forty rooms, and under it a foundation. **The foundation is drawn twice, one behind the other, joined by fine lines.** The rooms above it are there only once. **In one room there is a crack, and the room is dark. The others are lit.** In a second picture beside it the crack is in the foundation. **There the rear one has taken the load, and all forty rooms are lit.** In a third, without the setting, the foundation is single, the crack goes through it, and the whole house is dark. At the edge a bar shows how much of the ground the second foundation takes up. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `footing`. **Ledger:** 512 GB: ordinary, kept twice, the copy. The total is 512 on every step.

| Step | What happens | Ordinary / kept twice / copy | Machines still running |
|---|---|---|---|
| 1 | The setting is off, and the forty run | 512 / 0 / 0 | 40 |
| 2 | A spot breaks under the hypervisor | 512 / 0 / 0 | 0 |
| 3 | The setting is turned on, and the server starts again | 384 / 64 / 64 | 40 |
| 4 | The same spot breaks | 384 / 64 / 64 | 40 |
| 5 | A spot breaks in one of the machines | 384 / 64 / 64 | 39 at best |

Step 4 makes the claim: the same fault as in step 2, and nothing falls. Step 5 is the limit. For that room there is no copy, and if things go badly the fault takes more than the one room with it.

## Components, builds and tour

- **Categories:** modules, processors, ordinary memory, doubled area, copy, hypervisor, guests, setting in the BIOS, licence.
- **Builds:** A server with forty small machines. A server with one large database, for which the setting does little. A server with twelve modules a processor, where it can't be turned on.
- **Signature step:** `the-house-not-the-guests`
- **Question:** Fault Resilient Memory is on. A memory spot inside one virtual machine breaks. What protects this machine? A: the copy. B: nothing, the copy is for the hypervisor. C: the other processor. Answer: B.

## Tests that only this twin has

- The three figures add to 512 on every step.
- The last two are always equal.
- A fault in the doubled area never changes the number of machines.
- With a number of modules other than eight or sixteen a processor, the setting is refused.

## Open questions

- Is the copy taken exactly as in the sum above? Dell gives the share it takes, and the split comes from Lenovo's example. The whole ledger rests on it.
- Which of today's servers still have it? The figures in percent are for old generations, and only the R960's page was read for a new one.
- What does ESXi do today when a spot breaks in a guest? Between one lost machine and a whole lost server there is a wide gap, and step 5 depends on it.
