# DellSafeBIOS — off-host firmware verification digital twin

A narrative twin of **Dell SafeBIOS**, the BIOS and firmware protections on
Dell commercial PCs (part of Dell Trusted Workspace), and in particular of the
**off-host BIOS verification** performed with the **Dell Trusted Device**
application.

## The one idea

**The firmware cannot vouch for itself.** Code that has been altered can alter
what it reports, so a health report produced by the firmware proves nothing
about the firmware. SafeBIOS therefore keeps two things off the machine: the
*reference* (known-good measurements, held in Dell's cloud) and the *decision*
(the comparison, run in Dell's cloud). The device supplies a measurement and
waits for a verdict.

The trace runs a clean check, alters the modelled firmware, shows the
machine's own report still reading healthy next to a stale pass, runs the next
scheduled check (which fails off the device), captures the altered image for
forensics, and tells the fleet console.

Hero counter: **`verdictsDecidedOnHost`, which exists to be 0.** It is derived
from where each verdict was decided, and a test checks the engine's idea of
"on the device" against the map's geometry.

This is the repo's second adversarial twin, after `DellCyberDetect/`. Its
central invariant holds because something is being fooled, so the test asserts
both halves: tampering demonstrably present **and** the local self-report
green.

### Where the research changed the brief

- **The measurement is taken on the host.** The suggested framing was "the
  verdict comes from outside the thing being judged". That holds for the
  reference and the comparison. It does not hold for the measurement, which is
  taken by an agent running in Windows on the device, above the firmware it
  reads. Dell does not publish how the agent reads the image. The twin says
  this in the overview, the agent's description, the trace and the tour, and a
  test pins it.
- **There is no Dell feature called a local self-report.** The "self-report"
  in the trace is the twin's stand-in for everything the machine says about
  its own firmware (on-device checks, status, a normal boot). The attack that
  patches it is illustrative.
- **Detection is on a schedule.** Dell's default is one BIOS verification
  every 24 hours, so the honest longest stage is the wait between the
  alteration and the next check, not the check itself. The trace uses the
  documented interval as the worst case; whether a given version also checks
  at each startup was not confirmed.
- **No connection, no verdict.** Dell documents a network error (code 13) and
  no image capture when its cloud cannot be reached. The comparison function
  models that, and a test asserts offline is never a pass.

## Run

```
./DellSafeBIOS/scripts/start_all.sh     # backend :8087, frontend :5260
./DellSafeBIOS/scripts/stop_all.sh
```

- Backend tests: `cd DellSafeBIOS/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend build: `cd DellSafeBIOS/frontend && npm run build`
- Vite proxies `/api` to `http://localhost:8087`. The trace endpoint is
  `GET /api/verify`, returning `VerifyResponse`. Pages: `/` (verification
  trace), `#anatomy`, `#components`, `#usecases`, `#tour` and
  `#tour/<stepId>`; `#phase=<name>` and `#step=N` deep links.

```
backend/   app/{models,anatomy,engine,challenge,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{TrustView,ChallengePanel,AnatomyPage,CatalogPage,UseCasePage,VerifyControls,VerifyCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

## The model

`engine.py` is pure (AST-checked) and computes its numbers:

- The BIOS image is five named blocks, 544 bytes in all. `measure()` is a real
  SHA-512 over them (`hashlib` is arithmetic, not IO).
- `REFERENCE` is the measurement of the released image.
- `off_host_check(measured, reference, online)` is the only function that
  returns a verdict.
- `self_report(image)` runs the image's own status block: untouched, it tells
  the truth; patched, it says healthy.
- `differing_bytes(image)` is ground truth.

Phase order: `idle → measure → send → compare → verdict → tamper → selfreport
→ remeasure → mismatch → capture → notify` (11 steps).

## Invariants (`backend/tests/`)

Engine (`test_engine.py`):

- **No verdict is ever decided on the host**: `verdictsDecidedOnHost == 0` on
  every step; every verdict's decider is `verifier`; `DEVICE_SIDE` equals the
  regions the map draws left of the device's edge; the counter is shown to
  catch a verdict decided by `self-check` or the agent.
- **The adversarial invariant, both halves**: on the `selfreport` step, and on
  every step from the alteration to detection, `tamperedBytes > 0` **and**
  `localSelfReport == "healthy"` **and** the verdict on record is a stale pass.
- **A patched reporter says healthy whatever is true**: an implant alone makes
  the honest status block report unhealthy; the modelled attack patches the
  block too, and its report is indistinguishable from the clean image's.
- **The self-report never changes; only the off-host verdict does.**
- **Every verdict is the comparison recomputed**: the measurement is a real
  SHA-512, one changed byte flips the verdict, and the verdict agrees with
  ground truth at the moment it is issued.
- **No connection is no verdict, never a pass** (code 13).
- **A measurement crosses the edge before every verdict.**
- **The reference lights only to compare**, always with the verifier and never
  beside a device region other than the result record.
- **The self-check never feeds the record or the console.**
- **Capture and alert follow the failed verdict and nothing else**, evidence
  first; the clean check alerts nobody.
- **Detection is not repair**: the firmware is still altered at the end.
- **The blind window is the unique longest stage** (`cycleCost`), and the
  longest in illustrative minutes.
- **Detection waits for the schedule and is bounded by it**: the second check
  runs 24 h after the first; the alteration goes unseen for a nonzero time not
  exceeding the interval.

Map (`test_anatomy.py`):

- The reference, the verifier and the console are strictly right of the
  device's edge; every device region strictly left.
- Nothing crosses except through the edge (it spans the full height and is
  the only region in the gap).
- The firmware sits below the operating-system layer.
- The self-check is in the same row as the image it judges; the off-host
  comparison shares no horizontal extent with it.
- The image is the biggest thing on the device.
- One region of each kind; the off-host column reads reference, verdict,
  console.

Tour (`test_tour.py`): shared invariants via
`twinkit.testing.assert_tour_invariants`; signature step
**`verdict-from-outside`** pins the trace step "The comparison fails, off the
device" (fail, self-report healthy, tampering present, decided by the
verifier) and frames both sides of the edge; the longest stage has a beat; the
measuring beat says at every level that the measurement is taken on the
device.

## The blind window (DCI-155)

The trace treats the 24-hour schedule as its worst case. `backend/app/window.py`
gives the whole distribution of the **blind window**, the time from the
alteration to the first verdict that sees it, and `POST /api/window`
(`intervalH`, `bootsPerDay`, `offlineShare`) serves it to the Blind window
panel beside the counters; `GET /api/window` serves the worked table.

Model: the alteration lands at a uniform point of the interval T; boots are
random (Poisson) and each is followed 15 minutes later by a check; every
check independently fails offline with probability q and is not retried
early. The survival function has a closed form, so the mean and percentiles
are exact; `simulate_window` (seeded, its own splitmix64 generator so the
module stays pure) is the cross-check.

| Interval | Boots | Offline q | Mean h | p95 h |
|---|---|---|---|---|
| 24 | none | 0 | 12.0 | 22.8 |
| 24 | daily | 0 | 8.92 | 21.1 |
| 24 | weekly | 0 | 11.5 | 22.6 |
| 24 | none | 0.3 | 22.3 | 63.2 |
| 24 | daily | 0.3 | 14.1 | 40.0 |
| 12 | none | 0.3 | 11.1 | 31.6 |
| 8 | none | 0.3 | 7.43 | 21.1 |
| 4 | none | 0.3 | 3.71 | 10.5 |

`interval_for(8, q=0.3)` gives 8 h at three checks a device a day.

What the pages read on 2026-12-10 say, and what the panel labels:

- **Interval:** 24 hours by default (Trusted Device guide, BIOS verification
  page). Allowed values were not found; other intervals are what-ifs.
- **Boot check:** "A security assessment will run fifteen minutes after
  Windows startup" (KB 000225839). That it includes BIOS verification is the
  twin's reading of the same article's no-network log ("BIOS Verification :
  13"). Labelled an inference.
- **Offline:** code 13, Network Connectivity Error (KB 000225839, KB 000130811).
- **Retry after code 13:** not documented. `mean_with_retry` (T/2 + q·d) is a
  design option, named as such.

`GET /api/verify?scenario=offline-laptop` (`#scenario=offline-laptop` in the
UI; `GET /api/scenarios` lists the ids) plays one missed check: the scheduled
check finds the laptop offline (new phase `offline`, code 13, no verdict, the
stale pass stands), and the next check a day later fails the image. The
alteration goes unseen 41.6 hours instead of 17.6. The default trace's answer
is unchanged: the response's `scenario` key is omitted when unset.

## The hash, drawn (DCI-336)

On the verification page the map draws the hash it talks about. The BIOS
image shows its five blocks as strips, one tick per byte, altered bytes in
the warning colour. The agent holds the measured SHA-512 digest and Dell's
store the reference, each as 128 cells (8 rows of 16, shaded by the hex
value); cells that differ are outlined, and a dashed line joins the two at
`compare` and `mismatch`. The line under the map states the counts. The tour
keeps the bare map.

| Image | Bytes changed | Hex characters differing (of 128) | Bits differing (of 512) |
|---|---|---|---|
| released | 0 | 0 | 0 |
| altered (implant and reporter patch) | 54 (9.9%) | 122 | 260 (50.8%) |
| one byte of `dxe-core` inverted | 1 | 118 | 254 |
| reporter patch only | 6 | 125 | 270 |

These are exact for the twin's illustrative 544 bytes, recomputed with
`hashlib` in `backend/tests/test_evidence.py`; a fair hash expects 120
characters and 256 bits. At `tamper` and `selfreport` the measured digest
still matches: it is the last one taken, before the change.

`GET /api/evidence` (`?scenario=offline-laptop`, 404 for an unknown id)
serves one row per trace step from `backend/app/evidence.py` (pure), which
derives each row from the step's own fields. The trace is unchanged and still
carries only the 12-character digests. Layout and wording are in
`frontend/src/digestGlyphs.ts` (`npm test`).

## What the twin cannot confirm (TI-089)

`off_host_check` compares strings, so any sender of the right value passes.
The measurement is taken on the host, so deciding off the host does not by
itself show that the number judged was just read from the chip.
`backend/app/challenge.py` compares three generic designs against an assumed
attacker with administrator rights who has altered the 54 bytes and can answer
in the agent's place. `GET /api/challenge` (`?challenge=none|nonce|rooted`,
404 otherwise) serves it; the panel under the map (`#challenge`) shows it and
can ring the assumed reach on the map.

