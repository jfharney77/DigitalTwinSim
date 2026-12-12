"""Which builds exist: the Pro 14 Premium the twin is drawn as, and the
configuration cards of its sibling, the Dell Pro 14 Plus (PB14250).

Pure data. The 15 rows are transcribed from Dell's US product page for the
Dell Pro 14 Plus Laptop or 2-in-1, read on 2026-12-11; the page changes
often, so they are a dated snapshot. Processor, memory, storage, display,
price and vPro label are the card's own strings. ``id`` is the page's offer
id for the card.

The family decides two things the cards do not say. Dell's owner's manuals
(read 2026-12-11) give the 200U builds two SODIMM slots of DDR5 and the 200V
builds "Memory on Package ... not upgradeable". The product page's spec block
says the optional RJ45 port is "not configurable on 2-in-1 chassis or with
Core Ultra 200V Series CPUs regardless of chassis type".
"""

from __future__ import annotations

from .models import LaptopConfig

DEFAULT_MODEL = "pa14260"
PLUS_MODEL = "pb14250"

MODEL_NAMES = {
    DEFAULT_MODEL: "Dell Pro 14 Premium (PA14260)",
    PLUS_MODEL: "Dell Pro 14 Plus (PB14250)",
}

READ_DATE = "2026-12-11"
# Whole URL literals: scripts/gen_sources.py matches nothing else.
PAGE_URL = "https://www.dell.com/en-us/shop/dell-laptops/spd/dellproplus14laptoppb14250"
MANUAL_200U_MEMORY_URL = "https://www.dell.com/support/manuals/en-us/dell-pro-pb14250-2-in-1-laptop/dellpro-14-plus_om_arl/memory"
MANUAL_200V_MEMORY_URL = "https://www.dell.com/support/manuals/en-mz/dell-pro-pb14250-2-in-1-laptop/dell_pro_plus14_pb-14250_om/memory"
MANUAL_ETHERNET_URL = "https://www.dell.com/support/manuals/en-us/dell-pro-pb14250-2-in-1-laptop/dellpro-14-plus_om_arl/ethernet"
MANUAL_BIOS_URL = "https://www.dell.com/support/manuals/en-us/dell-pro-pb14250-2-in-1-laptop/dellpro-14-plus_om_arl/system-setup-options"
INTEL_I219LM_URL = "https://www.intel.com/content/www/us/en/products/sku/82185/intel-ethernet-connection-i219lm/specifications.html"
INTEL_AMT_POWER_URL = "https://www.intel.com/content/www/us/en/docs/active-management-technology/developer-guide/2021/getting-started-with-intel-active-management.html"

VPRO = "Intel® vPro®"

_NONTOUCH_IPS = '14" Non Touch IPS (1920x1200)'
_TOUCH = '14" Touch FHD+ (1920x1200)'
_NONTOUCH = '14" Non Touch FHD+ (1920x1200)'

_U5 = "Intel® Core™ Ultra 5 235U, 12 cores"
_U7 = "Intel® Core™ Ultra 7 265U, 12 cores"
_V5 = "Intel® Core™ Ultra 5 236V, 8 cores"
_V6 = "Intel® Core™ Ultra 7 266V, 8 cores"
_V8 = "Intel® Core™ Ultra 7 268V, 8 cores"


def _card(
    offer: str,
    processor: str,
    memory: str,
    storage: str,
    display: str,
    price: str,
    vpro_label: str | None,
    out_of_stock: bool = False,
) -> LaptopConfig:
    family = "200V" if processor in (_V5, _V6, _V8) else "200U"
    return LaptopConfig(
        id=offer,
        family=family,
        processor=processor,
        memory=memory,
        storage=storage,
        display=display,
        price=price,
        vpro_label=vpro_label,
        vpro=vpro_label is not None,
        rj45=family == "200U",
        out_of_stock=out_of_stock,
    )


#: In the order the page lists them.
PLUS_CONFIGS: tuple[LaptopConfig, ...] = (
    _card("pb14250_so_27", _U5, "16 GB DDR5", "256 GB SSD", _NONTOUCH_IPS, "$1,764.00", VPRO),
    _card("pb14250_so_54", _V6, "16 GB LPDDR5X", "512 GB SSD", _NONTOUCH_IPS, "$2,083.00", None),
    _card("pb14250_so_8", _V6, "16 GB LPDDR5X", "512 GB SSD", _TOUCH, "$2,311.00", VPRO),
    _card("pb14250_so_3", _V5, "16 GB LPDDR5X", "512 GB SSD", _TOUCH, "$2,015.00", VPRO),
    _card("pb14250_so_49", _V5, "16 GB LPDDR5X", "512 GB SSD", _NONTOUCH_IPS, "$2,005.00", VPRO),
    _card("pb14250_so_7", _V5, "16 GB LPDDR5X", "512 GB SSD", _TOUCH, "$2,232.00", VPRO),
    _card("pb14250_so_1", _V8, "32 GB LPDDR5X", "512 GB SSD", _TOUCH, "$3,299.00", VPRO),
    _card("pb14250_so_55", _V5, "16 GB LPDDR5X", "256 GB SSD", _NONTOUCH_IPS, "$1,896.00", VPRO),
    _card("pb14250_so_3_sw", _V5, "16 GB LPDDR5X", "512 GB SSD", _TOUCH, "$2,102.95", None),
    _card("pb14250_so_25", _V8, "32 GB LPDDR5X", "512 GB SSD", _NONTOUCH, "$3,309.00", VPRO),
    _card("pb14250_so_56", _V5, "16 GB LPDDR5X", "512 GB SSD", _TOUCH, "$2,015.00", None),
    _card("pb14250_so_4", _U7, "16 GB DDR5", "512 GB SSD", _NONTOUCH, "$2,627.00", VPRO),
    _card("pb14250_so_24", _U5, "16 GB DDR5", "512 GB SSD", _NONTOUCH_IPS, "$2,094.00", VPRO, True),
    _card("pb14250_reg_01", _V5, "16 GB LPDDR5X", "512 GB SSD", _NONTOUCH, "$1,926.00", None, True),
    _card("pb14250_so_51", _U7, "32 GB DDR5", "512 GB SSD", _NONTOUCH, "$3,220.00", VPRO, True),
)


def config_by_id(config: str | None) -> LaptopConfig | None:
    return next((c for c in PLUS_CONFIGS if c.id == config), None)


def labelled_count() -> int:
    return sum(1 for c in PLUS_CONFIGS if c.vpro)
