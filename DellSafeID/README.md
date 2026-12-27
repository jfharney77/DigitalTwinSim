# DellSafeID — credential-isolation digital twin

A digital twin of **Dell SafeID with ControlVault**, the credential-protection
part of Dell Trusted Workspace for commercial PCs. ControlVault is a separate
security chip, with its own processor, firmware and storage, on a daughter
board Dell calls the Unified Security Hub (USH). The fingerprint, smart-card
and NFC readers are connected to that board and not to the host.

## The one idea

**The operating system never holds the secret.** A fingerprint goes from the
sensor to the chip, a template is built and stored there, and at sign-in the
host hands the chip an object handle and receives a result. The trace follows
one enrolment and one sign-in, then a host that malware fully controls.

The hero counter is `credentialBytesOnHost`, which exists to be 0. It is not
typed in. Every step carries a ledger of *holdings* (the fingerprint image, the
template, the chip's device keys, the Windows Hello private key, the object
handle, the match result, the session token), each sitting in one region of
the map, and the counter is the sum of the credential-class holdings in a
host-zone region. The same function, run over a reader matched by the
operating system, gives 2,048 bytes.

The twin is deliberately not a claim that the chip cannot be broken:

- **A signed-in host holds a session token**, and the malware finds it.
  `sessionBytesOnHost` is non-zero whenever the user is signed in. SafeID
  narrows what a host compromise takes to things that can be revoked. It does
  not make the compromise harmless.
- **The chip runs firmware, and in 2025 that firmware was found to be
  exploitable.** Cisco Talos disclosed five vulnerabilities, named ReVault, in
  ControlVault3 and ControlVault3 Plus: four in the firmware (CVE-2025-24311,
  CVE-2025-25050, CVE-2025-25215, CVE-2025-24922) and one in the Windows
  interface (CVE-2025-24919). Talos demonstrated code execution inside the chip
  from a non-administrator Windows account, extraction of its key material, a
  firmware implant that survives a Windows reinstall, a physical attack over
  the board's USB connection that needs no login, and firmware altered to
  accept any fingerprint. Dell's advisory DSA-2025-053 (first published
  13 June 2025, rated critical) gives the fixed packages: ControlVault3
  5.15.10.14 and ControlVault3 Plus 6.2.26.36, or later. The trace has a step
  for this, the tour has a beat for it, and the host counter reads 0 through
  all of it, which is the point: it measures where the secret is, not whether
  the chip is honest.

## Retiring the laptop

`#retire` (`GET /api/retire?actions=firmware,cv-clear,tpm-clear,erase,reimage&level=`)
applies the usual handover actions to the holdings left at the last step of the
trace. `backend/app/retire.py` is pure: an action is a set of (holding, region)
pairs it removes, and the bytes left are summed by the engine's own functions.
The trace is untouched. `#retire=reimage,erase` starts with those ticked.

A removal is counted only where something supports it, and each one is marked
`read`, `reading` (the twin's inference) or `excerpt` (an assumption).

| Action | Counted as removing | How well supported |
|---|---|---|
| Reinstall Windows, erase the drive | the handle and the in-memory token | reading |
| Clear the TPM | the Windows Hello key | read: Microsoft |
| Clear ControlVault | the fingerprint template | assumption: Dell SLN286324 seen only as a search excerpt |
| Update ControlVault firmware | the in-memory token (restart) | reading |

- A reinstall and a drive erase leave the template, the device keys and the
  Hello key. That the template survives is the twin's reading of Dell (article
  000370873: ControlVault is isolated from Windows and the storage drive) and
  Talos (altered firmware can survive a reinstall).
- No action removes the chip's device keys: Talos places them in
  one-time-programmable memory. That such memory cannot be rewritten is the
  twin's reading of the term.
- **No action is counted as removing an implant.** The brief had a firmware
  update remove it; Talos writes that "an implant could ignore new firmware
  updates". The implant is shown only when the reader supposes one, and is not
  in any byte total.
- The suggested order is the twin's, not Dell guidance. One step is sourced:
  Microsoft says to clear the TPM from the operating system, so it precedes the
  erase.
- Not confirmed: the current way to clear ControlVault on a Dell Pro model,
  whether a firmware update erases stored objects (counted as not), and how
  Windows stores the Hello key blob. Check the first before relying on the
  template row.

## Where research changed the brief

- **The suggested "yes/no or a signed assertion" became "a result".** Talos
  describes the host sending a list of object handles to the firmware's
  fingerprint identify command and getting the outcome back. None of the
  sources read says the result is signed, so the twin does not say it.
  Talos's any-finger demonstration shows the host believes the firmware.
- **The discrete TPM is in the trace, not just the catalog.** Dell's datasheet
  presents SafeID as two options. A fingerprint does not sign anyone in:
  Microsoft documents that the gesture releases a Windows Hello private key
  bound to the TPM. So the sign-in uses both chips, ControlVault for the match
  and the TPM for the key. That pairing on a ControlVault laptop is the twin's
  reading of Dell's and Microsoft's documents, and the copy says so.
