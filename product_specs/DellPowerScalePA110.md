# PowerScale PA110: joins a storage cluster without bringing a single drive, and helps only with what has been asked for before

- **Twin:** [`DellPowerScalePA110/`](../DellPowerScalePA110/README.md) · **Family:** storage · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerScale` grows by adding nodes that bring room and speed together. The spec for `DellPowerScaleA3100` is about nodes full of slow drives. This node brings speed alone, and the ledger shows for which requests.

## The idea

A storage cluster is a row of boxes, and each box has drives and a processor. When it gets slow, the usual cure is another box, and you pay for drives that you didn't need. This box has none for your files. It takes requests at the front, fetches the data from its neighbours, and keeps what it fetched in memory in case somebody wants it again. If two hundred people open the same drawings every morning, most of them are served without a drive moving. If everybody wants something different, the box is one more pair of hands in front of the same drives, and the drives are where the queue is.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The PA110 is one rack unit high and follows the P100 and B100. It is "designed to tackle CPU bottlenecks" and is added one at a time | read from Dell, summarised ([blog of April 2025](https://www.dell.com/en-us/blog/futureproof-your-data-center-with-powerscale-innovations/)) |
| Its processor, memory and ports | not found. Everything below is known for the P100 |
| P100: 20 cores, 384 or 768 GB of memory, no drives but the ones it starts from | read from Dell, summarised ([InfoHub](https://www.dell.com/en-us/infohub/articles/dell-powerscale-accelerator-nodes-overview-and-general-best-practices-1)) |
| All data comes from the other nodes, so everything kept in memory is a copy of theirs. The oldest unused goes first | read from the same page |
| It helps with reads that repeat, with one long stream, and with more ports at the front. It brings "no significant gains" for many people reading different things or writing at once | read from the same page |
| It helps only those who are connected to this node | read from the same page |
| In Dell's own test, four F900 and one P100 read a stream about 13% faster | read from the same page |
| A cluster can have up to 252 nodes | read from Dell, summarised ([spec sheet](https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/h18936-ss-powerscale-accelerator-nodes.pdf)) |
| 1,000 requests a second, four nodes whose drives manage 150 each and whose processors manage 150 each. The PA110 can answer 500 a second from its memory. In the morning half of the requests repeat | illustrative |

**Added up:** four nodes manage 4 x 150 = 600 requests a second, from drives and memory together. With five full nodes it is 750. In the morning 500 of the 1,000 requests are for files that somebody has already opened, and the other 500 need drives, which is less than the 600 they manage.

## The picture

Dell's [support page](https://www.dell.com/support/product-details/en-bf/product/powerscale-pa110/resources/articles) shows [a picture named "PA110"](https://i.dell.com/is/image/DellContent/content/dam/images/products/storage/powerscale/dell-powerscale-f910-0000ff.psd?fmt=png-alpha&wid=4552&hei=831), whose file name says F910.

The address comes from Dell's page; the picture was not looked at, and it may show the wrong node. Settle that before pairing anything. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Four boxes in a row, each with a processor above and a stack of drives below. **At the end stands a fifth with a processor, a wide shelf of memory and nothing underneath but air.** People come from the front. **Those who ask for something that lies on the shelf get it over the counter, and behind everybody else a runner goes to the drives of the other four.** A gauge for the room in the cluster doesn't move when the fifth box arrives. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `serve`. **Ledger:** 1,000 requests in one second: answered from memory, answered from drives, waiting. The total is 1,000 on every step.

| Step | What happens | Memory / drives / waiting |
|---|---|---|
| 1 | Four nodes at eight in the morning. The processors are full, the drives are not | 100 / 500 / 400 |
| 2 | The PA110 has just joined, and its shelf is empty | 100 / 600 / 300 |
| 3 | An hour later. What everybody opens lies on the shelf | 500 / 500 / 0 |
| 4 | At night a thousand new films are checked, each one once | 0 / 600 / 400 |
| 5 | A fifth full node is added for the night. It brings drives, and room that nobody asked for | 0 / 750 / 250 |

Step 3 makes the claim, and the cluster has as much room as before. Step 4 is the other side: with the same node in place, nothing is gained, because no request comes twice.

## Components, builds and tour

- **Categories:** nodes with drives, node without, processor, memory shelf, network at the front, network behind, repeated requests, room.
- **Builds:** A design office where everybody opens the same model in the morning. An archive of measurements in which each file is read once, for which this is the wrong box.
- **Signature step:** `nothing-underneath`
- **Question:** A cluster is slow, and every request is for a file that nobody has read before. What helps? A: a node with a lot of memory and no drives. B: more nodes with drives. C: more memory in the clients. Answer: B.

## Tests that only this twin has

- The three figures add to 1,000 on every step.
- The cluster's room is the same before and after the PA110 joins.
- Requests that come for the first time are never answered from memory.
- Drives never answer more than 150 requests a second for each node that has some.

## Open questions

- The PA110's own data: cores, memory, ports, and whether it also takes over the tape backup of the B100.
- Is the advice in the InfoHub page, written for the P100, still right for the PA110?
- Dell's Australian PowerScale page lists six models and not this one. Is it still sold?
