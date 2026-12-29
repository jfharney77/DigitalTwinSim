"""The validation-rules engine: evaluated on every config change, each
rule yielding ok | warning | error with a human-readable explanation and a
source citation. The panel reads like a miniature of Dell's thermal
restriction matrix — plus the rugged-site rules a data-hall server never
needs: the rated envelope, the extended-config restrictions, and the
HDD-under-vibration warning.

Pure module: no FastAPI, no IO — rules are data in, findings out, so the
tests exercise them directly.
"""

from __future__ import annotations

from .constants import value as C
from .engine import (
    _accel_power,
    _cpu_power,
    _drive_power,
    _gpu_power,
    double_wide_cards,
    effective_psu_w,
    fan_wall,
    is_xr7620,
)
from .models import PLATFORM_TDP_TIERS, Scenario, ServerConfig, Validation
from .xr7620_rules import (
    FULL_LENGTH_CPU_MAX_W,
    GPU_CABLE_MAX_W,
    GPU_LABELS,
    GPU_WATTS,
    MAX_DOUBLE_WIDE,
    READ_AS,
    REAR_CPU_MAX_W,
    ceiling_c,
    describe,
)

XR7620_SOURCE = (
    "PowerEdge XR7620 Installation and Service Manual, {table} — "
    "read on dell.com, 2026-12-29"
)


def _max_theoretical_dc(cfg: ServerConfig) -> float:
    """Worst-case DC draw: everything at 100%, boost active, fans at max."""
    if is_xr7620(cfg):
        fans, fan_pmax_w, _ = fan_wall(cfg)
        return (
            2 * _cpu_power(cfg, 1.0, True, 1.0)
            + _accel_power(cfg, 1.0, 1.0)
            + _gpu_power(cfg, 1.0, 1.0)
            + cfg.dimms * C("dimm_active_w")
            + _drive_power(cfg, 1.0)
            + cfg.io_card_w
            + C("xr7620_platform_base_w")
            + fans * fan_pmax_w
        )
    return (
        _cpu_power(cfg, 1.0, True, 1.0)
        + _accel_power(cfg, 1.0, 1.0)
        + cfg.dimms * C("dimm_active_w")
        + _drive_power(cfg, 1.0)
        + cfg.io_card_w
        + C("platform_base_w")
        + C("fan_count") * C("fan_pmax_w")
    )


def _xr7620_rules(scenario: Scenario) -> list[Validation]:
    """The XR7620's own rules: what Dell's tables say about the build."""
    cfg, env = scenario.config, scenario.environment
    out: list[Validation] = []

    # The ceiling, the part that sets it, and the table.
    c = ceiling_c(cfg, env.altitude_m)
    text = describe(cfg, env.altitude_m)
    if c.limit_c is None:
        level, message = "error", text
    elif env.inlet_c > c.limit_c:
        level = "warning"
        message = (
            f"{text} {env.inlet_c:g} °C ambient is {env.inlet_c - c.limit_c:.1f} °C "
            "over it. The simulator will run it; Dell does not support it."
        )
    else:
        level, message = "ok", f"{text} {env.inlet_c:g} °C ambient is inside it."
    out.append(Validation(
        rule_id="xr7620-ceiling", level=level, message=message,
        source=XR7620_SOURCE.format(table=c.table or "thermal restriction matrix"),
    ))

    # GPU specifications: how many double-width cards, and what one cable carries.
    cards = cfg.accels_double_wide
    watts = GPU_WATTS[cfg.gpu_model]
    name = GPU_LABELS[cfg.gpu_model]
    if cards > MAX_DOUBLE_WIDE:
        out.append(Validation(
            rule_id="xr7620-cards", level="error",
            message=(
                f"{cards} double-width cards: the XR7620 takes "
                f"{MAX_DOUBLE_WIDE} at most."
            ),
            source=XR7620_SOURCE.format(table="GPU specifications"),
        ))
    elif cards and watts > GPU_CABLE_MAX_W:
        out.append(Validation(
            rule_id="xr7620-cards", level="error",
            message=(
                f"The {name} draws {watts} W and a GPU power cable carries "
                f"{GPU_CABLE_MAX_W} W at most."
            ),
            source=XR7620_SOURCE.format(table="GPU specifications"),
        ))
    else:
        out.append(Validation(
            rule_id="xr7620-cards", level="ok",
            message=(
                f"{cards} × {name} ({watts} W each) fits: two double-width "
                f"cards at most, {GPU_CABLE_MAX_W} W per GPU power cable."
                if cards else "No double-width card fitted."
            ),
            source=XR7620_SOURCE.format(table="GPU specifications"),
        ))

    # The A2 and L4 rows' processor conditions: Table 6 beside full-length
    # cards (front), Table 9 on the rear-accessed side. A processor over the
    # limit is a build the row does not support. A processor over 185 W with
    # full-length cards but no small card is the ceiling's business
    # (Table 4), not this rule's.
    if cfg.accels_single_wide:
        if cards and cfg.access == "front":
            limit, table = FULL_LENGTH_CPU_MAX_W, "Table 6"
            where = "beside full-length cards"
        elif cfg.access == "rear" and not cards:
            limit, table = REAR_CPU_MAX_W, "Table 9"
            where = "on the rear-accessed side"
        else:
            limit = 0
        if limit and cfg.cpu_tdp_w > limit:
            out.append(Validation(
                rule_id="xr7620-card-cpu", level="error",
                message=(
                    f"A2 or L4 cards {where} with {cfg.cpu_tdp_w} W processors: "
                    f"{table} supports them only up to 35 °C with processors of "
                    f"{limit} W or less."
                ),
                source=XR7620_SOURCE.format(table=table),
            ))

    # Power supplies on the model's 120 V feed.
    if cfg.psu_capacity_w < C("xr7620_low_line_from_w"):
        out.append(Validation(
            rule_id="xr7620-psu", level="error",
            message=(
                f"{cfg.psu_capacity_w} W is not an XR7620 supply: Dell lists "
                "1100 W, 1400 W and 1800 W units for it."
            ),
            source=XR7620_SOURCE.format(table="PSU specifications"),
        ))
    else:
        out.append(Validation(
            rule_id="xr7620-psu", level="ok",
            message=(
                f"On this model's 120 V feed a {cfg.psu_capacity_w} W supply "
                f"delivers {effective_psu_w(cfg):.0f} W. The 1800 W unit needs "
                "200 to 240 V and is not offered here."
                if cfg.feed == "ac" else
                f"On the battery feed a {cfg.psu_capacity_w} W supply is taken "
                "at its rating, with no low-line derate."
            ),
            source=XR7620_SOURCE.format(table="PSU specifications"),
        ))
    return out


