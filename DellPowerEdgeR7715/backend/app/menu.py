"""The R7715's processor menu and the other figures the twin reads from pages.

Two sources, both opened on 2026-12-19:

- Dell's US product page (the configurator). Every row's cores, threads, TDP,
  base clock, L3 cache and price difference are as that page lists them, and
  so are the starting price, the default heat sink's 240 W limit and the
  price of liquid cooling.
- AMD's product page for each processor. The all-core boost clock, the
  maximum boost clock and the 1kU price are AMD's. AMD defines all-core boost
  as the average clock of all cores "while utilizing a low activity
  workload", so it is a clock, not a benchmark.

Nothing here is computed. Pure data (AST-checked with the engine).
"""

from __future__ import annotations

from typing import NamedTuple

READ_ON = "2026-12-19"

PRODUCT_URL = "https://www.dell.com/en-us/shop/dell-poweredge-servers/poweredge-r7715-rack-server/spd/poweredge-r7715/pe_r7715_tm_vi_vp_sb"
AMD_SERIES_URL = "https://www.amd.com/en/products/processors/server/epyc/9005-series.html"
#: Not opened: Dell's support site refuses automated readers (HTTP 403).
ISM_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r7715/per7715_ism_pub"
TECH_GUIDE_URL = "https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r7715-technical-guide.pdf"

#: "Starting at $11,899.01": the page's default build, which has the EPYC 9015.
STARTING_PRICE_USD = 11_899.01
#: "Heatsink for 1 CPU Configuration (CPU less than or equal to 240W)".
DEFAULT_HEATSINK_QUOTE = "Heatsink for 1 CPU Configuration (CPU less than or equal to 240W)"
DEFAULT_HEATSINK_LIMIT_W = 240
#: "Liquid Cooling ... + $851.96", the only other processor thermal option listed.
LIQUID_COOLING_USD = 851.96

#: Power supply ratings on the page, in watts. 1,400 W is the -48 V DC unit.
PSU_WATTS = (800, 1100, 1400, 1500, 2400, 3200)
FAN_TIERS = ("High Performance Silver", "High Performance Gold", "High Performance Platinum")
DIMM_SIZES_GB = (16, 32, 64, 96, 128)
DIMM_MTS = 6400
#: From Dell's Installation and Service Manual as the catalog item quoted it on
#: 2026-12-15. Not re-read: the manual's pages answer 403.
DIMM_SLOTS_QUOTED = 24


class Cpu(NamedTuple):
    id: str              # the model number, lower case
    model: str           # "EPYC 9175F"
    cores: int           # Dell
    threads: int         # Dell
    tdp_w: int           # Dell
    base_ghz: float      # Dell
    l3_mb: int           # Dell
    price_delta_usd: float   # Dell: the price over the default EPYC 9015
    all_core_ghz: float  # AMD: all-core boost speed
    max_ghz: float       # AMD: maximum boost clock
    amd_1ku_usd: int     # AMD: 1kU pricing
    amd_url: str



# The eighteen URLs, one literal each, so the sources scan can match them.
AMD_URLS = {
    "9015": "https://www.amd.com/en/products/processors/server/epyc/9005-series/amd-epyc-9015.html",
    "9115": "https://www.amd.com/en/products/processors/server/epyc/9005-series/amd-epyc-9115.html",
    "9135": "https://www.amd.com/en/products/processors/server/epyc/9005-series/amd-epyc-9135.html",
    "9175f": "https://www.amd.com/en/products/processors/server/epyc/9005-series/amd-epyc-9175f.html",
    "9255": "https://www.amd.com/en/products/processors/server/epyc/9005-series/amd-epyc-9255.html",
    "9275f": "https://www.amd.com/en/products/processors/server/epyc/9005-series/amd-epyc-9275f.html",
    "9335": "https://www.amd.com/en/products/processors/server/epyc/9005-series/amd-epyc-9335.html",
    "9355p": "https://www.amd.com/en/products/processors/server/epyc/9005-series/amd-epyc-9355p.html",
    "9375f": "https://www.amd.com/en/products/processors/server/epyc/9005-series/amd-epyc-9375f.html",
    "9455": "https://www.amd.com/en/products/processors/server/epyc/9005-series/amd-epyc-9455.html",
    "9475f": "https://www.amd.com/en/products/processors/server/epyc/9005-series/amd-epyc-9475f.html",
    "9535": "https://www.amd.com/en/products/processors/server/epyc/9005-series/amd-epyc-9535.html",
    "9555p": "https://www.amd.com/en/products/processors/server/epyc/9005-series/amd-epyc-9555p.html",
    "9575f": "https://www.amd.com/en/products/processors/server/epyc/9005-series/amd-epyc-9575f.html",
    "9655p": "https://www.amd.com/en/products/processors/server/epyc/9005-series/amd-epyc-9655p.html",
    "9745": "https://www.amd.com/en/products/processors/server/epyc/9005-series/amd-epyc-9745.html",
    "9825": "https://www.amd.com/en/products/processors/server/epyc/9005-series/amd-epyc-9825.html",
    "9845": "https://www.amd.com/en/products/processors/server/epyc/9005-series/amd-epyc-9845.html",
}