- **A second counter was added for honesty.** "Zero credential bytes on the
  host" would overclaim if it hid the session token, so the token is in the
  ledger, classed separately, and the compromise step reports it as found.
- **The longest stage is the attacker's.** The unique maximum `cycleCost` is
  the malware reading 544 GB of host memory and drive, the longest stretch of
  time in the trace. Enrolment, the stage a user waits for, is second.

## Invariants (`backend/tests/`)

- `credentialBytesOnHost == 0` on every step, recomputed in the test from the
  holdings and from the drawing's geometry (host-kind region, left of the link).
- The engine's zone table agrees with the drawing.
- The counter is not vacuous: a template on the host drive or an image in host
  memory is counted; one in the chip or the TPM is not.
- The credentials are real and are somewhere: template and device keys in the
  chip, Hello private key in the TPM.
- The template never leaves the credential store; the raw image is only ever
  at the reader or in the secure processor, and is discarded after use.
- No credential-class message ever crosses the link towards the host
  (`credentialBytesCrossedToHost == 0`); the link is lit exactly when
  something crosses it.
- Nothing crosses while the match is made, and every region lit at the match
  is on the chip's side.
- The host holds a handle from enrolment on; the answer comes after the match
  and before the sign-in.
- A session token is on the host exactly while the user is signed in; the
  malware reads the whole host, finds 0 credential bytes and does find the
  token.
- Reading the host is the unique longest stage.
- The limits step names ReVault at every reading level and cites the five
  CVEs, the advisory and the fixed versions; the anatomy overview names ReVault
  at every level; "tamper-proof" appears only attributed to Dell.
- Geometry: the boundary is drawn and the sides are separate; all three
  readers are on the chip's side; the secure processor sits between every
  reader and the link; the link is the thinnest shape and spans the full
  height; the TPM is on the host's board but outside the host outline; the
  credential store is the biggest block on the chip.
- Tour: signature step `the-secret-never-crosses` is pinned to the match step
  by label; beats light only what the trace lights; the longest stage and the
  ReVault step each have a beat; the policy beat `yes-to-the-wrong-finger`
  follows the chip's answer and quotes the biometrics model's own odds.

Phase order: `idle → enrol → store → capture → match → assert → compromise →
limits → aftermath` (12 steps).

## Run

```
./DellSafeID/scripts/start_all.sh     # backend :8088, frontend :5261
./DellSafeID/scripts/stop_all.sh
cd DellSafeID/backend && . .venv/bin/activate && python -m pytest -q
cd DellSafeID/frontend && npm run build
```

