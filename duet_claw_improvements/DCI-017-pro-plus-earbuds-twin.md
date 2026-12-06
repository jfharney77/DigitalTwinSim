# DCI-017 Dell Pro Plus Earbuds (EB525) twin: one pair of ears, eight hosts

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** L
- **Added:** 2026-12-04

## Summary

Add `DellProPlusEarbuds/`, a twin of Dell's first earbuds, the Dell Pro Plus
Earbuds (EB525). Its one idea: **one pair of ears, up to eight hosts, and only
one of them can be heard at a time.** The trace follows a working day in which
a laptop, a phone and a desk PC all want the earbuds, and shows which path the
audio takes (the USB-C receiver or Bluetooth), which host holds the call, and
what the earbuds switch when a call arrives on a host that is not playing.

## Motivation

The repo models docks, monitors, thin clients and every class of PC, but no
audio device and no wireless peripheral that is shared between hosts. The
EB525 is a clean teaching object for two things no twin shows:

- **Multipoint arbitration.** Dell states multi-host pairing for up to eight
  devices. Pairing many hosts is not the same as hearing many: the twin makes
  the "connected, paired, active" distinction visible.
- **Two radio paths.** The Dell Wireless USB-C Audio Receiver gives a
  dedicated link from a laptop, while Bluetooth 5.3 serves the phone. The twin
  shows why IT departments certify the receiver path for calls.

It also fills a family gap: `DellThunderboltDock/` and `DellUltraSharp52/`
cover the desk's wired hub; nothing covers what reaches the user's head.

## Current state

- No component, catalog entry or copy on `main` or `add-ai-factory-twins`
  mentions earbuds or the EB525 (searched for "earbud", "EB525", "EP525";
  "headset" appears only as the name of a 3.5 mm jack in `DellPro14Premium`,
  `DellPro5Micro` and `DellThinClient`).
- Closest patterns to copy: `DellThunderboltDock/` (a single plug-in traced as
  a handshake ladder, hero counter `cablesToHost`), `DellUltraSharp52/` (KVM
  switching between several computers, hero counters that exist to be 0),
  `DellThinClient/` (fleet management copy).
- Repo conventions for a new twin: pure-engine FastAPI `backend/`, React/Vite
  `frontend/` in the Dell clean-design skin via `packages/twin-ui`, `scripts/`,
  free ports from `ports.json`, an entry in `components.json`, `sources.json`
  with every fact's source, and `scripts/gen_docs.py`.

## Facts from Dell's pages (checked 2026-12-04)

From Dell's blog post "Meet Dell's First Earbuds: Advanced Audio for
Effortless Collaboration" (dell.com, read in full; the post carries no date):

- Name: Dell Pro Plus Earbuds (EB525), "the latest addition to Dell's
  AI-based audio portfolio".
- "the world's first earbuds to earn Microsoft Teams Open Office
  Certification" (footnote: Dell internal analysis, July 2025); certified for
  Microsoft Teams and Zoom.
- Adaptive Active Noise Cancellation with an Enhanced Transparency Mode.
- AI noise-cancelling microphone using a deep neural network trained on more
  than 500 million noise samples.
- Bluetooth 5.3 and multi-host pairing for up to eight devices; a "Dell Pair"
  feature for setup.
- The Dell Wireless USB-C Audio Receiver fits inside the earbud case.
- IP54 dust and water resistance; four ear-tip sizes (XS, S, M, L); touch
  controls; EQ in the Dell Audio Mobile App.
- Firmware updates through Dell Display and Peripheral Manager (DDPM), with a
  dashboard for fleet configuration.

From dell.com's accessories listing (read 2026-12-04): on sale, listed as
"Dell Pro 5 Earbuds - EB525" at US$168.99 (estimated value $179.99) and
CAD $224.99. **The listing name differs from the blog's "Pro Plus"**; settle
the current name from the product page before naming the directory.

**Not found on any page read, and not to be invented:** battery life (earbuds,
case, ANC on or off), charging time, case connector and wireless charging,
codecs, microphone count, weight and launch date. Read the EB525 spec sheet or
user guide on dell.com before building anything that depends on them. Until
then the twin models no battery at all.

