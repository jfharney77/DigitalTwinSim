#!/usr/bin/env python3
"""Turn picks off Dell's top-view figures into millimetres, check them, and
write ``server_layouts.json`` for ``server-layouts.html`` (DCI-406).

    python3 scripts/gen_server_layouts.py            # write server_layouts.json
    python3 scripts/gen_server_layouts.py --check    # fail if it is stale or a check fails
    python3 scripts/gen_server_layouts.py --report   # print every part, chain and check

The page draws the PowerEdge R740, R750, R760 and R770 from above at one
scale. Dell publishes the outside of each chassis and the width class of the
power supplies; it does not publish where the parts inside sit. Those were
measured on the top-view figures in Dell's service manuals (read 2026-12-22,
the reference pass on branch ``claude/r7x0-layout-comparison-spec-gjpigr``),
scaled to the published chassis size. The picks below are those pixels. They
are numbers, not pictures: no Dell figure is copied into the repository.

Frame, in mm: x = 0 on the chassis centre line, positive to the right when you
stand at the front; y = 0 at the rack-ear face, positive to the rear. So the
front of a server without a bezel is y = -Za and its rear wall is y = Zb.

Scales. Chassis figures: across = rack-ear span / Xa, along = (front edge to
rear wall) / (Za + Zb), both from Dell's published table. Board figures: the
DIMM socket's published 142 mm, except the R760, whose figure draws the socket
latches open; there the processor spacing taken from its chassis figure is used.
Picks are pixels in the figure as dell.com served it on 2026-12-22 (R740 figures
turned so the front is at the bottom).

Every width and length carries a basis: published (Dell prints it), standard
(fixed by a standard or by Intel for that part), measured (taken off Dell's
figure) or estimate (partly hidden, or seen edge-on). The measurement block is
the reference ``measure.py`` unchanged; what follows it adds the size table,
the basis counts, the figures the page's prose quotes, and the sources with
what each re-reading on 2026-12-26 found.
"""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "server_layouts.json"

# --- measurement (the reference measure.py, unchanged) --------------------------
P, S, M, E = "published", "standard", "measured", "estimate"
SOCKET = 142.0

DELL = {  # Dell's chassis tables: Xa, Xb, Y, Za without bezel, Za with, Zb, Zc
    "R740": (482.0, 434.0, 86.8, 22.0, 35.84, 678.8, 715.5),
    "R750": (482.0, 434.0, 86.8, 22.0, 35.84, 700.7, 736.29),
    "R760": (482.0, 434.0, 86.8, 22.0, 35.84, 700.7, 736.29),
    "R770": (482.0, 434.0, 86.8, 29.89, 30.78, 700.7, 771.62),
}
INFO = {
    "R740": dict(year="14th generation", cpu="Xeon Scalable, LGA3647", dimms=24, ddr="DDR4",
                 pkg=(56.5, 76.0), fit="2.5-inch drive front with a backplane expander, three risers, as Dell draws it"),
    "R750": dict(year="15th generation", cpu="Xeon Scalable, LGA4189", dimms=32, ddr="DDR4",
                 pkg=(56.5, 77.5), fit="2.5-inch drive front, risers 1 to 4, 86 mm power supplies, as Dell draws it"),
    "R760": dict(year="16th generation", cpu="Xeon Scalable, LGA4677", dimms=32, ddr="DDR5",
                 pkg=(56.5, 77.5), fit="two 8-drive backplanes, risers 1 to 4, 86 mm power supplies, as Dell draws it"),
    "R770": dict(year="17th generation", cpu="Xeon 6, LGA4710", dimms=32, ddr="DDR5",
                 pkg=(56.5, 77.5), fit="rear I/O with an E3.S front, risers 1 to 5, 73.5 mm power supplies, as Dell draws it"),
}