| Design | Replayed saved value | Retained clean image | False passes |
|---|---|---|---|
| No challenge | pass | (sends the same value) | 1 |
| Fresh nonce | fail | pass | 1 |
| Measured and signed below the OS | fail | fail | 0 |

This is a threat model. No exploit is known or claimed, and no row is claimed
to be how SafeBIOS works. There is **no `lying-agent` trace scenario**: Dell
documents some protection around the result, so the idea is kept as a design
comparison and the two traces are unchanged.

What was read on 2026-12-12:

- Read: Dell's support article 000130811 lists return code 2, "The
  verification result is tampered." It does not say what is checked.
- Search excerpt only (page returned 404): the v5.5 administrator guide gives
  the BIOS Verification command line `-noncestring` and `-noncefile` options.
  How the nonce is used is not stated.
  `https://www.dell.com/support/manuals/en-us/trusted-device/trusted_device/run-the-bios-verification-agent?guid=guid-f748e448-123c-4812-b1a7-9a9366ed0225&lang=en-us`
- Read (locally extracted text): the April 2024 BIOS security white paper,
  `https://media.bitpipe.com/io_33x/io_331787/item_2920129/dell-trusted-device-below-the-os-whitepaper.pdf`,
  describes an OS-resident application and off-host references; no mention of a
  nonce or replay was found in it.
