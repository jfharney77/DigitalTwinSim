"""One mount record per monitor: weight without the stand, VESA pattern, source.

A monitor arm, a wall mount and a desk-load question all need the same two
facts about a monitor: how much the panel weighs once the stand is off, and
which VESA hole pattern is on its back. Until December 2026 no monitor twin
carried either (DCI-405). This module holds the type, the records that were
read, and two small questions asked of them:

    from twinkit import mount

    m = mount.RECORDS["U2724D"]
    m.panel_kg                                  # 4.49
    mount.fits_vesa(m, (100, 100))              # True
    mount.in_range(m, 2.2, 10.0)                # True

Rules:

* **A figure is in a record only if it is on the page the record cites.**
  ``source_url`` is the address actually fetched and ``read_on`` the day.
  ``printed`` holds the page's own words, so the record can be checked
  against the page without trusting a conversion.
* **``None`` is never a guess.** ``with_stand_kg`` or ``vesa_mm`` is ``None``
  when the page that was read does not state it. That is not the same as
  "cannot be mounted", and nothing here says so: :func:`fits_vesa` answers
  ``None`` ("not stated") for such a record, not ``False``.
* **Kilograms are the page's where it prints them.** Several Dell pages print
  pounds only. Those records carry ``kg_converted=True`` and the kilograms
  are pounds x 0.45359237, rounded to 0.01 kg.
* **A monitor can list several VESA patterns.** ``vesa_mm`` is a tuple of
  (width, height) pairs in millimetres, every one the page lists, in the
  page's order.
* **The source must be Dell's.** :func:`problems` refuses a record whose
  source is not on dell.com or delltechnologies.com, whose panel weighs more
  than panel plus stand, or whose weight is not positive.

Each monitor twin maps its own profile ids to these records in its
``backend/app/mount.py`` (``MOUNTS``), and ``twinkit/tests/test_mount_records.py``
walks every twin to see that it does.

Pure: no I/O, no clock, no randomness. It imports only ``dataclasses``,
``datetime`` and ``typing``, so an engine may import it and still pass
``assert_engine_is_pure``.
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass
from datetime import date
from typing import Optional

#: Exact, by definition of the international avoirdupois pound.
KG_PER_LB = 0.45359237

#: Hosts a mount record may cite. A subdomain of either counts.
DELL_HOSTS = ("dell.com", "delltechnologies.com")

Vesa = tuple[int, int]


def lb_to_kg(lb: float) -> float:
    """Pounds to kilograms, rounded to the 0.01 kg Dell's pages print."""
    return round(lb * KG_PER_LB, 2)


@dataclass(frozen=True)
class MountSpec:
    #: Weight of the monitor head alone, kg: no stand, no cables.
    panel_kg: float
    #: Weight with the stand (some pages add "and cables"), kg; None when the
    #: page read does not state it.
    with_stand_kg: Optional[float]
    #: Every VESA pattern the page lists, (width, height) in mm; None when the
    #: page read does not state one.
    vesa_mm: Optional[tuple[Vesa, ...]]
    #: The address that was fetched.
    source_url: str
    #: The day it was fetched.
    read_on: date
    #: Dell's model number, e.g. "U2724D".
    model: str = ""
    #: Diagonal as the same page prints it, inches; None when not on the page.
    diagonal_in: Optional[float] = None
    #: The page's own words for the weights and the pattern.
    printed: str = ""
    #: True when the page prints pounds only and the kilograms were converted.
    kg_converted: bool = False


def host_of(url: str) -> str:
    """The host of an http(s) address, lower case, without a port."""
    rest = url.split("://", 1)[1] if "://" in url else ""
    return rest.split("/", 1)[0].split("@")[-1].split(":", 1)[0].lower()


def is_dell_source(url: str) -> bool:
    if not url.startswith("https://"):
        return False
    host = host_of(url)
    return any(host == h or host.endswith("." + h) for h in DELL_HOSTS)