# --- picks -------------------------------------------------------------------
CH = {  # chassis figure: ears (l, r), front edge, rear wall, centre line at mid depth
    "R740": dict(ears=(223.3, 870.1), front=1029.0, rear=93.5, cx=550.0,
        cage_rear=847.0, fan_y=(672, 728), fan_x=[280.5, 364.5], fan6_r=816.0, fan3_r=533.6, fan4_l=560.0, fan2_l=365.9,
        dimm_c=None, psu_front=352.6),
    "R750": dict(ears=(106.8, 755.3), front=1079.8, rear=115.0, cx=431.0,
        cage_rear=None, fan_y=(693.0, 773.2), fan_x=[161.8, 245.0], fan6_r=698.7, fan3_r=418.0, fan4_l=444.2, fan2_l=246.7,
        dimm_c=544.1, psu_front=405.8, cpu=(294.6, 568.0)),
    "R760": dict(ears=(97.5, 783.5), front=1116.5, rear=93.1, cx=440.5,
        cage_rear=922.8, fan_y=(707.0, 790.2), fan_x=[156.9, 244.2], fan6_r=722.8, fan3_r=426.0, fan4_l=454.6, fan2_l=246.5,
        dimm_c=567.4, psu_front=408.4, cpu=(296.7, 583.0)),
    "R770": dict(ears=(115.9, 760.2), front=1072.1, rear=105.2, cx=438.0,
        cage_rear=877.7, fan_y=(689.0, 768.6), fan_x=[174.7, 257.0], fan6_r=701.0, fan3_r=427.9, fan4_l=449.2, fan2_l=259.1,
        dimm_c=558.8, psu_front=None, cpu=(305.2, 576.3)),
}
BD = {  # board figure, in half-pixels of the enlarged crop: DIMM socket ends, centre line, blocks, processors, board edges
    "R740": dict(sock=(1108, 1689), blocks=[(86, 301, 6), (659, 1098, 12), (1455, 1670, 6)],
        cpux=[(326, 640), (1120, 1435)], cpuy=(1105, 1537), front=1862, dimm_c=1398.5,
        half=(22, 1718), side_rear=825, stem=[(760, 1195, 205), (1195, 1718, 85)]),
    "R750": dict(sock=(562, 1077), blocks=[(52, 278, 8), (576, 1023, 16), (1317, 1544, 8)],
        cpux=[(286, 567), (1029, 1310)], cpuy=(605, 1000), front=1278, dimm_c=819.5,
        half=(40, 1558), side_rear=530, stem=[(370, 1222, 78)]),
    "R760": dict(sock=None, blocks=[(66, 257, 8), (521, 908, 16), (1160, 1360, 8)],
        cpux=[(270, 512), (912, 1151)], cpuy=(507, 880), front=1117, dimm_c=711.5,
        half=(42, 1379), side_rear=452, stem=[(340, 1083, 62)]),
    "R770": dict(sock=(533, 1013), blocks=[(75, 275, 8), (553, 959, 16), (1233, 1434, 8)],
        cpux=[(278, 544), (961, 1225)], cpuy=(575, 972), front=1267, dimm_c=773.0,
        half=(42, 1463), side_rear=310, stem=[(310, 1195, 50)]),
}
# DIMM socket centres, first to last in the left bank, half-pixels
PITCH = {"R740": (99, 288, 5), "R750": (65, 266, 7), "R760": (76, 246, 7), "R770": (86, 264, 7)}

r = lambda v: int(round(v))

