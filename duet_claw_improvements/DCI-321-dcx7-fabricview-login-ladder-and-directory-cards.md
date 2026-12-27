# DCI-321 Draw who knows whom on DellConnectrixDCX7's FabricView: a four-rung login ladder on every device (address, registered, zoned, session), the 24-bit address printed on each port once it has one, and a directory card on each host listing only the targets the name server told it about, with the probe's target struck through

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-15

## Summary

DellConnectrixDCX7 teaches one rule: a device must log in before it can
speak, and may speak only to what it was zoned with. Its trace walks five
devices (three hosts, two array ports) through fabric login, name-server
registration, zoning, port login, I/O, a probe aimed outside a zone, slow
drain and quarantine. The map shows *which blocks are busy* at each step,
zone dots on members, a dashed red refused path and orange stall outlines.
It never shows what each device *knows*. A reader cannot see, on the map,
that after the zoning step host H3 has been told about the PowerStore port
and not about the PowerMax port, which is the whole reason its later probe
goes nowhere.

This item adds three layers to `FabricView`, all from the trace:

1. **A login ladder** beside every device: four rungs, lit in order:
   address (FLOGI), registered (name server), zoned (in the active zone
   set), session (PLOGI accepted). Targets have no session rung; they
   receive sessions, so their fourth rung counts the hosts logged in to
   them (0, then 1 for the PowerMax port and 2 for the PowerStore port).
2. **The 24-bit address** printed under each device once its first rung
   is lit, as `DD AA PP` hex (domain, area, port), so the FLOGI step
   visibly *gives* something.
3. **A directory card** on each host from the zoning step on: the targets
   the name server returned (`visible_targets(host)`), one line each. On
   the probe step H3's card gains a struck-through `stor-s1` line with a
   small "not in directory" tag, tied by a thin line to the existing
   dashed red refused path.

## Motivation

The twin's hero counter (`framesOutsideZone`, exists to be 0) is a
statement about knowledge as much as enforcement: a properly zoned host
is never even told the other target exists, and the director discards
the frame anyway when a misbehaving host tries. Today the map carries the
enforcement half (red dashed path) and the counters carry the rest as
numbers (`devicesLoggedIn 5/5`, `sessions 3/3`). Drawing the ladder and
the directory makes the per-device state visible where the reader is
already looking, and gives the guided tour something to point at on the
`nameserver`, `zoning` and `probe` beats.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellConnectrixDCX7/frontend/src/components/FabricView.tsx` draws the
  regions from `anatomy.py`, zone dots (`zoneDots`), device-to-blade
  links, the refused frame between the core blades (`blockedPath`) and
  stalled outlines (`stalled`). It takes an `overlay` node, used by
  `App.tsx` for `FlowLayer`.
- `DellConnectrixDCX7/backend/app/engine.py` holds the rule as pure
  functions (`zoned`, `visible_targets`, `deliver`, `transmit`) and the
  cast (`HOSTS`, `TARGETS`, `ZONES`, `PROBE`). `FabricState` carries the
  aggregate counts `devices_logged_in`, `names_registered`,
  `zones_active`, `port_logins` (0 to 5 / 0 to 3), but not which device
  is at which rung, and no addresses.
- The FLOGI step's text already says the accept "assigns a 24-bit Fibre
  Channel address"; no address appears anywhere in the response.
- DCI-148 (In progress, slow drain from credits) touches the same twin's
  backend and adds a `SlowDrainPanel`; this item does not touch either.

## Proposed design

### Backend (additive, optional fields)

Add to `FabricState`, defaulting to empty so every golden stays valid
until regenerated on purpose:

```python
class DeviceRung(CamelModel):
    device: str            # "host-h1"
    rung: int              # 0 none, 1 address, 2 registered, 3 zoned, 4 session
    fcid: str | None       # "01 00 00" once rung >= 1
    sees: list[str] = []   # visible_targets(device) once rung >= 3 (hosts only)
    refused: list[str] = []# targets this device aimed at and was refused (probe step on)