def problems(spec: MountSpec) -> list[str]:
    """What is wrong with a record; an empty list when nothing is."""
    out: list[str] = []
    if not isinstance(spec, MountSpec):
        return [f"not a MountSpec: {spec!r}"]
    if not (isinstance(spec.panel_kg, (int, float)) and spec.panel_kg > 0):
        out.append(f"panel_kg must be a positive number, got {spec.panel_kg!r}")
    if spec.with_stand_kg is not None:
        if not spec.with_stand_kg > 0:
            out.append(f"with_stand_kg must be positive or None, got {spec.with_stand_kg!r}")
        elif isinstance(spec.panel_kg, (int, float)) and spec.panel_kg > spec.with_stand_kg:
            out.append(
                f"panel_kg {spec.panel_kg} is more than with_stand_kg {spec.with_stand_kg}"
            )
    if spec.vesa_mm is not None:
        if not spec.vesa_mm:
            out.append("vesa_mm is empty; use None when the page states no pattern")
        for pattern in spec.vesa_mm:
            if not (len(pattern) == 2 and all(isinstance(v, int) and v > 0 for v in pattern)):
                out.append(f"vesa_mm pattern {pattern!r} is not two positive integers")
    if not is_dell_source(spec.source_url):
        out.append(
            f"source {spec.source_url!r} is not an https address on "
            + " or ".join(DELL_HOSTS)
        )
    if not isinstance(spec.read_on, date):
        out.append(f"read_on must be a date, got {spec.read_on!r}")
    return out


def fits_vesa(spec: MountSpec, plate_mm: Vesa) -> Optional[bool]:
    """Does the monitor list the plate's pattern? None when it lists none."""
    if spec.vesa_mm is None:
        return None
    return tuple(plate_mm) in spec.vesa_mm


def in_range(spec: MountSpec, lo_kg: float, hi_kg: float) -> bool:
    """Is the panel's weight inside [lo_kg, hi_kg], ends included?"""
    return lo_kg <= spec.panel_kg <= hi_kg


_SHOP = "https://www.dell.com/en-us/shop/"
_READ = date(2026, 12, 17)
_V100 = ((100, 100),)


def _lb(model: str, slug: str, diagonal: float, panel_lb: float,
        stand_lb: Optional[float], vesa: Optional[tuple[Vesa, ...]], printed: str) -> MountSpec:
    return MountSpec(
        panel_kg=lb_to_kg(panel_lb),
        with_stand_kg=None if stand_lb is None else lb_to_kg(stand_lb),
        vesa_mm=vesa, source_url=_SHOP + slug, read_on=_READ, model=model,
        diagonal_in=diagonal, printed=printed, kg_converted=True,
    )


def _kg(model: str, slug: str, diagonal: float, panel_kg: float, stand_kg: float,
        vesa: tuple[Vesa, ...], printed: str) -> MountSpec:
    return MountSpec(
        panel_kg=panel_kg, with_stand_kg=stand_kg, vesa_mm=vesa,
        source_url=_SHOP + slug, read_on=_READ, model=model,
        diagonal_in=diagonal, printed=printed,
    )