- Not found: whether the measurement is bound to the nonce, what signs it, and
  whether the agent is protected against an administrator.

## Sourced, illustrative, unpublished

**Sourced from Dell** (URLs in `anatomy.py` `sources`):

- SafeBIOS is included with Dell commercial PCs; the Trusted Device
  application is a free download. On-device features: UEFI Secure Boot,
  cryptographically verified boot, authenticated updates, BIOS passwords, TCG
  measured boot, BIOS recovery (data sheet, document dated March 2026).
- Off-host verification compares the BIOS against known-good measurements
  held in Dell's cloud, "instead of relying only on local copies"; SHA-512 on
  supported platforms since Trusted Device 7.2; Intel ME firmware compared
  with hashes stored off-host; the same for AMD Security Processor firmware;
  image capture when off-host verification fails (solution brief).
- BIOS verification every 24 hours by default; results in the registry, the
  Windows event log, Trusted Device logs and dashboard. Image capture from
  memory (`.bv`) on a failed check or from the EFI partition (`.rcv`), signed,
  kept 200 days, exportable. BIOS attributes collected every 12 hours. Intel
  ME verified after install, at startup and every 24 hours. HTTPS 443 hosts
  and certificate pinning (Installation and Administrator Guide v8.1).
- Return codes 0 (pass), 1 (fail), 13 (network error) for versions through
  6.0; the command-line tool deprecated from 6.1 (support article 000130811).