def solve(name):
    Xa, Xb, Y, Za, Zab, Zb, Zc = DELL[name]
    c, b = CH[name], BD[name]
    sx = (c["ears"][1] - c["ears"][0]) / Xa
    sy = (c["front"] - c["rear"]) / (Za + Zb)
    Yd = c["front"] - Za * sy                       # rack-ear face, px
    y = lambda py: (Yd - py) / sy
    x = lambda px: (px - c["cx"]) / sx
    # board scale, half-pixels per mm
    if b["sock"]:
        sb = (b["sock"][1] - b["sock"][0]) / SOCKET
    else:
        ctr = [sum(p) / 2 for p in b["cpux"]]
        sb = (ctr[1] - ctr[0]) / ((c["cpu"][1] - c["cpu"][0]) / sx)
    bc = (b["blocks"][0][0] + b["blocks"][-1][1]) / 2
    off = {"R740": 6.0}.get(name, 0.0)              # memory banks sit right of centre in the R740 photo
    bx = lambda h: (h - bc) / sb + off
    # The R740 fan cage hides the front end of the sockets, so its memory is
    # placed from the processor: chassis pick 531, board offset 19.3 mm.
    dimm = y(531.0) - (b["dimm_c"] - (1174 + 1467) / 2) / sb if name == "R740" else y(c["dimm_c"])
    by = lambda h: dimm + (b["dimm_c"] - h) / sb
    parts = []
    def add(id, kind, label, x0, x1, y0, y1, bw, bl, note="", w=None, l=None, n=1):
        parts.append(dict(id=id, kind=kind, label=label, x0=r(x0), x1=r(x1), y0=r(y0), y1=r(y1),
                          w=w if w is not None else r(x1) - r(x0), l=l if l is not None else r(y1) - r(y0),
                          bw=bw, bl=bl, note=note, n=n))
    # front
    cage = y(c["cage_rear"]) if c["cage_rear"] else y_cage_est
    add("drives", "drives", "Drive bay", -Xb / 2, Xb / 2, -Za, cage, P, M if c["cage_rear"] else E,
        "" if c["cage_rear"] else "A cover hides the rear of the bay in Dell's figure. Taken as equal to the R740 and R760.", w=Xb)
    # fans
    fw = (c["fan_x"][1] - c["fan_x"][0])
    pitch = c["fan2_l"] - c["fan_x"][0]
    fy0, fy1 = y(c["fan_y"][1]), y(c["fan_y"][0])
    lefts = [c["fan_x"][0] + pitch * i for i in range(3)] + [c["fan6_r"] - fw - pitch * i for i in (2, 1, 0)]
    for i, L in enumerate(lefts):
        add(f"fan{i+1}", "fans", f"Fan {i+1}", x(L), x(L + fw), fy0, fy1, M, M, w=r(fw / sx), l=r(fy1) - r(fy0), n=6)
    # board
    side = by(b["side_rear"]); fr = by(b["front"])
    mid = (b["half"][0] + b["half"][1]) / 2
    hx = lambda h: (h - (mid if name != "R740" else bc)) / sb + (off if name == "R740" else 0)
    poly = [(hx(b["half"][0]), fr), (hx(b["half"][0]), side)]
    for (a, z, top) in b["stem"]:
        poly += [(hx(a), side if (a, z, top) == b["stem"][0] else poly[-1][1]), (hx(a), by(top)), (hx(z), by(top))]
    if name != "R740":
        poly += [(poly[-1][0], side), (hx(b["half"][1]), side)]
    poly += [(hx(b["half"][1]), fr)]
    poly = [(r(a), r(z)) for a, z in poly]
    bw, bl = max(p[0] for p in poly) - min(p[0] for p in poly), max(p[1] for p in poly) - min(p[1] for p in poly)
    # processors
    cy = by(sum(b["cpuy"]) / 2)
    cl, cw = (b["cpuy"][1] - b["cpuy"][0]) / sb, None
    for i, (a, z) in enumerate(b["cpux"]):
        num = {"R770": ("0", "1")}.get(name, ("2", "1"))[i]
        add(f"cpu{i}", "cpus", f"CPU {num}", bx(a), bx(z), cy - cl / 2, cy + cl / 2, M, M, n=2)
    # memory
    for i, (a, z, n) in enumerate(b["blocks"]):
        add(f"mem{i}", "memory", f"{n} slots", bx(a), bx(z), dimm - SOCKET / 2, dimm + SOCKET / 2, M, S, l=142, n=n)
    # power supplies
    if name == "R740":
        pf = y(c["psu_front"])
        # rear view: units 90.2 mm apart, inner edge 34 mm left of centre
        add("psu0", "psus", "PSU", -211, -125, pf, Zb, M, M, n=2); add("psu1", "psus", "PSU", -120, -34, pf, Zb, M, M, n=2)
    elif name == "R770":
        pf = Zb - 185
        for i, (a, z) in enumerate(((160.2, 261.7), (620.5, 721.4))):
            m = x((a + z) / 2) + (438.0 - 440.2) / sx * 1    # figure 1 centre line is 440.2
            add(f"psu{i}", "psus", f"PSU {2-i}", m - 73.5 / 2, m + 73.5 / 2, pf, Zb, P, S, w=73.5, l=185, n=2)
    else:
        pf = y(c["psu_front"])
        for i, m in enumerate((-164, 164)):
            add(f"psu{i}", "psus", f"PSU {2-i}", m - 43, m + 43, pf, Zb, P, M, w=86, n=2)
    # risers
    R = {"R740": [("Riser 3", -213.5, -90.8, 396), ("Riser 2", -50, 74, 396), ("Riser 1", 83.3, 211, 336)],
         "R750": [("Riser 4", 138, 314, 390), ("Riser 3", 345, 514, 390), ("Riser 1", 557, 726, 390)],
         "R760": [("Riser 4", 136.5, 317.8, 410), ("Riser 3", 349.7, 527.7, 410), ("Riser 1", 569, 746.4, 410)],
         "R770": [("Riser 5", 155.5, 327.4, 410), ("Riser 3", 344, 515.4, 410), ("Riser 1", 550, 715, 410)]}[name]
    for i, (lab, a, z, f) in enumerate(R):
        if name == "R740": x0, x1 = a, z
        elif name == "R750": x0, x1 = (a - 432) / sx, (z - 432) / sx
        else: x0, x1 = x(a), x(z)
        rl = (f - c["rear"]) / sy if name != "R750" else (390 - 86) / sy
        x0, x1 = max(x0, -217), min(x1, 217)
        add(f"riser{i}", "risers", lab, x0, x1, Zb - rl, Zb, M, M, n=3)
    # network card
    if name == "R740":
        add("net", "network", "Network card", x(539), x(660.7), y(238), y(107), E, M,
            "Dell's own daughter card. Riser 2 covers its right edge in the photo, so the width is an estimate.")
    else:
        nc = {"R750": 856.5, "R760": 759.0, "R770": 463.0}[name]
        m = (nc - mid) / sb
        add("net", "network", "OCP 3.0 card", m - 38, m + 38, Zb - 115, Zb, S, S, w=76, l=115)
    # boot
    if name == "R750": add("boot", "boot", "Boot (BOSS)", (514 - 432) / sx, (557 - 432) / sx, Zb - (297 - 86) / sy, Zb, M, M)
    if name == "R760": add("boot", "boot", "Boot (BOSS)", x(527.7), x(566.7), Zb - (314.6 - c["rear"]) / sy, Zb, M, M)
    # RAID card
    if name == "R740":
        add("raid", "raid", "RAID card", x(664.5), x(808), y(431.7), y(341.7), M, M)
    if name == "R760":
        add("raid", "raid", "RAID card", x(180.5), x(334.3), y(914), y(804.5), E, E,
            "Mounted behind the left backplane. A flat cable crosses it in the figure, so both sizes are estimates.")
    # backplane
    if name == "R740":
        add("bp0", "backplane", "Backplane", x(265), x(648.7), cage, cage + 3, M, E, "A board seen edge-on, so its thickness is an estimate.")
    if name == "R760":
        for i, (a, z) in enumerate(((138, 340), (543.5, 746.5))):
            add(f"bp{i}", "backplane", "Backplane", x(a), x(z), cage, cage + 3, M, E, "Two boards seen edge-on, so their thickness is an estimate.", n=2)
    if name == "R770":
        add("bp0", "backplane", "Backplane module", x(325.8), x(437.8), cage, y(813.8), M, M,
            "Only the part behind the drive bay shows in the figure.")
    # rear I/O or management card, from its board connector to the rear wall
    G = {"R750": (436, 668, 42), "R760": (406, 585, 27), "R770": (920, 1165, 18)}.get(name)
    if G:
        add("mgmt", "mgmt", "Management card" if name == "R770" else "Rear I/O card", hx(G[0]), hx(G[1]), by(G[2]), Zb, M, M,
            "Width of its board connector, and the distance from there to the rear wall. The card itself is hidden.")

    parts.insert(0, dict(id="board", kind="board", label="System board", x0=min(p[0] for p in poly), x1=max(p[0] for p in poly),
                         y0=min(p[1] for p in poly), y1=max(p[1] for p in poly), w=bw, l=bl, bw=M, bl=M, n=1, poly=poly,
                         note="Longest and widest points of the board outline."))
    get = lambda k: [p for p in parts if p["kind"] == k]
    f1, mem, cpu, psu = get("fans"), get("memory"), get("cpus"), get("psus")
    dr = get("drives")[0]
    front, rear = -r(Za), r(Zb)
    left = -217
    depth = [("part", "Drive bay", front, dr["y1"], dr["bl"]), ("gap", "Drive bay to fans", dr["y1"], f1[0]["y0"], dr["bl"]),
             ("part", "Fans", f1[0]["y0"], f1[0]["y1"], M), ("gap", "Fans to memory", f1[0]["y1"], mem[0]["y0"], M),
             ("part", "Memory", mem[0]["y0"], mem[0]["y1"], S), ("gap", "Memory to power supply", mem[0]["y1"], psu[0]["y0"], M),
             ("part", "Power supply", psu[0]["y0"], rear, psu[0]["bl"])]
    seq = [("Memory", mem[0]), ("CPU", cpu[0]), ("Memory", mem[1]), ("CPU", cpu[1]), ("Memory", mem[2])]
    width, at = [], left
    for lab, p in seq:
        width.append(("gap", "Side" if at == left else "Processor to memory", at, p["x0"], M))
        width.append(("part", lab, p["x0"], p["x1"], M)); at = p["x1"]
    width.append(("gap", "Side", at, 217, M))
    ph = [f1[i + 1]["x0"] - f1[i]["x0"] for i in (0, 1, 3, 4)]
    a, z, n = PITCH[name]
    gaps = dict(
        drives_fans=depth[1][3] - depth[1][2], fans_mem=depth[3][3] - depth[3][2], mem_psu=depth[5][3] - depth[5][2],
        mem_pitch=round((z - a) / n / sb, 1), cpu_cpu=r(sum(b["cpux"][1]) / 2 / sb - sum(b["cpux"][0]) / 2 / sb),
        cpu_mem=round(sum(q[0] - p for p, q in zip([b["blocks"][0][1], b["cpux"][0][1], b["blocks"][1][1], b["cpux"][1][1]],
                      [b["cpux"][0], b["blocks"][1], b["cpux"][1], b["blocks"][2]])) / 4 / sb, 1),
        side=round((width[0][3] - width[0][2] + width[-1][3] - width[-1][2]) / 2, 1),
        fan_mid=r((c["fan4_l"] - c["fan3_r"]) / sx), psu_psu=psu[1]["x0"] - psu[0]["x1"],
        psu_handle=round(Zc - Zb, 1))
    checks = dict(sx=round(sx, 4), sy=round(sy, 4), across_vs_along_pct=round(100 * (sx / sy - 1), 1),
                  cpu_spacing_chassis=round((c["cpu"][1] - c["cpu"][0]) / sx, 1) if "cpu" in c else round((687 - 427) / sx, 1),
                  cpu_spacing_board=round((sum(b["cpux"][1]) - sum(b["cpux"][0])) / 2 / sb, 1),
                  board_scale_from="socket" if b["sock"] else "chassis figure")
    return dict(name=name, **INFO[name], Xa=Xa, Xb=Xb, Y=Y, Za=Za, Zab=Zab, Zb=Zb, Zc=Zc,
                parts=parts, depth=depth, width=width, gaps=gaps, checks=checks)