Sources:
- https://www.dell.com/en-us/blog/meet-dell-s-first-earbuds-advanced-audio-for-effortless-collaboration/
- https://www.dell.com/en-us/shop/dell-pro-plus-earbuds-eb525/apd/520-bbnf/
- https://www.dell.com/en-ca/shop/dell-pro-plus-earbuds-eb525/apd/520-bbnf/audio

## Proposed design

**Trace (pure engine, `simulate(day) -> list[SimState]`).** Phases:
`case-closed → paired → connected → active → switch → active → docked`.

1. Case opens; the earbuds advertise; the laptop with the receiver connects
   over the receiver link, the phone and a desk PC over Bluetooth.
2. `paired` counts hosts in the pairing list (up to the stated eight);
   `connected` counts hosts with a live link; `active` is the one host whose
   audio is rendered. Invariant: `active ≤ 1 ≤ connected ≤ paired ≤ 8`.
3. Music plays from the phone; a Teams call rings on the laptop; the earbuds
   pause the phone stream and route the call. The switch beat names which host
   won and why (an incoming call outranks media, an arbitration rule the twin
   states as its own model, since Dell does not publish the policy).
4. ANC and Transparency are a mode on the `active` state; the AI microphone is
   drawn as a stage on the uplink path only.
5. Earbuds return to the case; the receiver goes back into the case with them.

**Hero counter:** `hostsHeard`, which exists to be 1, beside `hostsPaired`
(up to 8). The test derives the 1 from the trace: no state renders two hosts.

**Anatomy:** earbud, case, USB-C receiver, the two radio paths, the uplink
noise model, DDPM. Regions drawn as a stylized mental model, credited photo
only if a licence allows (the repo's credit-required rule).

**Catalog page:** certifications, ear tips, ANC modes, management (DDPM), and
an explicit "not published" row for battery and codec figures.

**Use cases:** an open-plan office worker on calls (the Open Office
certification), a hybrid worker moving between phone and laptop, an IT admin
pushing firmware through DDPM.

## Implementation steps

1. Read the EB525 spec sheet or user guide on dell.com; settle the product
   name and fill `sources.json`. Leave out anything not published.
2. Scaffold from `DellThunderboltDock/` (closest trace shape): `models.py`,
   `engine.py`, `anatomy.py`, `catalog.py`, `usecases.py`, `leveling.py`,
   `tour.py`, `main.py`.
3. Tests: `assert_trace_invariants`, `assert_deterministic`,
   `assert_engine_is_pure` from `twinkit.testing`, plus the host-count chain
   and "exactly one host heard in every active state".
4. Frontend: `EarbudView` (the two radio paths and hosts as a small star
   diagram), anatomy, catalog, use-case pages, tour.
5. Register ports, components, generated docs; add the browser smoke route.

## Acceptance criteria

- Every number in the twin traces to a Dell source in `sources.json`, and no
  battery or codec figure appears until a Dell document gives it.
- `hostsHeard` is 1 in every active state and 0 elsewhere; `hostsPaired`
  never exceeds 8.
- The switch beat shows the call taking the audio and the media host paused,
  and says the arbitration order is the twin's model.
- Root `pytest`, the generators' `--check` modes and the frontend build pass.

## Effort estimate with reasoning

L (1 to 2 days). A full twin in the repo's pattern is about a day of
scaffolding and tests; the trace is simple, but the copy has to keep Dell's
stated facts apart from the twin's own arbitration model, and the missing
specifications need a document read first.

## Risks

- Dell's published detail is thin; a twin built on the blog alone risks
  filling gaps with guesses. Mitigation: model only multipoint and the radio
  paths until the spec sheet is read.
- The product name differs between the blog and the store listing.
- Frontend work touches `packages/twin-ui` consumers; start after the
  in-flight Visual set (CLAUDE.md) lands, and register ports from
  `ports.json` to avoid the known collisions.

## Status history

- 2026-12-04: Proposed. Confirmed on dell.com the same day.
- 2026-12-04 20:00 ET check: still Proposed. The Visual set landed on `add-ai-factory-twins` (`aef1dbd`, merged at `41255e5`) without building this item, so any wait on it is lifted.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `DellProPlusEarbuds/`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: Audio hand-over order is the twin's model. One marketing claim left out (source gone).
