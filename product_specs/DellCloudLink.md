# Dell CloudLink: lets an encrypted machine start only if it asks from the right place

- **Twin:** [`DellCloudLink/`](../DellCloudLink/README.md) · **Family:** resilience · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellSafeID` keeps a key in a chip that cannot be moved. The spec for `DellSecureEnterpriseKeyManager` keeps the keys of drives outside the server. A virtual machine has neither chip nor drive. It is a file, and that is the difficulty here.

## The idea

A stolen server is heavy, and somebody notices. A virtual machine is a file, and copying it takes minutes and leaves everything in its place. Encrypting it helps only if the key is not in the file as well. So CloudLink keeps the key and hands it over at each start, when the machine calls. Before it does, it looks at where the call comes from. If the address belongs to a network that was approved for this group of machines, the key goes out without anyone being asked. If not, the machine waits, half awake, until a person says yes. The copy in the thief's cellar calls nobody and stays a block of noise. The same rule applies to you. Give your machines new addresses, and they wait too.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| To get its key by itself a machine must "fulfill the requirements of a key release policy", have an address in an approved network and belong to an approved location | read from Dell, summarised ([guide 8.3](https://www.dell.com/support/manuals/en-us/powerflex-rack-hw/cl_administrator_guide_8_3_x/cloudlink-key-release-policies?guid=guid-89975f48-ade7-4f88-b154-8ee89e7b4ef7&lang=en-us)) |
| "If a machine starts up and its IP address does not belong to an approved network, the machine is put in the pending state" | read from Dell, summarised ([policies](https://www.dell.com/support/manuals/en-us/powerflex-rack-hw/cl_administrator_guide_8_3_x/cloudlink-center-key-release-policies-matrix?guid=guid-8bbec25d-7e3e-49ac-a0ea-1259c6939a10&lang=en-us)) |
| A waiting machine goes on only when an administrator accepts it. This check before the start exists in the editions for companies and for Azure | read from Dell, summarised ([KB 000271859](https://www.dell.com/support/kbdoc/en-ng/000271859/cloudlink-prestartup-authorization)) |
| It also keeps keys for VMware's own encryption and for the drives of PowerFlex | read from Dell, summarised ([KB 000013705](https://www.dell.com/support/kbdoc/el-gr/000013705/deployment-kb-dell-emc-cloudlink-a-recommended-practice-when-implementing-encryption-key-management?lang=en)) |
| At least one key server has to stand outside the encrypted storage. "Clusters will not return to service if KMS is internal on both clusters" | read in the same article |
| 100 starts, one of them a thief's | illustrative |

**Added up:** 99 + 1 = 100 in step 2, 95 + 5 in step 3.

## The picture

This is software. Dell's guide shows the states of a machine and the policies as drawings, and their addresses were not seen. The twin draws its own. Pair nothing with it. If a screen is found, show it live from Dell (skill, step 8). Do not copy it.

## The map

A gatekeeper's lodge with a board of keys. In front of it **a fence that encloses the approved networks**. Machines are boxes with a lock, and each start is a call to the lodge. **From inside the fence the key goes out at once. From outside the box stands at the fence with a yellow lamp.** Far off, beyond the edge, lies a copy whose call reaches nobody. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `ask-for-the-key`. **Ledger:** starts: running, waiting for a person, impossible. The total is 100 on every step.

| Step | What happens | Running / waiting / impossible |
|---|---|---|
| 1 | After an update all machines start again, from approved addresses | 100 / 0 / 0 |
| 2 | One of a hundred starts is a stolen copy in a cellar. It cannot reach the lodge | 99 / 0 / 1 |
| 3 | Five machines have moved to a new range of addresses, and nobody has told CloudLink | 95 / 5 / 0 |
| 4 | An administrator approves the new range and lets the five in | 100 / 0 / 0 |
| 5 | A power cut. CloudLink itself lies on the storage whose keys it keeps | 0 / 0 / 100 |

Step 2 makes the claim. Step 3 is the daily cost, and step 5 the one that nobody may pay: the key to the house is inside the house.

## Components, builds and tour

- **Categories:** lodge and its twins in other places, small program in each machine, groups, networks and locations, rules, waiting machines, disk for starting and disks for data, keys for others, copies of a machine, spare lodge.
- **Builds:** A company with machines at a provider it does not wholly trust. A firm with four machines in its own cellar, for which a locked door does more.
- **Signature step:** `asked-from-the-right-place`
- **Question:** An encrypted machine is given an address in a new network and is started. What happens? A: it starts. B: it is deleted. C: it waits for a person. Answer: C.

## Tests that only this twin has

- Starts add to 100 on every step.
- No key leaves for an address outside the approved networks without a person's yes.
- A copy that cannot reach the lodge never runs.
- With the lodge on its own encrypted storage, the engine refuses to call the build safe.

## Open questions

- What happens to a stolen copy that is started inside the approved network, beside the original. Dell's guide has a chapter on copies that was not read.
- Whether machines that already run notice when the lodge is away. Probably not, since they have their key.
- Dell now lists it mostly with PowerFlex. Whether it is sold alone was not found.
