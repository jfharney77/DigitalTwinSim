# DCI-239 Bits per fronthaul link in DellPowerEdgeXR8720t: an O-RAN split 7.2x estimate puts one 100 MHz spatial stream at about 1.76 Gb/s with 9-bit block floating point, so a 4-stream radio uses about 28 % of a 25 GbE port and the twin's one-port-per-radio rule is set by ports, not bandwidth, while a 16-layer massive-MIMO radio needs about 28.1 Gb/s and two ports, or one port at 7-bit compression (about 22 Gb/s)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-12

## Summary

DellPowerEdgeXR8720t counts what a cell site needs with
`servers_needed(site, sled)`: enough ports (one fronthaul link per
radio, `radios_per_sector = 6`) and enough cores. It never asks
whether one 25 GbE port can carry one radio's traffic, so the rule
"one link per radio" is an assumption the twin cannot check. This item
adds a fronthaul bandwidth model and uses it to check the rule, and to
show where it breaks.

The estimate (numerology from 3GPP NR; the split and compression
format from O-RAN's 7.2x fronthaul; overhead and bit widths are this
item's assumptions):

- A 100 MHz carrier at 30 kHz subcarrier spacing has 273 resource
  blocks, 3,276 subcarriers, and 28,000 OFDM symbols a second.
- Each subcarrier sends an I and a Q sample. With 9-bit block floating
  point and a 4-bit exponent per resource block, one spatial stream is
  (3,276 × 2 × 9 + 273 × 4) bits × 28,000 / s = **1.682 Gb/s**; with
  about 4.4 % of Ethernet, eCPRI and section-header overhead, **1.76 Gb/s**
  on the wire, at full load in every symbol.

| Radio | Streams on the link | 9-bit BFP | Share of 25 GbE | 7-bit BFP |
|---|---|---|---|---|
| 4T4R (4 receive, up to 4 layers) | 4 | 7.03 Gb/s | 28 % | 5.49 Gb/s |
| 8 layers (massive MIMO, beamformed in the radio) | 8 | 14.05 Gb/s | 56 % | 10.98 Gb/s |
| 16 layers | 16 | 28.10 Gb/s | 112 % | 21.97 Gb/s (88 %) |

For the twin's site of 4-stream radios, one port per radio is right,
and for a reason the twin should state: the sled runs out of ports
long before it runs out of bandwidth. For a 16-layer radio the rule
fails at 9 bits: it needs two ports, which changes the site's port
count and so `servers_needed`, or a lower bit width, which costs
signal quality the twin can only name, not model.

## Motivation

- The hero counter `serversPerSite` rests on `ports_needed()`. If one
  link cannot carry one radio, the port count is wrong.
- Fronthaul bandwidth is why the DU must sit close to the radio and
  why compression exists; the twin explains timing (`timing` phases,
  DCI-144 holdover) but not volume.
- The calculation is short, checkable, and taught nowhere else in the
  repo (no catalog item or twin mentions eCPRI, resource blocks or 7.2x).

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellPowerEdgeXR8720t/backend/app/engine.py`: `SLED` (24 SFP28 ports
  at 25 GbE, from Dell), `SITE` (3 sectors × 6 radios, 2 transport
  ports, 16 cores per sector, 6 shared; "none of these is a Dell
  figure"), `fronthaul_ports_needed()`, `ports_needed()`,
  `cores_needed()`, `servers_needed()`.
- `CellSiteState` carries `fronthaulLinksUp` (0 → 18) and
  `sectorsOnAir`, but no traffic figure.
- No carrier bandwidth, layer count or compression anywhere.

## Proposed design

1. **`fronthaul.py`** (pure):
   `stream_gbps(bw_mhz, scs_khz, bfp_bits, exp_bits=4, overhead=0.044)`
   from the PRB count (a small table of 3GPP's maximum resource blocks
   by bandwidth and spacing, sourced); `radio_gbps(streams, ...)`;
   `ports_for(radio_gbps, port_gbps=25, max_util=0.9)`.
2. **`SITE` gains** `carrier_mhz` (100), `streams_per_radio` (4) and
   `bfp_bits` (9), all labelled illustrative. `fronthaul_ports_needed`
   becomes the sum of `ports_for(...)` per radio, which equals today's
   18 for the twin's site, so the trace and its golden digest do not
   change.
3. **New field** `fronthaulPeakGbps` on the `fronthaul` and `onair`
   steps (7.03 per radio, 126.5 for the site), and a counter showing the
   busiest port's share (28 %).
4. **Use case "A massive-MIMO sector"**: one sector with three
   16-layer radios: 6 ports at 9 bits or 3 at 7 bits, and what that does
   to `servers_needed` for a three-sector site (port-bound at 9 bits).
5. Copy: say plainly that these are full-load peaks; real traffic is
   lower when the cell is not busy, but fronthaul is sized for the peak
   because a late symbol is lost.

## Implementation steps

1. Source the PRB table from 3GPP TS 38.101-1 and the 7.2x
   compression header sizes from the O-RAN fronthaul specification;
   record both in `sources.json` with read dates.
2. Write `fronthaul.py` and its tests, pinning 1.682 Gb/s raw at
   9 bits, 1.498 at 8, 1.315 at 7, and the table above to 0.01 Gb/s.
3. Add the `SITE` fields and the new `fronthaul_ports_needed`, with a
   test that the default site still needs 18 fronthaul ports and one
   sled, and the golden digest unchanged.
4. Add `fronthaulPeakGbps`, the counter, and the use case.

## Acceptance criteria

- The default trace is byte-identical except for the new field.
- `ports_for` returns 1 for a 4-stream radio and 2 for a 16-layer
  radio at 9 bits, 1 at 7 bits.
- Every constant is sourced or labelled illustrative.
- The copy says the bandwidth is a full-load estimate and names the
  compression trade without inventing a quality figure.

## Effort estimate with reasoning

M (about 4 to 5 hours): one small pure module with a sourced table,
a refactor of one counting function that keeps the trace unchanged,
one field and one use case.

## Risks

- O-RAN allows several compression methods and bit widths, and
  vendors choose; 9-bit block floating point is a common choice, not
  the only one. Make it a parameter.
- Uplink and downlink differ (receive antennas versus transmit
  layers, and category A versus B radios). The twin should model the
  larger direction and say which.
- The 4.4 % overhead assumes about 1,500-byte frames; jumbo frames
  lower it. Label it.

## Status history

- 2026-12-12: Proposed (04:00 ET slot). `engine.py` (`SLED`, `SITE`,
  the counting functions) and the README read on
  `add-ai-factory-twins` `5f368ec`. The bandwidth table is this item's
  own estimate.
- 2026-12-12: Approved. John wrote "approve all" in the channel at
  17:03 UTC on 2026-12-12, in reply to the 08:00 ET slot report,
  covering every item then marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
