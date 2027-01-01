# Connectrix MP-7850B: answers "may I send" on this side of the ocean, so a far write takes one journey and not two

- **Twin:** [`DellConnectrixMP7850B/`](../DellConnectrixMP7850B/README.md) · **Family:** network · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellConnectrixDCX7` is about who may talk to whom inside one building. `NvidiaReflex` also counts waiting, inside one computer. Here the wait is the distance itself.

## The idea

A server that writes to a storage array does it in two rounds. First it asks, and the array says it is ready. Then it sends the data, and the array says it is done. In one room nobody notices. Between two cities 1,000 km apart each round is about 10 milliseconds of light in glass, and every write pays twice. No faster line changes that. The MP-7850B stands at each end of the long line. The one on the near side answers the first question itself, takes the data and sends both across together. One journey is gone. The other stays, because the "done" at the end still has to come from the far array, or it would not be true.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Up to 24 Fibre Channel ports and 18 network ports, 64 Gb/s and 100 GbE, one rack unit | read from Dell, summarised ([Connectrix switches](https://www.dell.com/en-us/lp/dt/storage-connectrix-switches)) |
| Dell lists it as the successor of the MP-7840 | read from Dell, summarised ([support page](https://www.dell.com/support/product-details/en-us/product/connectrix-mp-7850b/overview)) |
| The maker of the switch calls the feature FastWrite: it "accelerates SCSI write processing" for copies over distance | read from Broadcom, summarised ([product brief](https://docs.broadcom.com/doc/7850-Extension-PB)). Broadcom sells the same switch as the Brocade 7850 |
| It works up to 250 ms there and back, and recovers data that was on a line when the line went dead | read from the same brief |
| FastWrite "removes one of the two round-trips on a write-request" | read in a paper by a storage engineer on Dell's learning site, 2008, summarised ([paper](https://learning.dell.com/content/dam/dell-emc/documents/en-us/KS2008_Holbrook-fibre_channel_fcip_holbrook.pdf)) |
| The same paper warns that it can get in the way of Dell's own copying software, SRDF, "slowing throughput considerably" | read from the same paper |
| SRDF in its synchronous mode saves the same journey by itself beyond 12 km | read in one old answer on Dell's forum, summarised ([forum](https://www.dell.com/community/en/conversations/vplex/single-roundtrip-for-remote-transfers/647f2991f4ccf8a8dee4f37d)) |
| Light takes about 5 microseconds for a kilometre of glass fibre | from memory, and general physics |
| 1,000 km of fibre, 0.5 ms for the array to store the write | illustrative |

**Added up:** 1,000 km there and back is 2,000 km, 10 ms. Two journeys and the array are 10 + 10 + 0.5 = 20.5 ms. One journey and the array are 10.5. A program that waits for each write before the next does 48 a second in the first case and 95 in the second.

## The picture

Dell's support page has one picture of the switch. Its address was not given by the tool used, so take it from the page. Pair the Fibre Channel ports, the network ports and the two fast ports for the long line. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Left: the server and its array. Then **the near switch with a small desk where questions are answered**, a long line drawn to scale with **two circuits in it**, the far switch and the far array. Over the line a clock. A write is a dot that travels, and an answer is a ring that travels back. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `distance`. **Ledger:** milliseconds of one write: the journey to ask, the journey with the data, the array, not spent. The total is 20.5 on every step, which is what the write takes with no help.

| Step | What happens | Asking / data / array / not spent (ms) |
|---|---|---|
| 1 | Two cities, a plain line. The server asks, waits, sends, waits | 10 / 10 / 0.5 / 0 |
| 2 | The switches are put at both ends. The question is answered on the near side | 0 / 10 / 0.5 / 10 |
| 3 | One of the two circuits is cut in the middle of a write. What was on it is sent again over the other one, and the server sees no error | 0 / 10 / 0.5 / 10 |
| 4 | The far array is switched off. The near switch still says "ready", and the "done" never comes | 0 / 0 / 0 / 20.5 |
| 5 | An array that saves the journey by itself is connected. The switch has nothing left to save, and the feature belongs switched off for it | 0 / 10 / 0.5 / 10 |

Step 2 makes the claim. Step 4 shows what is not promised: a "ready" from the near side says nothing about the far one, and only the "done" counts. In that step the last column is no saving, because nothing was written, and the page says so. The 10 ms that stay are the cost of the distance.

## Components, builds and tour

- **Categories:** the near and the far switch, circuits and trunks, FastWrite, the same trick for tape, compression, encryption, copying at once or a little later, distance, arrays that need none of it.
- **Builds:** A bank that keeps tape copies 1,000 km away, where nothing in the tape software shortens the wait. A pair of PowerMax arrays 60 km apart, which save the journey themselves and need the switch only for the line.
- **Signature step:** `the-question-stays-home`
- **Question:** A line of 1,000 km is made ten times faster. How long does one small write take? A: a tenth. B: half. C: about the same. Answer: C.

## Tests that only this twin has

- The four figures add to 20.5 ms on every step.
- The journey time comes from the distance and the speed of light in glass, and the speed of the line does not change it.
- No write is ever counted as done before the far array has said so. The test looks at step 4.
- Cutting one circuit loses no write.

## Open questions

- How the arrays Dell sells today behave. The two sources for that are from 2008 and a forum. If every current Dell array saves the journey itself, the idea holds only for tape and for arrays from others, and the spec should be turned towards tape.
- Whether FastWrite may be used over several circuits at once. Older switches had limits here.
- Two bandwidth figures are given, 160 Gb/s in all by Dell and 100 over the long line by Broadcom. The twin uses neither.