- Network error 13 and no image capture without connectivity; a security
  assessment 15 minutes after Windows startup (support article 000225839).
- Platforms, Windows 11, Intune and CrowdStrike integrations (support article
  000126098); Carbon Black and Splunk (Dell blog, October 2023); Boot Guard,
  BIOS Guard and Indicators of Attack (Dell blog, August 2023).

Dell's words, labelled as Dell's in the copy: "unique to Dell",
"quantum-resistant".

**Illustrative (the twin's own)**: the attack (an implant plus a patched
status block) and how it got write access to flash; the image model, its
block names, 544 bytes and 54 altered bytes; every timing other than the
24-hour interval and the 15-minute delay; the notion of a single firmware
"self-report"; the three use cases, their fleet sizes and outcomes.

**Unpublished by Dell, and said to be so in the copy**: how the agent reads
the BIOS image (and so whether an implant could feed it the original bytes);
how the known-good store is organised and protected; how the returned verdict
is protected (a documented return code for a "tampered" result implies that it
is); the weighting of the Security Risk Protection Score; a scoring model for
Indicators of Attack; whether BIOS verification also runs at every startup in
current versions.

**Availability**: shipping. Trusted Device guide v8.1 was the current version
read (copyright 2026); Dell's support article gives affected versions as 1.0
and later.

**Sources that could not be opened**:

- `https://dl.dell.com/topicspdf/dtd_tech_advis_en-us.pdf` (Trusted Device
  technical advisories; HTTP 403). The Secured Component Verification wording
  attributed to the advisories comes from a search-result excerpt.
- `https://www.dell.com/support/manuals/en-us/trusted-device/trusted_device`
  (HTTP 404; the `en-cr` edition of the same guide opened).
- `https://manualzz.com/doc/53669319/dell-trusted-device-security-owner-s-manual`
  (third-party mirror; HTTP 403).
- Principled Technologies' comparison of OEM security features (seen only as
  a search-result excerpt; not used as a source).
- Dell's Trusted Device and Microsoft Intune quick-start guide (not opened;
  the Intune description comes from the support article and blog).

The two Dell PDFs (data sheet and solution brief) were downloaded and their
text extracted locally; some passages use an embedded font encoding that did
not decode, so only clearly legible passages are quoted directly.

One inconsistency between Dell sources is left unresolved: the support article
for versions through 6.0 gives return code 0 for a pass and 1 for a fail,
while a reading of the v8.1 guide's BIOS Verification page describes results
recorded as "Pass (1) or Fail (0)". The twin's `resultCode` follows the
support article and labels it as applying to those versions.

## Cross-references

- `DellPowerEdgeR770/` and `DellIDRAC/`: on a server the same question is
  answered inside the box, by a separate management chip with its own root of
  trust that checks host firmware before the host has power. A laptop has no
  management controller of that kind, so here the outside party is a service.
- `DellCyberDetect/`: the adversarial pattern (a signal that reads fine while
  damage is present), applied there to data and here to firmware.
- `DellNativeEdge/`: attestation before a device is allowed to become
  anything.
- `DellFortZero/`: the device pillar; a failed verification is the device
  signal a zero-trust policy consumes.
- `DellThinClient/`: an endpoint that keeps nothing local still has firmware.
- `DellSafeID/` (sibling, built in parallel): credentials kept on a separate
  chip in the machine. This twin does not depend on its contents.

No product photos ship. The one visual, `frontend/public/safebios-offhost.svg`,
is a schematic drawn for this project and credited as such.

## Photos

None. The subject is software or a service, and Wikimedia Commons, searched by product name on 2026-11-27, holds no openly licensed image of it. A photograph of some other hardware would not show the product, so the tour keeps the schematic (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