y_cage_est = 0.0
bay = lambda s: next(p for p in s["parts"] if p["kind"] == "drives")["y1"]
A, C = solve("R740"), solve("R760")
y_cage_est = (bay(A) + bay(C)) / 2
out = [A, solve("R750"), C, solve("R770")]

SERVERS = out

# --- checks ----------------------------------------------------------------------
TOLERANCE_MM = 5          # how far a measured size can be trusted
SCALE_LIMIT_PCT = 1.5     # across and along scales of one figure
SPACING_LIMIT_MM = 3.0    # processor spacing, chassis figure against board figure


def problems(servers: list[dict]) -> list[str]:
    bad = []
    for s in servers:
        n = s["name"]
        tot = sum(q[3] - q[2] for q in s["depth"]); want = r(s["Za"]) + r(s["Zb"])
        if tot != want: bad.append(f"{n}: depth chain {tot} != {want}")
        if abs(tot - (s["Za"] + s["Zb"])) > 1: bad.append(f"{n}: depth rounding")
        if sum(q[3] - q[2] for q in s["width"]) != s["Xb"]: bad.append(f"{n}: width chain")
        for q in s["depth"] + s["width"]:
            if q[3] < q[2]: bad.append(f"{n}: negative {q}")
        for p in s["parts"]:
            if p["x0"] < -219 or p["x1"] > 219 or p["y1"] > r(s["Zb"]) or p["y0"] < -r(s["Za"]):
                bad.append(f"{n}: {p['label']} outside chassis {p['x0'], p['x1'], p['y0'], p['y1']}")
        for k in ("fans", "cpus", "memory", "psus"):
            q = sorted((p for p in s["parts"] if p["kind"] == k), key=lambda p: p["x0"])
            for a, z in zip(q, q[1:]):
                if z["x0"] < a["x1"]: bad.append(f"{n}: {k} overlap")
        if sum(p["n"] for p in s["parts"] if p["kind"] == "memory") != s["dimms"]: bad.append(f"{n}: DIMM count")
        c = s["checks"]
        if abs(c["across_vs_along_pct"]) > SCALE_LIMIT_PCT: bad.append(f"{n}: scales differ {c['across_vs_along_pct']} %")
        if abs(c["cpu_spacing_chassis"] - c["cpu_spacing_board"]) > SPACING_LIMIT_MM: bad.append(f"{n}: CPU spacing {c}")
    return bad