#: Dell model number -> its record. Every row was read from Dell's US product
#: page on 2026-12-17, except the rows that carry their own ``read_on``
#: (U4924DW, AW2725Q and AW2725D, read on 2026-12-18; AW2525HM, S3425DW, U3224KB and U3425WE on 2026-12-19); the address is the one
#: the request ended on.
RECORDS: dict[str, MountSpec] = {
    r.model: r
    for r in (
        _lb(
            "U2724D", "monitors/apd/dell-ultrasharp-27-monitor-u2724d/u2724d_monitor/-",
            27.0, 9.90, 14.46, _V100,
            "Weight (Approximate) 9.90 lb; Weight with Stand (Approximate) 14.46 lb; "
            "VESA Mount Standard 100 x 100; Diagonal Size 27\"",
        ),
        _lb(
            "U2723QE",
            "dell-ultrasharp-27-4k-usb-c-hub-monitor-u2723qe/apd/210-bdpf/monitors-monitor-accessories",
            27.0, 9.9, 14.64, _V100,
            "Without stand - weight: 9.9 lbs; Weight 14.64 lbs (with stand; the details "
            "line says 14.6 lbs); VESA Mounting Interface 100 x 100 mm; Diagonal Size 27\"",
        ),
        _lb(
            "UP3221Q",
            "dell-ultrasharp-32-hdr-premiercolor-monitor-up3221q/apd/210-ayci/monitors-monitor-accessories",
            31.5, 24.9, None, None,
            "Without stand - width: 28.1 in - depth: 3 in - height: 17.2 in - weight: "
            "24.9 lbs; the with-stand line gives no weight and the page names no VESA "
            "pattern; Diagonal Size 31.5\"",
        ),
        _kg(
            "U4025QW",
            "monitors/apd/dell-ultrasharp-40-curved-thunderbolttm-hub-monitor-u4025qw/u4025qw_monitor/-",
            39.7, 8.35, 12.22, _V100,
            "Weight without stand and cables: 18.41 lb (8.35 kg); Weight with stand and "
            "cables: 26.94 lb (12.22 kg); VESA Mount Standard 100 x 100; Diagonal Size 39.7\"",
        ),
        _kg(
            "U2725QE",
            "monitors/apd/dell-ultrasharp-27-4k-thunderbolt-hub-monitor-u2725qe/u2725qe_monitor/-",
            27.0, 5.22, 7.06, _V100,
            "Without stand and cables: 11.51 lbs (5.22 kg); With stand and cables: "
            "15.56 lbs (7.06 kg); VESA Mount Standard 100 x 100; Diagonal Size 27\"",
        ),
        _kg(
            "U3225QE",
            "monitors/apd/dell-ultrasharp-32-4k-thunderbolt-hub-monitor-u3225qe/u3225qe_monitor/-",
            31.5, 6.52, 9.34, _V100,
            "Without stand and cables: 14.37 lbs (6.52 kg); With stand and cables: "
            "20.59 lbs (9.34 kg); VESA Mount Standard 100 x 100; Diagonal Size 31.5\"",
        ),
        _lb(
            "U5226KW",
            "monitors/apd/dell-ultrasharp-52-thunderbolt-hub-monitor-u5226kw/u5226kw/-",
            51.5, 28.55, 40.19, ((100, 100), (200, 100), (200, 200)),
            "Weight (Approximate) 28.55 lb; Weight with Stand (Approximate) 40.19 lb; "
            "VESA Mount Standard 100 x 100, 200 x 100, 200 x 200; Diagonal Size 51.5\"",
        ),
        _kg(
            "AW3926QW",
            "monitors/apd/alienware-39-5k-oled-gaming-monitor-aw3926qw/aw3926qw/-",
            38.9, 7.76, 11.22, _V100,
            "Weight: With stand: 24.74 lb (11.22 kg); Without stand: 17.11 lb (7.76 kg); "
            "VESA Mount Standard 100 x 100; Diagonal Size 38.9\"",
        ),
        _kg(
            "P2726DEB",
            "monitors/apd/dell-pro-p-27-usbc-hub-conferencing-monitor-p2726deb/p2726deb/-",
            27.0, 5.16, 7.13, _V100,
            "Weight without stand and cables: 11.37 lb (5.16 kg); Weight with stand and "
            "cables: 15.71 lb (7.13 kg) (the Tech Specs table says 11.38 lb and 15.72 lb); "
            "VESA Mount Standard 100 x 100; Diagonal Size 27\"",
        ),
        _kg(
            "S2725QS", "monitors/apd/dell-s-27-4k-monitor-s2725qs/s2725qs_monitor/-",
            27.0, 4.56, 6.47, _V100,
            "Weight without stand and cables: 10.05 lb (4.56 kg); Weight with stand and "
            "cables: 14.26 lb (6.47 kg); VESA Mount Standard 100 x 100; Diagonal Size 27\"",
        ),
        dataclasses.replace(
            _kg(
                "U4924DW",
                "monitors/apd/dell-ultrasharp-49-curved-usbc-monitor-u4924dw-1245cm49-black-/u4924dw_monitor/-",
                49.0, 12.15, 16.30, ((100, 100), (200, 100)),
                "Weight without stand and cables: 26.79 lb (12.15 kg); Weight with stand and "
                "cables: 5.93 lb (16.30 kg) [sic; the Tech Specs table says Weight with Stand "
                "(Approximate) 35.93 lb]; VESA Mount Standard 100 x 100, 200 x 100; Diagonal Size 49\"",
            ),
            read_on=date(2026, 12, 18),  # read a day after the rows above (DCI-362)
        ),
        dataclasses.replace(
            _kg(
                "AW2725Q",
                "monitors/apd/alienware-27-4k-qdoled-gaming-monitor-aw2725q/aw2725q_monitor/-",
                26.7, 4.30, 6.79, _V100,
                "Weight without stand and cables: 9.48 lb (4.30 kg); Weight with stand and "
                "cables: 14.97 lb (6.79 kg); VESA Mount Standard 100 x 100; Diagonal Size 26.7\"",
            ),
            read_on=date(2026, 12, 18),  # DCI-352
        ),
        dataclasses.replace(
            _kg(
                "AW2725D",
                "monitors/apd/alienware-27-280hz-qdoled-gaming-monitor-aw2725d/aw2725d_monitor/-",
                26.7, 3.92, 6.35, _V100,
                "Weight: With stand: 14.00 lb (6.35 kg); Without stand: 8.64 lb (3.92 kg); "
                "VESA Mount Standard 100 x 100; Diagonal Size 26.7\"",
            ),
            read_on=date(2026, 12, 18),  # DCI-352, the AW2725Q twin's comparison profile
        ),
        dataclasses.replace(
            _kg(
                "AW2525HM",
                "monitors/apd/alienware-25-320hz-gaming-monitor-aw2525hm/aw2525hm_monitor/-",
                24.5, 3.69, 6.07, _V100,
                "Weight: With stand: 13.38 lb (6.07 kg); Without stand: 8.14 lb (3.69 kg); "
                "VESA Mount Standard 100 x 100; Diagonal Size 24.5\"",
            ),
            read_on=date(2026, 12, 19),  # DCI-337
        ),
        dataclasses.replace(
            _kg(
                "S3425DW", "monitors/apd/dell-s-34-usb-c-monitor-s3425dw/s3425dw_monitor/-",
                34.0, 6.91, 9.38, _V100,
                "Weight with stand and cables: 20.68 lb (9.38 kg); Weight without stand and "
                "cables: 15.23 lb (6.91 kg); VESA Mount Standard 100 x 100; Diagonal Size 34\"",
            ),
            read_on=date(2026, 12, 19),  # DCI-312
        ),
        dataclasses.replace(
            _lb(
                "U3224KB",
                "dell-ultrasharp-32-6k-monitor-u3224kb/apd/210-bhbz/monitors-monitor-accessories",
                31.5, 19.0, 29.3, _V100,
                "Without stand - width: 28.2 in - depth: 2.6 in - height: 19.2 in - weight: 19 lbs; "
                "With stand (lowest position) - weight: 29.3 lbs (the General table says Weight "
                "29.32 lbs); VESA Mounting Interface 100 x 100 mm; Diagonal Size 32\", Viewable Size 31.5\"",
            ),
            read_on=date(2026, 12, 19),  # DCI-272
        ),
        dataclasses.replace(
            _lb(
                "U3425WE",
                "monitors/apd/dell-ultrasharp-34-curved-thunderbolt-hub-monitor-u3425we/u3425we_monitor/-",
                34.1, 17.15, 23.83, _V100,
                "Weight (Approximate) 17.15 lb; Weight with Stand (Approximate) 23.83 lb; "
                "VESA Mount Standard 100 x 100; Viewable Screen Size 34.1\"",
            ),
            read_on=date(2026, 12, 19),  # DCI-237
        ),
    )
}
