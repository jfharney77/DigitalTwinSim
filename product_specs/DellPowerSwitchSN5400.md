# PowerSwitch SN5400: keeps its cables full even with very small packets, where a switch of the same size runs out of breath

- **Twin:** [`DellPowerSwitchSN5400/`](../DellPowerSwitchSN5400/README.md) · **Family:** network · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerSwitchZ9432F` is about which optics the air allows. The spec for `DellPowerSwitchSN5610` has the same buffer and is about who may use it. No twin explains the second number on every data sheet, packets per second.

## The idea

A switch has two limits, and only one is on the box. The first is how much it carries, 25.6 terabits a second here. The second is how many packets it can look at. Every packet has to be read, looked up and sent on, and a small one is as much work as a large one. With large packets nobody meets the second limit. With small ones it comes first. Dell sells two switches that have the same 64 ports of 400 gigabits. One looks at 10.2 billion packets a second. The SN5400 looks at 33.3. The first needs packets of about 300 bytes to fill its cables. This one is content with 76. Whether that is worth anything depends on what you send.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| SN5400: 64 ports of 400 Gb/s, 25.6 Tb/s, 33.3 billion packets a second, 160 MB of buffer, 620 ns | read from Dell, summarised ([AI switches](https://www.dell.com/en-us/shop/storage-servers-and-networking-for-business/sf/ai-switches), stored copy of 2026-12-17) |
| Z9664F-ON: 64 ports of 400 Gb/s, 25.6 Tb/s, 10.2 billion packets a second, 114 MB, under 850 ns | read from the same table |
| The SN5610 has the same 33.3 billion for twice the capacity | read from the same table |
| About 670 W with passive cables | read from NVIDIA, summarised ([hardware manual](https://networking-docs.nvidia.com/sn5000hw/specifications)) |
| On the cable every packet takes 20 bytes more than its size, for the gap and the start signal, and the smallest has 64 | from memory, general Ethernet |
| Every port busy in both directions, all packets of one size | illustrative, and harder than any real day |

**Added up:** 25,600 Gb/s / 33.3 billion is 96 bytes on the cable, so packets of 76. With 10.2 billion it is 314, so 294. The smallest packets take 84 bytes: 33.3 x 84 x 8 = 22,378 Gb/s, or 87%. On the other switch it is 6,854, or 27%.

## The picture

- **Front:** [Dell's page](https://www.dell.com/en-us/shop/storage-servers-and-networking-for-business/sf/ai-switches), [the picture](https://i.dell.com/is/image/DellContent/content/dam/ss2/product-images/dell-enterprise-products/networking-products/powerswitch/sn5400/spi/server-power-switch-sn5400-black-front-bestof-500-ng.psd?fmt=png-alpha&wid=173&hei=100&align=0,0), named as the front and very small.

The address comes from Dell's page; the picture was not looked at. Pair the two rows of ports and the management ports, if the size allows it. Show it live from Dell (skill, step 8). Do not copy it.

## The map

The switch from above: ports in front, the chip in the middle, supplies and fans behind. The chip is drawn as **a gate with a counter that ticks once for each packet**, and the cables as **pipes that are filled by size**. A slider sets the size of the packets. Beside it, small, the same with the other counter. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `packets`. **Ledger:** Gb/s of the ports: carrying packets, empty. The total is 25,600 on every step.

| Step | What happens | Carrying / empty | Packets a second (billion) |
|---|---|---|---|
| 1 | Files are copied, 1,500 bytes to a packet. Either switch is full and hardly works | 25,600 / 0 | 2.1 |
| 2 | Short messages of 128 bytes. The SN5400 is still full | 25,600 / 0 | 21.6 |
| 3 | The same messages on the Z9664F-ON | 12,077 / 13,523 | 10.2 |
| 4 | The smallest packets there are, on the SN5400. Now it meets its limit too | 22,378 / 3,222 | 33.3 |
| 5 | The same on the Z9664F-ON | 6,854 / 18,746 | 10.2 |

Steps 2 and 3 make the claim. Step 1 is the cost, or rather the warning: whoever moves large files or trains models has bought a number that they will never see.

## Components, builds and tour

- **Categories:** capacity and packets a second, sizes of packets, what is lost between packets, the buffer, ports and how they are split, adaptive routing, power, the sister models.
- **Builds:** A trading firm or a telephone company, whose traffic is made of small packets. A storage network with packets of 9,000 bytes, for which the choice should fall on price, buffer and software.
- **Signature step:** `the-other-number`
- **Question:** Your traffic is backups in large packets. What does three times as many packets a second bring you? A: three times the speed. B: nothing. C: shorter cables. Answer: B.

## Tests that only this twin has

- Gb/s add to 25,600 on every step.
- The load is the smaller of the two limits, and the engine names which one it was.
- Above 294 bytes the two switches show the same ledger.
- The figures come from Dell's table and the 20 bytes. None is typed in.

## Open questions

- Whether both numbers are counted in the same way. One maker may count a packet once and the other when it comes and when it goes. Without an answer the comparison must not be published.
- How the SN5400 behaves with a mixture. Real traffic has many small packets and most bytes in large ones, and there the limit is far away.
- Whether adaptive routing changes the count.
