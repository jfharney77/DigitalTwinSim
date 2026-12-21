# DellPowerEdgeMX7000 — a sled is replaced and its identity stays with the slot

Same architecture as the other narrative twins in this repo, applied to the
**Dell PowerEdge MX7000**: a 7U modular chassis with eight sled bays, nine
shared fans, up to six pooled 3,000 W power supplies, six I/O module slots in
three fabrics, and two MX9002m management modules running OpenManage
Enterprise Modular (OME-Modular). Shipping since September 12, 2018.

This is the narrative companion of `PhysicsMX7000/`, in the way
`DellPowerEdgeR760/` is the companion of `DellPowerEdgeR760Thermal/`. The
physics app covers what the sleds share physically: the fan tax, the
redundancy arithmetic, the power cap. None of that is repeated here. This
twin covers what a slot owns logically.

## The one idea: the identity belongs to the slot, not the sled

In OME-Modular a server's configuration is captured as a template. A profile
made from it, with virtual MAC addresses and WWNs reserved from an identity
pool, can be attached to a **slot**. Dell's user's guide states the result:
the slot owns the profile and its virtual identities, any server inserted
into the slot is guaranteed the same profile and identities, and inserting a
server deploys them automatically. Dell calls the use "rip and replace".

The trace (`GET /api/replace`, nine steps) runs it. Four sleds run with a
profile on every slot; the sled in slot 3 faults; it is pulled, and the slot
keeps its profile and its four reserved addresses; a sled with a different
service tag is seated; the management module deploys the slot's profile to
it (the long stage); the new sled logs in to Fabric A and Fabric C with the
addresses the old one used and boots the same SAN volume.

Hero counters, all computed, all zero on every step:

| Counter | How it is counted |
|---|---|
| `identitiesChanged` | Each slot's addresses on the wire compared with what the same slot presented on step 0 |
| `settingsReEntered` | A list of what a replacement needs, walked against what supplies each item (slot profile, Quick Deploy) |
| `neighboursDisturbed` | Every other slot's state and addresses compared across each transition |

`handsOnActions` ends at 2: one pull, one insert.