# --- the size table the page prints, and its basis counts --------------------------
#: (kind, index, row label). "pkg" is the processor package, from each server's pkg.
TABLE = [("drives", 0, "Drive bay"), ("backplane", 0, "Backplane"), ("raid", 0, "RAID card"),
         ("fans", 0, "Fan, one of six"), ("board", 0, "System board"), ("cpus", 0, "Processor socket frame"),
         ("pkg", 0, "Processor package"), ("memory", 0, "Outer memory bank"), ("memory", 1, "Middle memory bank"),
         ("risers", 0, "Left riser"), ("risers", 1, "Middle riser"), ("risers", 2, "Right riser"),
         ("network", 0, "Network card"), ("mgmt", 0, "Rear I/O or management card"),
         ("boot", 0, "Boot drive slot (BOSS)"), ("psus", 0, "Power supply, one of two")]


def basis_counts(servers: list[dict]) -> dict:
    cnt = {P: 0, S: 0, M: 0, E: 0}
    for kind, i, _ in TABLE:
        for s in servers:
            if kind == "pkg":
                cnt[S] += 2
                continue
            ps = [p for p in s["parts"] if p["kind"] == kind]
            if i < len(ps):
                cnt[ps[i]["bw"]] += 1
                cnt[ps[i]["bl"]] += 1
    return cnt


