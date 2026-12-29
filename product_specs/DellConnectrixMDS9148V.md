# Connectrix MDS-9148V: reads the envelope of every request that passes, and can say whose fault the waiting is without asking anyone

- **Twin:** `DellConnectrixMDS9148V` · **Family:** network · **Status:** proposed
- **Nearest twin:** `DellConnectrixDCX7` decides who may talk to whom, and shows what a slow listener does to others. The spec for `DellStorageResourceManager` compares what both ends have written down. This switch stands in the middle and holds a watch.

## The idea

The database is slow, and there is a meeting. The storage people show a report in which every request is answered in half a millisecond. The server people show one in which the same requests take five. Both reports are right, and neither end can see where the rest of the time goes. The switch between them passes on every request and every answer, and on each there is an envelope that says what it belongs to. This switch notes the time when a request comes by and the time when its answer does, for all of them, without a program on the server or on the storage. It doesn't look at the letter inside. What it never sees is a request that hasn't left the server yet, and that gap is an answer as well.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 48 ports in one rack unit, 8 to 64 gigabits each | read from Dell, summarised ([spec sheet](https://www.delltechnologies.com/asset/en-id/products/storage/technical-support/h19458-connectrix-mds-64g-switch-spec-sheet.pdf)) |
| The port chip takes the information from the traffic at full speed, and a processor of its own calculates the times | read from the same sheet |
| The switch looks at the headers directly, "without external taps or appliances" | read from Cisco, who makes it, summarised ([data sheet](https://www.cisco.com/c/en/us/products/collateral/storage-networking/mds-9100-series-multilayer-fabric-switches/mds-9148v-fibre-channel-switch-ds.html)) |
| For each pair of server and volume it knows how long a request took, how long the storage needed for the first answer, and how long the server needed to send its data. Contents are not looked at | read from Cisco, summarised ([overview](https://www.cisco.com/c/en/us/products/collateral/storage-networking/mds-9700-series-multilayer-directors/solution-overview-c22-740197.html)) |
| Single virtual machines appear only when the server's card writes their number on every frame | read from Cisco's data sheet |
| The function needs the Premier subscription for 1, 3 or 5 years. The cheaper one doesn't have it | read from Dell's sheet |
| Time spent inside the server, before the card, can't be seen from here | inferred. The switch isn't there |
| All microseconds | illustrative |

**Added up:** the program measures 5,000 microseconds. The switch sees 600 until the storage begins to answer and 400 until the answer is complete, 1,000 in all. So 5,000 minus 1,000 leaves 4,000 that were over before the request came past.

## The picture

- **Front:** [Dell's support page](https://www.dell.com/support/product-details/en-us/product/connectrix-mds-9148v/drivers), [the picture](https://i.dell.com/sites/csimages/eSupport_Imagery/all/mds9148v.png).

The address comes from Dell's page; the picture was not looked at. Pair the 48 ports and the socket through which the figures leave. Show it live from Dell (skill, step 8). Do not copy it.

## The map

A road from a server at the left to a storage array at the right. Halfway a gatehouse, and **in its window a clerk with a stopwatch who reads envelopes and lets the letters pass unopened**. Over the road a ruler of 5,000 microseconds in three colours. **The first piece lies inside the server's walls, where the clerk can't see, and is found by subtracting.** At both ends stand people who hold up their own reports. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `measure`. **Ledger:** the 5,000 microseconds of one slow request: in the storage, on the way, in the server, not yet known. The total is 5,000 on every step.

| Step | What happens | Storage / way / server / unknown |
|---|---|---|
| 1 | The database complains. All that is known is the sum | 0 / 0 / 0 / 5,000 |
| 2 | The switch has seen the request and the first answer | 600 / 0 / 0 / 4,400 |
| 3 | It has seen the end as well. The rest never passed here, so it was in the server, where requests stand in a queue of their own | 600 / 400 / 4,000 / 0 |
| 4 | A week later the same complaint, and the opposite finding | 4,600 / 300 / 100 / 0 |
| 5 | The next one comes from a server with forty virtual machines and an older card. The times are found and the name isn't | 4,600 / 300 / 100 / 0 |

Step 3 makes the claim: nobody was asked, and the meeting is over. Step 5 is the limit. The envelope carries the server's name, and which of the forty wrote it isn't on it.

## Components, builds and tour

- **Categories:** ports, port chip, clerk, envelopes, server queue, storage, way, subscription, screen for the figures.
- **Builds:** A bank whose server and storage teams sit in two buildings. A firm with three servers, where somebody can simply go and look.
- **Signature step:** `found-by-subtracting`
- **Question:** A program waits 5 milliseconds and the switch saw the request for one. Where were the other four? A: in the storage. B: in the switch. C: in the server. Answer: C.

## Tests that only this twin has

- The four figures add to 5,000 on every step.
- Nothing is put down to the server before the end of the request has been seen.
- No step shows the contents of a request.
- Without the number on the frame, no step names a virtual machine.

## Open questions

- Does it watch every request at 64 gigabits on all 48 ports, or a selection?
- What does Dell charge for the subscription, and what does the switch still show when it runs out?
- Which cards in Dell's servers write the number of the virtual machine?