The second lesson is in the drawing: the sleds' Fabric A and B mezzanine
cards mate directly with the I/O modules (Dell's "direct orthogonal
connectors"), with no midplane. Fabric C is the exception and runs across
the main distribution board, so the accurate claim is "no midplane for the
Ethernet fabrics", and the map draws it that way.

## Where research changed the brief

The brief offered two candidate ideas: slot-owned identity, or the
no-midplane design. Research supported both. Slot-owned identity became the
trace because it is a sequence with something to count; no-midplane became
geometry, with one correction to the usual slogan (Fabric C does cross a
board). Three further corrections to the suggested framing:

- "Nothing else is touched" is true of the chassis, the network and the
  array. It is not high availability: the workload on the failed sled is
  down until the swap completes (about 34 minutes in the trace,
  illustrative). The copy says so.
- A profile restores configuration and identity, not disk contents. The
  trace's sleds boot from a SAN volume so that nothing has to be moved; that
  is the build's choice, and the third use case shows a sled with local boot
  drives needing a third hands-on action.
- Reinserting the *same* sled does not redeploy the profile, and Migrate
  Profile is not offered for slot-based deployment (both from Dell's guide).

## Invariants (`backend/tests/`)

Engine (`test_engine.py`):

- Shared trace invariants, determinism and AST purity from `twinkit.testing`.
- `identitiesChanged == 0` on every step; the replacement presents exactly
  the four addresses the original did, from a different service tag; a sled
  without the profile would score 4 (doctored input).
- The replacement's factory addresses never reach the fabric: deployment
  strictly precedes its first login.
- Sixteen pool identities stay reserved on every step, including while the
  bay is empty; the count is derived and slots do not overlap.
- Every slot's profile is lit on every step; with the bay empty, the profile
  is the only thing lit in lane 3.
- First and last steps differ in exactly one field: `sledTags`.
- `settingsReEntered == 0`, with every required setting mapped to a named
  supplier; removing suppliers makes it count.
- `neighboursDisturbed == 0`; slots 1, 2 and 4 keep state, tag, addresses and
  lit regions throughout; the counter counts a doctored disturbance.
- Fabrics, management, fans and supplies never go dark; Fabric B (unpopulated
  in this build) never lights.
- Slot 3 walks `running → failed → empty → standby → deploying → post →
  booting → running`; the hardware changes exactly once; two hands-on
  actions.
- Profile deployment is the unique longest stage.

Geometry (`test_anatomy.py`):

- Each profile sits in its slot's lane, outside the sled and its cards, on
  the far side from the fabrics.
- Nothing but Fabric A/B modules is drawn between any sled's mezzanine cards
  and any Fabric A/B module.
- The main distribution board lies between every sled's cards and every
  Fabric C module, and right of every Ethernet module.
- Four identical lanes; every I/O module spans all of them; two management
  modules; identity pool with management above the lanes; shared plant below.

Tour (`test_tour.py`): `assert_tour_invariants`, plus the signature step
`identity-stays-with-the-slot` pinned to the `fabric` trace step by label,
with the new service tag, the slot's addresses and all three counters at
zero.

## Test by swapping (`?scenario=test-by-swapping`)

The same rule in its unhelpful direction (`backend/app/swap.py`, thirteen
steps, `#scenario=test-by-swapping`). The sled in slot 3 faults; the operator
pulls it and moves healthy sled 4 (MXA1004) into bay 3 to test the bay. Slot
3's profile is deployed to it, so it presents slot 3's four addresses and boots
volume 3, and volume 4 has no server. It is moved back, slot 4's profile is
applied again, and the replacement is then seated. The test that costs nothing:
put the replacement, or a spare sled, in bay 3 instead.

Two counters are computed for it. `workloadsRunning` is the number of boot
volumes with a booted sled: 4, 3, 2 while the sled is between bays, 3 again
once it runs in bay 3, and 4 only with the replacement.
`sledsWearingAnotherIdentity` counts sleds presenting the addresses of a slot
they did not start in. `identitiesChanged` stays 0 on every step, because it
compares each slot with its own past. A volume left unserved is intact; nothing
is lost.

Read through search-result excerpts only, not the text: that a sled moved to
another slot needs its storage (MX5016s drive mapping) remapped; that
deployment to a slot fails if the profiles' partition counts differ
([OME-Modular 2.20 guide, replacing compute sleds](https://www.dell.com/support/manuals/en-us/poweredge-mx7000/omem_2.20.00_ug/replace-compute-sleds?guid=guid-03fd2fa9-4d22-4f17-8dae-dbb2a5a4d6d4&lang=en-us);
the page answered 404 and the PDF mirrors 403). Nothing read says the chassis
asks before deploying to a moved sled, or says that it does not ask.

Assumptions: the deployment starts without a confirmation; the host stays off
until the profile is written, then restarts; a sled that goes back to bay 4
gets slot 4's profile again (read from the guide's rule that only a server
already holding the slot's profile is skipped); both profiles come from one
template; tags and timings are illustrative.

## Layout

```
backend/   app/{models,anatomy,engine,swap,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{ChassisView,AnatomyPage,
           CatalogPage,UseCasePage,ReplaceControls,ReplaceCounters,LevelControl}.tsx
           public/mx7000-slot-identity.svg (self-made schematic, credited)
           smoke.json
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./DellPowerEdgeMX7000/scripts/start_all.sh` (backend :8079
  background, frontend :5252 foreground). Stop:
  `./DellPowerEdgeMX7000/scripts/stop_all.sh`.
- Backend tests: `cd DellPowerEdgeMX7000/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend build: `cd DellPowerEdgeMX7000/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8079`. Endpoints: `/api/replace`
  (the trace; `?scenario=test-by-swapping`), `/api/scenarios`, `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`,
  `/api/levels`, `/api/health`; all prose endpoints take `?level=1..5`.
- Pages: `/` (the replacement), `#anatomy`, `#components`, `#usecases`,
  `#tour`, `#tour/<stepId>`; deep links `#phase=<name>`, `#step=N` and
  `#scenario=test-by-swapping` (combine with `&phase=` or `&step=`).

The map draws four of the eight bays as lanes (profile, sled, mezzanine
cards), the I/O modules as strips crossing all lanes, management and the
identity pool above, fans and supplies below. Reading levels: the overview,
the landing prose and all nine trace steps at five levels; the tour intro and
its eight scripts at 1, 3 and 5.

## Sourced, illustrative, unpublished

**Sourced (Dell, or trade coverage of Dell):**

- 7U, eight single-width bays; sleds MX740c, MX750c, MX760c, MX840c
  (double-width, four-socket), MX5016s (16 SAS drives); nine fans (five rear,
  four front); up to six 3,000 W supplies; two management modules; Fabrics A
  and B Ethernet, Fabric C storage. Consistent with `PhysicsMX7000/`.
- No midplane between sleds and Fabric A/B modules; direct orthogonal
  connectors. Fabric C connected on the main distribution board (Dell's
  manual; another Dell document calls it a midplane for Fabric C).
- Slot profiles: the slot owns the profile and its virtual MACs/WWNs; any
  server inserted gets them; insertion deploys automatically; rip and
  replace; no redeploy on reinserting the same sled; Migrate Profile not
  supported for slot-based deployment; identities reclaimed on detach.
- SmartFabric integrates VLAN settings with server deployment templates;
  Scalable Fabric up to ten chassis; management group up to 20 chassis.
- Launched August 2018, worldwide availability September 12, 2018. Dell's
  claim that the design carries multiple technology generations is labelled
  as Dell's.

**Illustrative (this twin's stand-ins):** service tags, every MAC address and
WWPN, all timings (including the ten-minute deployment and the 34-minute
fault-to-service figure), two MACs and two WWPNs per slot, the choice of
boot from SAN, Fabric B left unpopulated, four lanes for eight bays.

**This twin's reading.** The first two are labelled at every reading level of the `inventory` and `deploy` trace steps and in the tour; the VLAN reading is labelled at every reading level of the `fabric` trace step, in the tour's signature beat and in the catalog; the last two are labelled in the anatomy and the `inserted` step: that the profile deployment
involves a host power-on and reboot through the iDRAC; that Quick Deploy is
what gives the replacement's iDRAC the slot's address during this sequence;
that the VLANs on the slot's server-facing ports are unchanged through the
swap (Dell documents the template integration, not the moment of
programming); that a sled keeps its virtual identities if both management
modules are lost; that the replacement must be like-for-like.

**Unpublished or not found:** how long a profile deployment takes; whether
an MX5016s drive assignment follows the slot on a compute-sled swap (the
third use case claims only that the drives stay in the chassis).

**Sources not opened directly.** Dell's own PDFs and several mirrors refused
automated fetches; their content was read through search-result excerpts
only:

- `https://downloads.dell.com/manuals/common/DellEMC_MX7000_Templates_Profiles.pdf` (HTTP 403)
- OME-Modular user's guide mirrors on manualowl.com (403) and
  manualmachine.com (403)
- `https://www.xbyte.com/content/PDF/poweredge-mx7000-spec-sheet.pdf` (403)
- Dell's Direct Orthogonal Connectors tech note on infohub (now redirects to
  the Info Hub landing page)
- StorageReview's launch article, the MX9116n spec sheet and the MX
  networking deployment guide (excerpts only)

Opened and read: ServeTheHome's January 2019 review and Blades Made Simple's
August 2018 first look.

## Cross-references

- `PhysicsMX7000/` — the physics half: what the same chassis shares in watts
  and air.
- `DellPowerEdgeC6600/` — shares power and cooling and nothing else; a
  replaced sled there is simply a new server. The MX shares more, and keeps
  more.
- `DellOpenManageEnterprise/` — the fleet console; firmware baselines are
  its job, and a profile does not bring a replacement sled to baseline.
- `DellIDRAC/` — the controller in each sled that the deployment runs
  through.
- `DellConnectrixDCX7/` — why a WWPN matters: login and zoning.

## Photos

The guided tour shows licensed photographs, fetched once through the pipeline in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md) (`images.json` is the manifest, `photos.lock.json` the record). Each caption says what the photo actually shows.

- `m1000e-blades`: A Dell PowerEdge M1000e full of blade servers in 2008: the chassis generation the MX7000 replaced, not the MX7000 itself. The idea carried over: servers slide into numbered slots of a shared chassis and can be pulled out and replaced. Credit: ChrisDag · CC BY 2.0 · Wikimedia Commons. [Source](https://commons.wikimedia.org/wiki/File:Dell_M1000e_Blade_Servers.jpg).

## Address cards on the chassis map (DCI-306)

Each slot's profile block on the map lists the four addresses the slot keeps
(two virtual MACs, two virtual WWPNs), shortened to fit; the "Addresses each
slot keeps" panel has them in full. Nothing in the trace changed:
`GET /api/addresses` (`backend/app/addresses.py`, pure) serves what each slot
reserved, each sled's own factory addresses, and per step whether a slot's
sled carries the profile; `frontend/src/addressCard.ts` (pure, `npm test`)
turns a trace step into cards.

- The four strings on a slot's card are the same on every step of both
  scenarios. Only the look changes: a filled mark while the fabrics see the
  address, a hollow mark while the slot holds it with its links down. Slot 3 is
  hollow from the fault to the end of the deployment (steps 1 to 5) and filled
  again from the login.
- A presented address is tied by a thin line to the module that sees it: MAC
  port n on Fabric A module n, WWPN port n on Fabric C module n. That port to
  module pairing is this twin's drawing choice.
- While a sled is seated without the slot's profile (steps 3 to 5 for
  `MXB2077`), its own factory addresses are drawn struck through on its
  mezzanine cards: what the fabrics would have seen without the profile.
- `profileOnSled` is checked against each script's own `deployed` column and
  by feeding it back through `presented_identities`.
- Every address is illustrative, from the twin's pool and tag arithmetic.
