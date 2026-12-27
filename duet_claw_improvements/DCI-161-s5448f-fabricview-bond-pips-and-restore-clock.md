# DCI-161 Draw the upgrade on DellPowerSwitchS5448F's FabricView: two member pips on every drawn bond that go hollow on the reloading leaf, a 90 s delay-restore clock on leaf B, a version badge on each leaf, and a capacity bar that halves to 4,800 Gb/s and comes back

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-09

## Summary

The S5448F twin's story is a hitless upgrade of a VLT leaf pair: leaf B
reloads, every server bond runs on one member, leaf B comes back on a
new network OS, delay-restore holds its server ports down for 90 s, then
every bond is whole again and no bond ever went down. Today
`FabricView.tsx` tells this with one signal only: cables to a leaf that
is not forwarding are drawn dashed and dim. The bond's member count, the
delay-restore wait, the two OS versions in one domain and the halved
capacity live only in `FabricCounters` and the charts.

This item puts them on the map, all driven by fields the engine already
emits:

1. **Member pips.** Each drawn bond (`bond-s1` to `bond-s4`) gets two
   small pips, one per leaf, filled when that leaf forwards and hollow
   when it does not. `bond_members_up` is 2 on steps 4 to 6 and 11 to 12,
   1 on steps 7 to 10. A "× 12" tag beside the four drawn bonds says each
   stands for twelve of the 48.
2. **Delay-restore clock.** On leaf B, a ring that starts full when leaf B
   is up but not forwarding (step 9, `elapsed_seconds` 3,990) and empties
   linearly to step 10 (4,080 s, 90 s later, equal to the engine's
   `DELAY_RESTORE_SECONDS`), with "ports held, 0 s left" at step 10 and the
   ring gone at step 11 (4,085 s) when the ports come up.
3. **Version badges.** A small "v1" or "v2" badge on each leaf. Both read
   v1 until step 8; from step 9 leaf B reads v2 while leaf A reads v1, and
   the interconnect band gets a "2 versions" tag (`versions_in_domain` 2).
4. **Capacity bar.** A thin bar under the logical switch whose fill is
   `server_facing_gbps / 9,600`: full on steps 4 to 6, half (4,800) on
   steps 7 to 10, full again from step 11. It never reaches zero, which is
   the twin's point; the `single_switch_servers_down` counterfactual (48
   on steps 7 and 8) stays on the hero counter where it is today.

## Motivation

The twin's lesson is that the pair trades half its capacity, never its
connectivity. A dim cable shows "leaf B is away" but not "every bond is
still up on one leg", and the 90 s wait after leaf B is back (steps 9
and 10) is the least intuitive part: the switch is up, the cables are
plugged in, and the ports are deliberately held. A clock on the leaf
answers "why is it still dim?" without reading the counters.

## Current state

Read on `add-ai-factory-twins` (`8a5be8a`):

- `DellPowerSwitchS5448F/frontend/src/components/FabricView.tsx`: a
  data-driven renderer over `FabricAnatomy` regions (`spine`, `uplink`,
  `leaf`, `interconnect`, `backup`, `logical`, `bond`, `server`); a
  `forwarding` prop (leaf ids) picks the cable look (bright, or dashed and
  dim). No per-bond, per-leaf or capacity glyphs.
- `backend/app/engine.py`: `DELAY_RESTORE_SECONDS = 90`, `SERVER_PORTS = 48`,
  `SERVERS_DRAWN` four bonds; `FabricState` carries `leaves_up`,
  `leaves_forwarding`, `versions_in_domain`, `bond_members_up`,
  `bonds_up`, `bonds_down`, `single_switch_servers_down`,
  `server_facing_gbps`, `uplink_gbps`, `capacity_percent`,
  `elapsed_seconds`.
- Running the unchanged engine gives the 13-step trace this spec quotes:
  steps 7 and 8 leaf B down, step 9 up on 2 versions not forwarding,
  step 10 delay-restore (4,080 s), step 11 ports up (4,085 s), capacity
  100 / 50 / 100 %.
- `future_enhancements/assets/visual_adoption.json` lists the twin's
  viz as adopted and a CompareView as **planned** (a ghost single
  top-of-rack switch). This item does not touch that ghost; it draws the
  pair's own state.

## Proposed design

A pure helper `DellPowerSwitchS5448F/frontend/src/fabricGlyphs.ts`:

```ts
memberPips(state, bondId): { leafA: "on" | "off"; leafB: "on" | "off" }
restoreClock(trace, cursor): { fraction: number; secondsLeft: number } | null
versionBadges(trace, cursor): Record<"leaf-a" | "leaf-b", string>   // "v1" | "v2"
capacityBar(state): { fraction: number; label: string }              // 4,800 of 9,600 Gb/s
```

- `memberPips` reads `leaves_forwarding` (a leaf's pip is on only while
  it forwards; `bond_members_up` must equal the count of "on" pips, an
  assertion in the test).
- `restoreClock` finds the step where the leaf entered "up but not
  forwarding" and returns `1 − (t − t0) / DELAY_RESTORE_SECONDS`; it
  returns null outside that window. The 90 is read from a new
  `delayRestoreSeconds` stat in the anatomy (no frontend constant).
- `versionBadges` needs a per-leaf version. The engine emits only the
  count, so the backend adds `leaf_versions: dict[str, int]` (1 and 1
  until leaf B reloads, then `{"leaf-a": 1, "leaf-b": 2}`), with a test
  that `len(set(leaf_versions[l] for l in leaves_up)) == versions_in_domain`.
  Golden digest updated in the same commit.
- Glyphs draw in `FabricView` after the regions, in the shared palette;
  hollow pips use the existing dim stroke; the ring uses `--accent`.
  Reduced motion: the ring steps with the cursor, no tween.

## Implementation steps

1. Add `leaf_versions` to `FabricState` and the engine with its identity
   test; regenerate `golden.json`.
2. Add a `delayRestoreSeconds` stat to `anatomy.py` (90, sourced to the
   twin's existing narration).
3. Write `fabricGlyphs.ts` with Vitest cases on the trace fixture: pips
   (2,2,2,1,1,1,1,2,2 on steps 4 to 12), ring (1.0 at step 9, 0.0 at
   step 10, null at 11), badges (v1/v2 from step 9), bar (1, 0.5, 1).
4. Draw the four glyph layers in `FabricView`; keep the `forwarding`
   cable look unchanged.
5. Run the repo's SVG contrast check (DCI-035) on the new labels.

## Acceptance criteria

- At every step, filled pips per drawn bond equal `bond_members_up`.
- The ring appears only on steps 9 and 10 and reads 90 s then 0 s.
- Badges differ exactly when `versions_in_domain` is 2.
- The capacity bar never reaches 0 on any step after 3; it reads 4,800
  of 9,600 Gb/s on steps 7 to 10.
- Anatomy and catalog pages (no trace) draw no glyphs.

## Effort estimate with reasoning

M (about 4 to 5 hours): one small engine field with a test and digest
update, one pure helper with fixture tests, four SVG layers in an
existing renderer. No new data sources.

## Risks

- Four drawn bonds standing for 48 can read as "4 servers"; the "× 12"
  tag is required, not optional.
- The 90 s is OS10's default delay-restore in the twin's narration; a
  site can change it, so the ring reads from the anatomy stat, not code.

## Status history

- 2026-12-09: Proposed (16:00 ET slot). `FabricView.tsx`, `engine.py` and
  `models.py` read on `8a5be8a`; every step number and figure from
  running the unchanged engine.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