def _cpu(model: str, cores: int, tdp_w: int, base_ghz: float, l3_mb: int, delta: float,
         all_core: float, max_ghz: float, amd_1ku: int) -> Cpu:
    return Cpu(id=model.lower(), model=f"EPYC {model}", cores=cores, threads=2 * cores, tdp_w=tdp_w,
               base_ghz=base_ghz, l3_mb=l3_mb, price_delta_usd=delta, all_core_ghz=all_core,
               max_ghz=max_ghz, amd_1ku_usd=amd_1ku, amd_url=AMD_URLS[model.lower()])


#: In the order Dell's page lists them.
#            model   cores TDP  base  L3   Dell +$    all-core max  AMD 1kU
MENU: tuple[Cpu, ...] = (
    _cpu("9015",    8, 125, 3.60,  64,     0.00, 3.95, 4.1,    527),
    _cpu("9115",   16, 125, 2.60,  64,   195.17, 3.30, 4.1,    726),
    _cpu("9135",   16, 200, 3.65,  64,   520.44, 4.25, 4.3,   1214),
    _cpu("9175F",  16, 320, 4.20, 512,  1593.85, 4.55, 5.0,   3703),
    _cpu("9255",   24, 200, 3.20, 128,  1268.58, 4.00, 4.3,   2495),
    _cpu("9275F",  24, 320, 4.10, 256,  1951.66, 4.50, 4.8,   3439),
    _cpu("9335",   32, 210, 3.00, 128,  2016.71, 4.00, 4.4,   3178),
    _cpu("9355P",  32, 280, 3.55, 256,  1431.21, 4.20, 4.4,   2598),
    _cpu("9375F",  32, 320, 3.80, 256,  2732.32, 4.40, 4.8,   4753),
    _cpu("9455",   48, 300, 3.15, 256,  3057.59, 4.10, 4.4,   4959),
    _cpu("9475F",  48, 400, 3.65, 256,  3708.15, 4.40, 4.8,   6539),
    _cpu("9535",   64, 300, 2.40, 256,  4683.97, 3.50, 4.3,   7439),
    _cpu("9555P",  64, 360, 3.20, 256,  3382.87, 4.20, 4.4,   6130),
    _cpu("9575F",  64, 400, 3.30, 256,  5985.08, 4.50, 5.0,   9238),
    _cpu("9655P",  96, 400, 2.60, 384,  3382.87, 4.10, 4.5,   7958),
    _cpu("9745",  128, 400, 2.40, 256,  5985.08, 3.45, 3.7,  10588),
    _cpu("9825",  144, 390, 2.20, 384,  5985.08, 3.30, 3.7,  11053),
    _cpu("9845",  160, 390, 2.10, 320,  6310.35, 3.25, 3.7,  11411),
)

CPU_BY_ID = {c.id: c for c in MENU}

#: The five frequency-optimised parts on the page.
F_SERIES = tuple(c.id for c in MENU if c.id.endswith("f"))


def fits_default_heatsink(cpu: Cpu) -> bool:
    """Dell's label on the default heat sink: 240 W or less."""
    return cpu.tdp_w <= DEFAULT_HEATSINK_LIMIT_W