def validate(scenario: Scenario) -> list[Validation]:
    cfg = scenario.config
    env = scenario.environment
    out: list[Validation] = []

    # Rule 1 — the CPU tier must exist on the platform.
    tiers = PLATFORM_TDP_TIERS[cfg.platform]
    if is_xr7620(cfg):
        legal = cfg.cpu_tdp_w in tiers
        out.append(Validation(
            rule_id="cpu-tier", level="ok" if legal else "error",
            message=(
                "CPU tier is one the twin carries for the XR7620 (two sockets)."
                if legal else
                f"{cfg.cpu_tdp_w} W is not a processor tier the twin carries "
                f"for the XR7620: {', '.join(str(t) for t in tiers)} W, two "
                "sockets."
            ),
            source=XR7620_SOURCE.format(table="processor wattages quoted in DCI-107"),
        ))
    elif cfg.cpu_tdp_w not in tiers:
        out.append(Validation(
            rule_id="cpu-tier",
            level="error",
            message=(
                f"{cfg.cpu_tdp_w} W is not a CPU tier the "
                f"{cfg.platform.upper()} takes — this platform's tiers are "
                f"{', '.join(str(t) for t in tiers)} W. The XR8000's sleds "
                "carry one Xeon Scalable processor, 205 W at most; the "
                "XR4000's sleds carry one Xeon D."
            ),
            source="Dell XR8000 Technical Guide (125–205 W SKUs, 205 W "
                   "maximum); XR4000 wattage classes are modeled",
        ))
    else:
        out.append(Validation(
            rule_id="cpu-tier", level="ok",
            message="CPU tier is available on this platform.",
            source="Dell XR8000 Technical Guide (125–205 W SKUs, 205 W "
                   "maximum); XR4000 wattage classes are modeled",
        ))

    # Rule 2 — the extended envelope is select configs only.
    if cfg.thermal_config == "extended":
        problems = []
        if cfg.platform != "xr8000":
            problems.append("only the XR8000 offers it")
        if cfg.cpu_tdp_w > C("extended_max_tdp_w"):
            problems.append(
                f"Dell's restriction table excludes CPUs above "
                f"{C('extended_max_tdp_w'):.0f} W at 65 °C"
            )
        if cfg.psu_count < 2:
            problems.append("dual PSUs are required at 55 °C and above")
        if cfg.drive_type == "hdd":
            problems.append(
                "spinning drives are not rated for it (a modeled "
                "exclusion: the real sleds take M.2 flash only)"
            )
        if problems:
            out.append(Validation(
                rule_id="extended-envelope", level="error",
                message=(
                    "The −20…65 °C extended envelope is a select-config "
                    "rating, and this build breaks it: "
                    + "; ".join(problems) + "."
                ),
                source="Dell XR8000 Technical Guide, XR8620t thermal "
                       "restrictions — 2U sled only, CPUs to 195 W, dual "
                       "extended-temperature PSUs, Heater Manager for "
                       "cold starts below +5 °C",
            ))
        else:
            out.append(Validation(
                rule_id="extended-envelope", level="ok",
                message=(
                    "This build qualifies for the −20…65 °C extended "
                    "envelope. On the real product that means the 2U "
                    "XR8620t sled with the Heater Manager option, which "
                    "warms the board to +5 °C before a cold start."
                ),
                source="Dell XR8000 Technical Guide, XR8620t thermal restrictions",
            ))

    # Rule 3 — ambient vs the rated envelope (warn; the sim shows why).
    if cfg.thermal_config == "extended":
        lo, hi = C("xr_extended_min_c"), C("xr_extended_max_c")
        envelope = "extended (−20…65 °C)"
    else:
        lo, hi = C("xr_standard_min_c"), C("xr_standard_max_c")
        envelope = "standard (−5…55 °C)"
    if env.inlet_c < lo or env.inlet_c > hi:
        out.append(Validation(
            rule_id="envelope", level="warning",
            message=(
                f"{env.inlet_c:g} °C ambient is outside the {envelope} "
                "rating. The simulator will run it — that is what it is "
                "for — but this is exactly the territory the rating exists "
                "to fence off."
            ),
            source="Dell PowerEdge XR-Series spec sheet (Jan 2026) — rated envelopes",
        ))
    else:
        out.append(Validation(
            rule_id="envelope", level="ok",
            message=f"Ambient sits inside the {envelope} rating.",
            source="Dell PowerEdge XR-Series spec sheet (Jan 2026) — rated envelopes",
        ))

    # Rule 4 — spinning drives at a vibrating site.
    if cfg.drive_type == "hdd" and cfg.drives > 0 and env.vibration != "none":
        lost = (
            C("vib_hdd_vehicle_pct") if env.vibration == "vehicle"
            else C("vib_hdd_roadside_pct")
        )
        out.append(Validation(
            rule_id="vibration", level="warning",
            message=(
                f"Spinning drives under {env.vibration} vibration: expect "
                f"~{lost:.0f}% of their throughput lost to head "
                "repositioning, and shortened life. Rugged sites spec SSDs "
                "for exactly this reason."
            ),
            source="estimate — vibration derate class; the steer to SSDs "
                   "is standard rugged-deployment guidance",
        ))

    # Rule 5 — a filter overdue for service.
    if env.dust == "heavy" and env.filter_months >= 6:
        out.append(Validation(
            rule_id="filter", level="warning",
            message=(
                f"The run starts with {env.filter_months:g} months of "
                "heavy dust in the filter, a real airflow penalty. The "
                "next hot day, the fans will pay for it — or fail to."
            ),
            source="estimate — fouling model; service intervals are the fix",
        ))

    # Rule 6 — PSU capacity vs worst-case draw (warn, don't block).
    max_dc = _max_theoretical_dc(cfg)
    psu_w = effective_psu_w(cfg)
    if is_xr7620(cfg):
        psu_w = int(psu_w)
    budget = (
        psu_w if cfg.redundancy == "1+1"
        else cfg.psu_count * psu_w
    )
    if max_dc > budget:
        out.append(Validation(
            rule_id="psu", level="warning",
            message=(
                f"Worst-case draw ≈ {max_dc:.0f} W exceeds the "
                f"{'single-PSU (1+1)' if cfg.redundancy == '1+1' else 'total PSU'} "
                f"budget of {budget} W. The simulator will let you try it — "
                "and will trip the PSU if the overload sustains."
            ),
            source="warn, don't block; simulate the consequence",
        ))
    else:
        out.append(Validation(
            rule_id="psu", level="ok",
            message=f"Worst-case draw ≈ {max_dc:.0f} W fits the PSU budget of {budget} W.",
            source="modeled worst-case draw",
        ))

    # The -48 V battery feed (TI-042): what is Dell's and what is assumed.
    if cfg.feed == "dc48":
        listed = cfg.platform == "xr8000"
        out.append(Validation(
            rule_id="dc-feed", level="ok" if listed else "warning",
            message=(
                "Dell lists 800, 1100 and 1400 W -48 V DC supplies for the "
                "XR8000. The dropout voltage, the battery curve, the cable "
                "and the disconnect setting are assumptions."
                if listed else
                f"The twin has not checked a -48 V supply for the "
                f"{cfg.platform.upper()}. The run uses the XR8000's battery "
                "feed model, and every electrical limit in it is an assumption."
            ),
            source="Dell XR8000 spec sheet, -48 to -60 V DC options (read "
                   "from a reseller's copy); limits are estimates",
        ))

    # Rule 7 — altitude derating advisory.
    if is_xr7620(cfg):
        # The XR7620's altitude rule is per class and lives in its ceiling.
        out.extend(_xr7620_rules(scenario))
    elif double_wide_cards(cfg) != cfg.accels_double_wide:
        out.append(Validation(
            rule_id="double-wide", level="warning",
            message=(
                "Double-width cards are an XR7620 option. This platform has "
                "no bay for them and the simulator ignores them."
            ),
            source="PowerEdge XR-Series spec sheet (Jan 2026) — XR8000 and "
                   "XR4000 sleds take single-width cards",
        ))
    if not is_xr7620(cfg) and env.altitude_m >= C("derate_start_m"):
        above = env.altitude_m - C("derate_start_m")
        per_c = (
            C("derate_m_per_c_extended") if cfg.thermal_config == "extended"
            else C("derate_m_per_c_standard")
        )
        derated_max = hi - above / per_c
        over = env.inlet_c > derated_max
        out.append(Validation(
            rule_id="altitude", level="warning",
            message=(
                f"At {env.altitude_m} m, the rated maximum falls about "
                f"{above / per_c:.0f} °C, to roughly {derated_max:.0f} °C "
                f"(1 °C per {per_c:.0f} m above "
                f"{C('derate_start_m'):.0f} m in this envelope class), and "
                "thinner air moves less heat per CFM. "
                + (
                    f"{env.inlet_c:g} °C ambient is above that derated "
                    "limit. "
                    if over else ""
                )
                + "Mountain cell sites stack this on top of everything else."
            ),
            source="Dell XR8000 Technical Guide — operational altitude "
                   "de-rating, NEBS3 and NEBS3-H classes",
        ))

    # --- Opt-in models: nothing is added while they are off ----------------
    if cfg.airflow_model == "network":
        out.append(Validation(
            rule_id="airflow-network", level="warning",
            message=(
                "Network airflow model: a dead fan lets air run backwards "
                "through its opening, and the duct behind it is starved. Its "
                "fan curve, chassis resistances and reverse-flow losses are "
                "estimates; no Dell fan curve was read."
            ),
            source="estimate — twinkit.fannetwork, spec_fan_network.md",
        ))
    if cfg.fan_zoning == "zone-first":
        if cfg.airflow_model != "network":
            message = (
                "Zone-first fan control needs the network airflow model: the "
                "linear rule has one airflow for the whole box, so the "
                "setting is ignored."
            )
        elif cfg.fan_controller != "integral":
            message = (
                "Zone-first fan control runs the default integral law in each "
                "duct; the PI setting is ignored while it is on. Each duct's "
                "fans answer the part that duct cools, an estimate of how a "
                "zoned controller behaves, not Dell's fan tables."
            )
        else:
            message = (
                "Zone-first fan control: each duct's fans answer the part "
                "that duct cools, so a dead fan's neighbours speed up first. "
                "An estimate of how a zoned controller behaves, not Dell's "
                "fan tables."
            )
        out.append(Validation(
            rule_id="fan-zoning", level="warning", message=message,
            source="estimate — twinkit.fannetwork, spec_fan_network.md",
        ))
    if cfg.psu_curve == "certified":
        out.append(Validation(
            rule_id="psu-certified", level="ok",
            message=(
                "Supplies at their certificate: 91% efficient at full load, "
                "the least an 80 PLUS Titanium redundant supply may be. The "
                "default uses 94% there, an earlier figure with no source. "
                "The two agree up to half load."
            ),
            source="80 PLUS, 230 V internal redundant, Titanium "
                   "(twinkit.eightyplus, read 2026-12-19)",
        ))
    if env.air_model == "ideal-gas":
        out.append(Validation(
            rule_id="air-ideal-gas", level="ok",
            message=(
                "Air density from the site's standard pressure and the inlet's "
                "own temperature (dry air, ideal gas): denser air carries more "
                "heat per CFM on a cold day, thinner air less on a hot or high "
                "one. The default uses one figure, 1.2 kg/m³ less 9% per "
                "1,000 m, for every inlet."
            ),
            source="U.S. Standard Atmosphere 1976 (troposphere) and R = 287.05 "
                   "J/(kg·K), as twinkit.air cites them",
        ))
    if env.rh_pct is not None:
        wet = env.rh_pct >= 60
        out.append(Validation(
            rule_id="site-air", level="warning" if wet else "ok",
            message=(
                f"Inlet air at {env.rh_pct:g}% relative humidity. "
                + (
                    "That is at or above 60%, where settled dust can go wet: "
                    "a server left switched off here sits in that air. "
                    if wet else
                    "That is below the 60% line where settled dust can go wet. "
                )
                + "Lifetimes from the site-air model are illustrative."
            ),
            source="ASHRAE TC 9.9, 2011 Gaseous and Particulate Contamination "
                   "Guidelines for Data Centers — relative humidity below 60%",
        ))

    return out