# --- figures the page's prose quotes (so nothing numeric is typed into the markup) --
NOTES = {
    "tolerance_mm": TOLERANCE_MM,
    "scale_limit_pct": SCALE_LIMIT_PCT,
    "spacing_limit_mm": SPACING_LIMIT_MM,
    # The R760 figure draws its memory latches open; measured slot length there.
    "r760_open_latch_mm": 158,
    # The R770 supply as measured on Dell's figure, before the standard size is used.
    # Width from the picks above; the length was read in the reference pass.
    "r770_psu_measured_mm": [r((261.7 - 160.2) / ((760.2 - 115.9) / 482.0)), 186],
    # A frame-to-memory gap under this is finer than the method can rank.
    "rank_floor_mm": 3,
    # R770 front-to-rack-ear distance with front I/O (Dell's table), not drawn.
    "r770_front_io_za_mm": 42.9,
}

# --- sources: what each re-reading on 2026-12-26 found ---------------------------
MAN = "https://www.dell.com/support/manuals/en-us/"
READ, REFUSED, MOVED = "read 2026-12-26", "refused (HTTP 403) on 2026-12-26", "not found (HTTP 404) on 2026-12-26"
SOURCES = [
    ("Dell R740 owner's manual, chassis dimensions", "https://downloads.dell.com/topicspdf/poweredge-r740_Owners-Manual2_en-us.pdf", MOVED,
     "R740 chassis table, quoted from the 2026-12-22 reading"),
    ("Dell R740 service manual, inside view", MAN + "poweredge-r740/per740_ism_pub/inside-the-system?guid=guid-f95c16ad-8559-4dbe-96aa-f2c61da09fe0&lang=en-us", REFUSED,
     "R740 picks, taken on 2026-12-22"),
    ("Dell R740 service manual, system board", MAN + "poweredge-r740/per740_ism_pub/system-board-jumpers-and-connectors?guid=guid-7233c18e-b255-4620-be3d-c1a348083558&lang=en-us", REFUSED,
     "R740 board picks, taken on 2026-12-22"),
    ("Dell R740 service manual, back view (supply and riser widths)", MAN + "poweredge-r740/per740_ism_pub/back-view-of-the-system?guid=guid-bee3e90b-23bd-49b1-aec4-5dfe990215ef&lang=en-us", REFUSED,
     "R740 supply and riser picks, taken on 2026-12-22"),
    ("Dell R750 technical guide, chassis and supply sizes", "https://i.dell.com/sites/csdocuments/product_docs/en/poweredge-r750-technical-guide.pdf", READ,
     "R750 chassis table (Table 14: 482, 434, 86.8, 35.84, 22, 700.7, 736.29 mm) and the 60 mm and 86 mm supply classes (Table 18)"),
    ("Dell R750 service manual, inside view", MAN + "poweredge-r750/per750_ism_pub/inside-the-system?guid=guid-86215914-c63d-48ee-9978-9eb22ee2149c&lang=en-us", REFUSED,
     "R750 picks, taken on 2026-12-22"),
    ("Dell R750 service manual, system board", MAN + "poweredge-r750/per750_ism_pub/system-board-connectors?guid=guid-f1535fb9-217b-498a-86eb-cb07394c704e&lang=en-us", REFUSED,
     "R750 board picks, taken on 2026-12-22"),
    ("Dell R760 technical guide, chassis and supply sizes", "https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r760-technical-guide.pdf", REFUSED,
     "R760 chassis table and 86 mm supply class, quoted from the 2026-12-22 reading"),
    ("Dell R760 service manual, inside view", MAN + "poweredge-r760/per760_ism_pub/inside-the-system?guid=guid-043d9f52-a16e-4494-a65a-128c47fd4ea4&lang=en-us", REFUSED,
     "R760 picks, taken on 2026-12-22"),
    ("Dell R760 service manual, system board", MAN + "poweredge-r760/per760_ism_pub/system-board-jumpers-and-connectors?guid=guid-b4217ed5-a742-4733-92bc-a58a6a25cbc8&lang=en-us", REFUSED,
     "R760 board picks, taken on 2026-12-22"),
    ("Dell R770 service manual, chassis dimensions", MAN + "poweredge-r770/r770_ism_pub/chassis-dimensions?guid=guid-d0d91829-2483-4a5a-a4bd-8c0de309610e&lang=en-us", REFUSED,
     "R770 chassis table, quoted from the 2026-12-22 reading"),
    ("Dell R770 technical guide, supply sizes", "https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r770-technical-guide.pdf", REFUSED,
     "R770 73.5 mm supply class, quoted from the 2026-12-22 reading"),
    ("Dell R770 service manual, inside view", MAN + "poweredge-r770/r770_ism_pub/system-configurations-inside-view-for-poweredge-r770-system?guid=guid-553209fb-79c0-4720-8f1b-bb07ce1bf3de&lang=en-us", REFUSED,
     "R770 picks, taken on 2026-12-22"),
    ("Dell R770 service manual, system board", MAN + "poweredge-r770/r770_ism_pub/system-board-connectors-and-dip-switches?guid=guid-c7bf0ba3-8947-4f90-bd81-824972fdb05a&lang=en-us", REFUSED,
     "R770 board picks, taken on 2026-12-22"),
    ("Amphenol, DDR4 and DDR5 memory sockets (142 mm)", "https://cdn.amphenol-cs.com/media/wysiwyg/files/documentation/customerpresentation/ddr5_productpresentation.pdf", REFUSED,
     "142 mm socket length, quoted from the 2026-12-22 reading"),
    ("Open Compute Project, OCP NIC 3.0 (76 × 115 mm)", "https://www.opencompute.org/documents/ocp-nic-3-0-r1v00-20191219a-tn-no-cb-pdf/", READ,
     "SFF card 76 mm × 115 mm (Table 3)"),
    ("Open Compute Project, M-CRPS power supply (73.5 × 185 mm)", "https://www.opencompute.org/documents/m-crps-r1-v1p0-rc4-pdf/", READ,
     "185 mm × 73.5 mm form factor"),
    ("Intel, processor package size: LGA3647", "https://www.intel.com/content/www/us/en/products/sku/193391/intel-xeon-gold-5215-processor-13-75m-cache-2-50-ghz/specifications.html", REFUSED,
     "R740 package, quoted from the 2026-12-22 reading"),
    ("Intel, LGA4189", "https://www.intel.com/content/www/us/en/products/sku/212458/intel-xeon-gold-6330-processor-42m-cache-2-00-ghz/specifications.html", REFUSED,
     "R750 package, quoted from the 2026-12-22 reading"),
    ("Intel, LGA4677", "https://www.intel.com/content/www/us/en/products/sku/231737/intel-xeon-gold-6430-processor-60m-cache-2-10-ghz/specifications.html", REFUSED,
     "R760 package, quoted from the 2026-12-22 reading"),
    ("Intel, LGA4710", "https://www.intel.com/content/www/us/en/products/sku/241836/intel-xeon-6760p-processor-320m-cache-2-20-ghz/specifications.html", REFUSED,
     "R770 package, quoted from the 2026-12-22 reading"),
]
#: Which server's chassis table was re-read on 2026-12-26.
CHASSIS_REREAD = {"R740": False, "R750": True, "R760": False, "R770": False}


