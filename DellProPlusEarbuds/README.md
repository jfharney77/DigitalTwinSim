# DellProPlusEarbuds

A twin of Dell's first earbuds, model EB525. Dell sold them at launch as the Dell Pro Plus Earbuds and now lists them as the **Dell Pro 5 Earbuds**; the User's Guide still uses the launch name. The directory keeps the name it was registered under.

The one idea: **one pair of ears, up to eight hosts, and only one of them is heard at a time.** The trace follows a working day. Five hosts are in the pairing list. Two connect, a laptop through the USB-C receiver and a phone over Bluetooth. Music plays from the phone, a Teams call rings on the laptop, and the call takes the audio while the phone is paused.

Family: client. Trace endpoint: `GET /api/day`. Tour signature step: `one-host-heard`.

## Start it

```bash
scripts/dev.sh DellProPlusEarbuds        # backend :8117, frontend :5290
```

## Invariants

Each is a test in `backend/tests/`. The counts are computed by the engine's state machine from a list of events, and the tests recompute them from the per-host list.

- **No state renders two hosts.** `hostsHeard` is 1 in every active state (media, switch, call, resume) and 0 elsewhere; `hostsHeardBeyondOne`, the hero counter, is 0 on every step.
- **The chain holds on every step:** heard ≤ 1, heard ≤ connected ≤ 2, connected ≤ paired ≤ 8. In every active state it reads heard ≤ 1 ≤ connected ≤ paired ≤ 8.
- **The pairing-list ledger closes:** heard + connected-not-heard + paired-not-linked = paired.
- **Paired, connected and heard are three different numbers on the same step** (5, 2, 1), and one paired host in the room never gets a link.
- **A host is heard only over a live link**, and the laptop's link exists only while the receiver is out of the case.
- **The switch:** the call host takes the audio, the media host is paused, the count stays 1, and the step's prose says the order is the twin's model.
- **Arbitration is a function** (`arbitrate`): it never returns more than one host, a call outranks media whoever was first, and between equals the host already heard keeps the audio. The table on the page is computed by it.
- **The uplink is open exactly while a call is answered.** The listening mode exists only while the earbuds are in the ears, and changing it moves no audio.
- **The heavy path on the map is one path** from the heard host to the speakers, through exactly one radio path.
- **No battery figure is in the trace**, and no codec figure.
- The shared trace, tour, leveling and viz invariants (`twinkit.testing`, `twinkit.viz`), a pinned digest of the default trace, and the tour question on the beat before the signature step.

## The battery planner

`backend/app/battery.py`, `GET /api/battery?media_h=&call_h=`, and the panel on the day page (`#battery`). Dell's 8 h playback and 5 h talk are one battery drained at two rates, both with ANC on, so a day uses `media_h/8 + call_h/5` of one earbud charge and an hour of calls costs 1.6 h of music. It is a separate sum: the trace and `GET /api/day` are unchanged.

The twin's assumptions, shown with the result: drain is linear; a spell in the case gives back at most Dell's quick charge (5 minutes for 1 h of playback, 1/8 of a charge) however long it lasts; the case has charge; idle time costs nothing. Dell's figures are "up to", so results are upper bounds, and a real cell is not linear near empty and ages. The panel repeats the sum in `frontend/src/batteryPlan.ts` so the sliders work on the static site; `backend/tests/test_battery.py` and `npm test` hold the two together.

## Why it cuts out

`backend/app/radio.py`, `GET /api/radio?motion=&buffer=&distance=&body=&looks=`, and the page at `#radio`. A dropout is a fade that outlasts the audio in the buffer, so a call (40 ms) breaks up nearer than music (200 ms). On the twin's estimated link budget and one radio channel, a call stays under one dropout in ten minutes to 8.3 m walking and 4.2 m turning the head; music reaches 26 m and 12 m. With four channels that fade separately the call reaches 31 m and 22 m. **Every input is an estimate**, and the page shows each one with what it can be compared with. The order of the results does not depend on the budget; the distances do.

The fade counts come from `tools/earbud_fade_tables.py`, which writes `radio_tables.py`, and `tools/earbud_fade_check.py` counts them a second way. The derivation, and where it differs from the catalog item, is in `spec_radio.md`. The sliders run in `frontend/src/radioPlan.ts`, held to Python by `frontend/test/radio_fixture.json`.

## What is sourced, what is the twin's, and what is not published

Read on 2026-12-05; `sources.json` marks each as opened. In detail: the User's Guide PDF (23 pages) was read in full, with the control and LED tables on pages 6 to 8 and 10 read as page images and the figures on pages 4 and 5 not viewed; of the Dell Audio app guide only the sections on earbuds and the EB525 were read; the product page was read in full as text, including the tech specs and footnote tooltips.

**Sourced from Dell** (product page and User's Guide, Rev. A01):

- Up to 8 paired devices and 2 simultaneous connections; Bluetooth 5.3; Multipoint.
- The Dell Wireless Audio Receiver (HR024), USB-C, shown as a part of the case; opening the lid pairs the earbuds with it; its LED turns blue when connected; it is the recommended mode on a computer, and the mute button does not sync with the system over Bluetooth. Range 30 m.
- The pinch controls: single pinch answers, double pinch ends, a two-second hold cycles ANC on, off and transparency, a double pinch on both earbuds is multi-device toggling.
- Microsoft Teams Open Office and Zoom certification, with Dell's footnote; Adaptive ANC and Enhanced transparency; an AI-powered microphone that filters background noise; IP54; ear tips XS to L.
- Dell Display and Peripheral Manager (Windows), the Dell Audio app, and the Dell Device Management Console.
- Battery, shown in the catalog, the map's stats and the planner: up to 8 h playback and 5 h talk for the earbuds alone, both with ANC on; 5 minutes in the case for 1 h of playback. Dell's datasheet, read on 2026-12-12 from a reseller's copy, gives the same and under 2 h to a full charge. With the case Dell's two documents differ (32 h and 15 h in the guide, 33 h and 16.5 h on the product page), and the catalog says so.

**The twin's own model, labelled as such wherever it appears:**

- Which of two connected hosts is heard. Dell publishes no arbitration order. The twin's rule: a call outranks media; between equals the incumbent keeps the audio; paused media resumes when the call ends.
- That one host is rendered at a time and two are never mixed.
- That the receiver's link counts as one of the two simultaneous connections.
- Every figure on the radio page: transmit power, weakest usable signal, path-loss exponent, body loss, buffer lengths, speeds, and how many channels fade separately.
- The hosts (laptop, phone, desk PC, two at home), the day, and every time on the clock are illustrative.

**Not published on any page read, and not stated by the twin:** audio codecs, microphone count, ANC attenuation, battery life with ANC off, the receiver's radio, what happens on a ninth pairing, what the multi-device toggling gesture does in detail, transmit power, receiver sensitivity, latency or buffer length, and launch date.

**Could not be read:** Dell's launch blog post now redirects to the blog index, and the datasheet PDF returned 403. The spec's claim from the blog that the noise model was trained on more than 500 million noise samples is therefore left out, as is the word "pre-paired".

## What the model does not capture

No battery or radio figure in the trace. The radio page models fading only: no walls, no interference, no packet errors and no direct path. No codec or audio quality, no switching time, no in-ear detection, and no fleet. The spec's phase list `active, switch, active` is spelled `media, switch, call, resume`, because a trace may not visit a phase twice.

## Photographs

None. No photograph of the product is licensed for this repository, so the map is a block diagram and the tour carries no photo.
