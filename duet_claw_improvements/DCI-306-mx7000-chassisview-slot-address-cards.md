# DCI-306 Draw the addresses the slot keeps on DellPowerEdgeMX7000's ChassisView: a four-line address card beside every slot lane (two virtual MACs, two virtual WWPNs), lit while the fabrics see them and held hollow while the bay is empty, with the replacement sled's own factory addresses drawn struck through under slot 3 so the reader sees what the profile replaced

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-14

## Summary

The MX7000 narrative twin's one idea is that the identity belongs to the
slot, not the sled. The engine already computes, per step, the addresses
each slot presents on the wire (`slot_identities`), and `pool_identities`
already knows what each slot's profile reserved. But the map never shows an
address. `ChassisView` draws sled tags and dims a failed or empty bay;
`ReplaceCounters` prints slot 3's list as text. The lesson ("the slot keeps
02:4d:58:00:03:01 while the sled is out, and the new sled comes back with
it") is told in prose and counted in a counter that is zero, never drawn.

This item puts an address card on every slot lane in `ChassisView`:

| Line | Slot 3 | Drawn as |
|---|---|---|
| vMAC, Fabric A port 1 | `02:4d:58:00:03:01` | solid when presented, hollow when held but links are down |
| vMAC, Fabric A port 2 | `02:4d:58:00:03:02` | same |
| vWWPN, Fabric C port 1 | `20:00:02:4d:58:00:03:01` | same |
| vWWPN, Fabric C port 2 | `20:00:02:4d:58:00:03:02` | same |

Under slot 3, from the moment sled `MXB2077` is seated until the profile is
deployed, a second, struck-through card shows the addresses its own cards
carry (`f4:02:70:06:46:01`, `f4:02:70:06:46:02`, `20:01:f4:02:70:06:46:01`,
`20:01:f4:02:70:06:46:02`, from `factory_identities("MXB2077")`): what the
fabrics would have seen without the slot's profile. A thin tie from each
card to the Fabric A and Fabric C module regions lights at login.

## Motivation

- The address is the unit of the lesson. A reader who sees the same four
  strings on the slot before, during and after the swap does not need the
  `identitiesChanged = 0` counter explained.
- The empty-bay step is the point where a reader doubts the claim. Today
  the bay goes hollow and nothing else on the lane remains; the card staying
  in place (hollow, "held by the slot") is the drawing of "the slot owns
  it".
- The struck-through factory card makes the counterfactual visible without
  a second trace: zoning and masking would have needed changing for those
  four strings.

## Current state

On `add-ai-factory-twins` (head `5f368ec`):

- `DellPowerEdgeMX7000/backend/app/engine.py`: `MACS_PER_SLOT = 2`,
  `WWPNS_PER_SLOT = 2`; `pool_identities(slot)` (locally administered
  `02:4d:58:00:SS:PP` and `20:00:02:4d:58:00:SS:PP`),
  `factory_identities(tag)`, `presented_identities(...)` (empty while links
  are down), `simulate()` emitting `slot_identities` on all nine steps.
- `backend/app/models.py`: `ReplaceState.slot_identities: list[list[str]]`
  (four slots), `sled_tags`, `slot_states`.
- `frontend/src/components/ChassisView.tsx` (336 lines): lanes derived from
  region ids (`-sN`), `SLED_TAG` labels, dashed error outline for a failed
  bay, hollow empty bay, a `sled-tags` group; no address is drawn.
- `frontend/src/components/ReplaceCounters.tsx` line 34 reads
  `state?.slotIdentities[2]` and prints slot 3's list.
- No catalog item touches this twin (PhysicsMX7000's DCI-054 and DCI-076
  are about fans and power on the physics twin's own `ChassisView`).

## Proposed design

Backend (additive, every golden byte-identical except the new keys):

- `ReplaceResponse` gains `reserved: list[list[str]]` (four slots,
  `pool_identities(s)` for each) and `factory: dict[str, list[str]]` for
  every tag in the trace (`MXA1001`..`MXA1004`, `MXB2077`).
- A per-step boolean list `profile_on_sled: list[bool]` (already computed
  as `deployed` inside `simulate()`), so the frontend need not infer it.

Frontend:

- `frontend/src/addressCard.ts` (pure): `cardFor(slot, state, response)`
  returns four lines, each `{text, role: "vmac" | "vwwpn", look: "presented"
  | "held" | "factory-ghost"}`; `ghostFor(slot, state, response)` returns the
  factory lines when the sled is seated and the profile is not yet on it.
- `ChassisView` draws the card at the lane's right edge in the house
  monospace size used for sled tags, never dimmed with the bay (the same
  rule the profile region already follows), and the ghost card below it with
  a strike line. Ties to the Fabric A and Fabric C module regions are drawn
  only for `presented` lines.
- On narrow viewports the card collapses to the last two octets
  (`03:01`, `03:02`) with the full string in the region's tooltip.

## Implementation steps

1. Add `reserved`, `factory` and `profile_on_sled` to the response; extend
   `test_engine.py` to assert `reserved[s] == pool_identities(s)` and that
   every non-empty `slot_identities[s]` equals `reserved[s]`.
2. Write `addressCard.ts` with Vitest cases: slot 3 at the empty step gives
   four `held` lines; at the seated, not-yet-deployed step gives four `held`
   lines plus four `factory-ghost` lines starting `f4:02:70:06:46`; at the
   SAN-boot step four `presented` lines identical to step 0.
3. Draw the cards, ghost and ties in `ChassisView`; keep `useAccessibleMap`
   labels in sync (each card is read as "slot 3 addresses, held").
4. Add the cards to the tour's signature step and to `smoke.json`.

## Acceptance criteria

- On all nine steps each slot's card shows the same four strings as step 0.
- Slot 3's card is hollow on the pulled and empty steps and solid again on
  the login step; slots 1, 2 and 4 never change look.
- The ghost card appears only between seating `MXB2077` and the deploy
  completing, and never shows on a slot whose sled has not changed.
- Existing goldens unchanged apart from the three new response keys;
  `npm run build` and Vitest pass.

## Effort estimate

M (about 4 to 5 hours): three additive response fields, one pure helper
with tests, and SVG text placement in an existing lane layout. The layout
work (fitting four 23-character strings beside a sled lane) is most of it.

## Risks

- Long WWPN strings crowd the lane at small sizes; the collapsed form and
  tooltip cover it.
- The addresses are the twin's illustrative values, not Dell's; the card's
  caption keeps the existing "illustrative" wording.

## Status history

- 2026-12-14: Proposed (catalog run, sixty-second batch). Addresses
  computed from the twin's own `pool_identities` and `factory_identities`
  on `5f368ec`.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