def render() -> str:
    servers = [dict(s, chassis_reread=CHASSIS_REREAD[s["name"]]) for s in SERVERS]
    data = {
        "about": "Written by scripts/gen_server_layouts.py for server-layouts.html (DCI-406). Origin: chassis centre line at the rack-ear face, x to the right, y to the rear, mm.",
        "measured": "2026-12-22",
        "reread": "2026-12-26",
        "basis": {P: "Dell prints it", S: "fixed by a standard or by Intel for that part",
                  M: "taken off Dell's top-view figure, scaled to the published chassis", E: "partly hidden in the figure, or seen edge-on"},
        "servers": servers,
        "table": [list(t) for t in TABLE],
        "counts": basis_counts(SERVERS),
        "chassis_values": 7 * len(SERVERS),
        "notes": NOTES,
        "sources": [dict(title=t, url=u, status=st, settles=w) for t, u, st, w in SOURCES],
    }
    return json.dumps(data, indent=1, ensure_ascii=False) + "\n"


def main(argv: list[str]) -> int:
    bad = problems(SERVERS)
    if "--report" in argv:
        for s in SERVERS:
            print(s["name"], s["checks"]); print("  gaps", s["gaps"])
            print("  depth", [(q[1], q[3] - q[2]) for q in s["depth"]]); print("  width", [(q[1], q[3] - q[2]) for q in s["width"]])
            for p in s["parts"]: print("   ", p["label"], p["w"], "x", p["l"], (p["x0"], p["x1"], p["y0"], p["y1"]))
        print("counts", basis_counts(SERVERS))
        print("\n".join(bad) or "all checks pass")
        return 1 if bad else 0
    if bad:
        print("\n".join(bad))
        return 1
    text = render()
    if "--check" in argv:
        if not OUT.is_file() or OUT.read_text(encoding="utf-8") != text:
            print("server_layouts.json is stale: run python3 scripts/gen_server_layouts.py")
            return 1
        print("server_layouts.json is current and every check passes")
        return 0
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