Trace endpoint: `GET /api/signin` (`SignInResponse`: the trace, the design
comparison rows, and the host's illustrative memory and drive sizes). Also
`/api/retire`, `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`, `/api/levels`,
`/api/health`. Pages: `/` (one sign-in), `#anatomy`, `#components`,
`#usecases`, `#retire`, `#tour` and `#tour/<stepId>`; `#phase=<name>` and `#step=N` deep
links.

## Sourced, illustrative, unpublished

**Sourced (and whose statement it is)**

- Dell, SafeID datasheet (2026): the two options; ControlVault isolates
  identity-related operations and data from the OS and memory; "a secure bank"
  for passwords, biometric templates and security codes within firmware;
  stores and executes code using a secure processor; FIPS 140-3 Level 3,
  "tamper-proof" (Dell's word); paid add-on on selected commercial models; the
  TPM standard on all Dell commercial PCs, FIPS 140-3 Level 1, relying on the
  OS to process the credential handshake.
- Dell blog (July 2026): ControlVault 3+ described as physically isolated from
  the OS and main memory; smartcard and fingerprint data in it on Dell Pro 5
  and Pro 7 systems.
- Cisco Talos (5 and 9 August 2025): the USH board, the Broadcom BCM5820X
  series, ARM firmware, the USB connection, the three readers, the Windows
  driver and command library, the handle-based identify flow ("pseudo
  matching-in-sensor"), random object handles, OTP device keys, the five CVEs,
  both attack scenarios, and the mitigation and detection advice.
- Dell advisory DSA-2025-053: the CVE list, about 100 affected models across
  Dell Pro, Latitude and Precision, the fixed package versions, publication and
  per-model release dates.
- Microsoft Learn, How Windows Hello for Business works: the key pair bound to
  the TPM and not exportable; the gesture releasing the key; the default
  per-sensor encrypted template database on the system drive and the exception
  for sensors that match on the module; the session token (Kerberos ticket or
  primary refresh token).

**Illustrative (the twin's stand-ins, labelled in the copy)**

- Every byte count: image 92,160, template 1,024, device keys 64, Hello
  private key 256, handle 4, session handle and result 8, session token 2,048,
  command sizes.
- The laptop's 32 GB of memory and 512 GB drive, and every timing.
- The three organizations in the use cases.

**The twin's reading, labelled as such**

- That Windows Hello's TPM-held key and ControlVault's match combine in one
  sign-in on a ControlVault laptop.
- That the object handle is kept on the host drive (the host must remember it
  across a restart; the sources do not say where).
- The working copy of a template in host memory for an OS-matched reader.
- The block diagram itself. It is a functional map, not a board layout.

**Unpublished**

- Template size, templates per chip, the chip's storage capacity, processor
  speed and memory.
- Whether the match result is cryptographically signed.
- The FIPS certificate numbers (not in the documents read).
- Which Dell models carry ControlVault 3 and which carry 3 Plus is in the
  advisory's table; the twin does not reproduce it.

**Not verified from a page opened for this twin**

- The date Dell gives for the FIPS 140-3 Level 3 certification (April 2025
  appeared only in a search-result summary), so the twin states the level and
  not the date.
- Dell support article 000353977, "How to Determine if Windows Hello is using
  ControlVault for the Fingerprint Reader": seen as a search result title, not
  opened; the twin only says the article exists.
- The specific bug class of each firmware CVE beyond Talos's own table
  (out-of-bounds, arbitrary free, stack overflow) comes from secondary
  summaries; the read/write split for the two out-of-bounds flaws appears only
  in the level-4 trace text.
- Dell's SafeID white paper and the Principled Technologies studies the
  datasheet links were not opened.
- No search was made for ControlVault advisories later than revision 5.0 of
  DSA-2025-053 (September 2025).

All sources listed in the anatomy opened successfully. The datasheet is a PDF
and was read by extracting its text locally.

## Related twins

- `DellProMaxPlus/`: the same boundary idea for model weights, which cross a
  PCIe link once and never come back. Here the secret does not cross at all.
- `DellFortZero/`: identity is one of its seven pillars; this twin is where
  the evidence for an identity decision is produced, and that twin is about
  what a stolen session can then reach.
- `DellThinClient/`: nothing of the user's lives on the endpoint. This twin
  makes the narrower claim for credentials on a full PC.
- `DellPERC13/` and `DellIDRAC/`: two more small processors with their own
  firmware beside a host. PERC keeps a promise the host cannot; iDRAC, like
  ControlVault, is firmware that has to be patched on its own schedule.
- `DellSafeBIOS/` (a sibling twin built in the same round): firmware integrity
  below the operating system. Mentioned by name only; nothing here depends on
  its contents.

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, product family and part type. One candidate was read and declined; `images.json` records which and why. Nothing else openly licensed shows this product, so the tour keeps the schematic.

## What crosses the link, on the map

The sign-in page draws each step's `crossings` as arrows on the USB link and a
running tally under the map (commands in, answers out, credentials out), beside
the credential bytes held in the chip. The geometry and the sums are
`frontend/src/linkGlyphs.ts`, tested by `npm test` on the trace saved from the
engine. All byte counts are illustrative.

## Fingers and tries

The rest of the twin is about where the fingerprint secret is kept.
`biometrics.py` and the `#policy` page are about how good the match is
(DCI-290): `GET /api/biometrics`.

    P(stranger in) = 1 - (1 - FAR)^(fingers x tries)

| Reader class, at Microsoft's limit | Fingers | Tries | A stranger gets in |
|---|---|---|---|
| Large area (FAR < 0.001 %) | 1 | 1 | 1 in 100,000 |
| Large area | 1 | 5 | 1 in 20,000 |
| Large area | 2 | 5 | 1 in 10,000 |
| Large area | 10 | 5 | 1 in 2,000 |
| Small area (FAR < 0.002 %) | 2 | 5 | 1 in 5,000 |
| Small area | 10 | 5 | 1 in 1,000 |
| Random four-digit PIN | | 5 | 1 in 2,000 |

For 1,000 people signing in 8 times a day with five tries: a flat 10 % reject
rate gives 800 refused first touches and 0.08 PIN fallbacks a day. With 5 % of
finger-days bad at 50 % and the rest at 5 % (average 7.25 %) it is 580 refused
first touches and 12.5 fallbacks, about 780 times what the same average gives
if spread evenly (0.016).

- **Sourced (Microsoft, read 2026-12-19):** the FAR and FRR limits by reader
  class; that fingerprint sign-in becomes unavailable after "multiple
  unsuccessful attempts", a number Microsoft does not publish and nobody can
  change; that Windows sets a TPM 2.0 to lock after 32 authorisation failures
  and forget one every 10 minutes (32 guesses at a random four-digit PIN is
  1 in 312.5).
- **Limits, not measurements:** the rates are certification ceilings for any
  Windows Hello reader, not figures for a Dell model, and the sum treats every
  comparison as independent. The odds are an upper bound.
- **Assumptions and estimates:** the small-area default (Dell's pages returned
  403; no reader class was read), five tries, and the three bad-finger-day
  rates. All move on the page.
- **Tour step (added 2026-12-26):** `yes-to-the-wrong-finger`, after
  `only-an-answer-comes-back` on the same trace step (7). The tour's step cap in
  `tests/test_tour.py` went from nine to ten for it (4 min 34 s in all, inside
  the shared 2 to 6 minutes). The sentence still opens the `#policy` page.