device_rungs: list[DeviceRung] = Field(default_factory=list)
```

Computed in one pure helper, `rungs_for(phase) -> list[DeviceRung]`,
from the existing cast and `visible_targets`, so the card can never
disagree with the zoning rule. Rung by phase: `off`, `boot`, `link` → 0;
`flogi` → 1; `nameserver` → 2; `zoning` → 3; `plogi` and later → 4 for
hosts (targets show the count of hosts with a session to them).

**Addresses.** `fcid(device) = f"{DOMAIN:02X} {area:02X} 00"` with
`DOMAIN = 0x01` and the area equal to the device's port index on its
blade in `anatomy.py`. This is a stated illustration (Fabric OS's
factory domain ID is 1 and a director assigns areas per port, but the
exact area numbering on an ED-DCX7 depends on the addressing mode); the
anatomy note says so in one sentence.

### Frontend

A new pure module `frontend/src/loginGlyphs.ts`:

- `ladder(rung, kind) -> {lit: boolean[4], label: string}`.
- `directoryLines(sees, refused) -> {target, struck}[]`.

`FabricView` gets one optional prop, `rungs?: DeviceRung[]`. When absent
the map is byte-identical to today. When present:

- Ladder: four 0.9 × 0.6 unit bars stacked to the outside of each device
  rectangle, lit in `var(--accent)`, unlit in the kind's stroke at 30 %.
- Address: 1.05-unit monospace text under the device, only when
  `rung >= 1`.
- Directory card: a rounded rectangle 9 × (1.6 × lines + 1) units to the
  left of each host, title "Name server says", one line per target in the
  zone colour (`ZONE_COLORS`), a struck line in `REFUSED` red for each
  refused target.
- In tour mode the card fades with the host's `regionLook` opacity.

## Implementation steps

1. Write `rungs_for` and `fcid` in `engine.py` with tests: rung sequence
   0,0,0,1,2,3,4,... for every host; `sees` equals `visible_targets` for
   every host (`host-h1 → [stor-s1]`, `host-h2 → [stor-s2]`,
   `host-h3 → [stor-s2]`); `refused == ["stor-s1"]` for `host-h3` from
   the `probe` step on and empty for everyone else; addresses unique.
2. Add `device_rungs` to `FabricState`, populate it in `_constant_trace`,
   regenerate the golden, and note the change in the twin's README trace
   section.
3. Mirror the types in `frontend/src/types.ts` (camelCase:
   `deviceRungs`, `fcid`, `sees`, `refused`).
4. Write `loginGlyphs.ts` with Vitest cases for the ladder at each rung
   and the probe step's struck line.
5. Draw the three layers in `FabricView` behind the `rungs` prop and pass
   `state?.deviceRungs` from `App.tsx` on the fabric page and in the tour
   stage.
6. Add a tour beat note on `zoning` ("H3's card lists one array") and on
   `probe` ("the struck line is what it was never told").

## Acceptance criteria

- Without `rungs`, `FabricView` renders exactly as today (snapshot test).
- On the `zoning` step every host card lists exactly its zoned target,
  and the PowerMax port appears on no card but H1's.
- On the `probe` step H3's card shows `stor-s1` struck through and the
  hero counter still reads 0.
- Every device shows its address from the `flogi` step on and never
  before; no two addresses match.
- `npm run build` and the twin's backend tests pass; `check_twins.py`
  stays clean.

## Effort estimate

M (about 4 to 5 hours). The backend helper is small and fully determined
by functions that already exist; most of the time is layout (five devices,
cards that must not collide with the zone dots or the device-to-blade
links at the map's 105 × 75 aspect) and the tour pass.

## Risks

- Cards crowd the left edge at narrow widths; fall back to a one-line
  "sees: S2" tag under the device when the camera is zoomed out.
- The address numbering is illustrative; if a reader compares it with a
  real ED-DCX7 port's FCID it will not match. The anatomy note must say
  so plainly.
- DCI-148 adds `CreditFabricState` fields to the same model; land the two
  in either order but regenerate the golden once.

## Status history

- 2026-12-15: Proposed (catalog run, 00:00 ET slot). Rungs, `sees` and
  `refused` worked from `DellConnectrixDCX7/backend/app/engine.py` on
  `add-ai-factory-twins` (`5f368ec`): `ZONES`, `visible_targets` and
  `PROBE = ("host-h3", "stor-s1", 1)`.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
