"""The ``reload`` scenario: a software reload for an upgrade, counted as the
time each powered device is gone (TI-058).

Pure, like the engine. Two things here are assumptions and say so on the page:

- Every PoE port loses power for the length of the reload. What was read (Dell's
  SONiC Power over Ethernet article for the E3200-ON and N3200-ON) describes no
  way to keep power on across a reload, and does not say power drops either:
  https://www.dell.com/support/kbdoc/en-us/000218146/dell-networking-sonic-power-over-ethernet
- Every timing. The reload has its own illustrative clock, counted from the
  reload command: no standby and no ONIE, and shorter than the cold boot. The
  device boot times are estimates.
"""

from __future__ import annotations

from collections import Counter

from .leveling import L
from .models import BootState, DeviceGroup, ReloadBootState
from .poe import MIX

RELOAD = "reload"

_FANS = [f"fan-{i}" for i in range(3)]

#: Seconds from the reload command (illustrative, not measured).
LOADER_S = 15
NOS_S = 100
SERVICES_S = 125
ASIC_S = 150
LINKS_S = 165
POE_S = 180
FORWARDING_S = 205

#: Seconds from power applied to working, per device (estimates).
BOOT_S = {"small": 30, "phone": 60, "camera": 90, "ap": 120}
_NAMES = {"ap": "access point", "camera": "camera", "phone": "phone", "small": "small device"}
#: Which device the trace's cable mix puts on each PoE class (poe.MIX).
_KIND_OF_CLASS = {8: "ap", 6: "camera", 4: "phone"}


def device_groups() -> list[DeviceGroup]:
    """The boot trace's twelve powered runs as devices, in faceplate order:
    the eleven of ``poe.MIX`` and the small device that is the twelfth."""
    counts = Counter(_KIND_OF_CLASS[cls] for cls, _ in MIX)
    counts["small"] = 1
    return [
        DeviceGroup(
            kind=kind, label=_NAMES[kind], count=counts[kind],
            boot_seconds=BOOT_S[kind], dark_seconds=POE_S + BOOT_S[kind],
        )
        for kind in ("ap", "camera", "phone", "small")
    ]


def device_minutes(groups: list[DeviceGroup]) -> float:
    return sum(g.count * g.dark_seconds for g in groups) / 60


def assumption() -> str:
    return L(
        standard=(
            "Assumption: every PoE port loses power during the reload. Dell's "
            "SONiC PoE article for this series was read and describes no setting "
            "that keeps power on through a reload, so that case is not drawn. "
            "Check what your switch and software release do. All times are "
            "illustrative."
        ),
        novice=(
            "This page assumes something it could not confirm: that the switch "
            "stops sending power down every cable while it restarts. Dell's help "
            "article on power over these switches' cables was read, and it does "
            "not say either way. Some switches may keep the power on. Test yours "
            "before you rely on this. All the times here are examples, not "
            "measurements."
        ),
        expert=(
            "Assumed: PoE drops on reload. PoE retention not found in Dell's "
            "SONiC PoE KB. Timings illustrative."
        ),
    )


def planner(groups: list[DeviceGroup]) -> str:
    total = sum(g.count for g in groups)
    minutes = f"{device_minutes(groups):.1f}"
    phones = next(g for g in groups if g.kind == "phone")
    cameras = next(g for g in groups if g.kind == "camera")
    gone = f"{phones.dark_seconds / 60:.0f}"
    return L(
        standard=(
            f"Either time, {total} devices are dark for {minutes} device-minutes "
            f"in all. At 02:00, on a floor assumed empty, nobody loses a phone "
            f"call, though {cameras.count} cameras record nothing. At 09:00 the "
            f"same reload takes {phones.count} phones away for {gone} minutes each."
        ),
        novice=(
            f"Whenever you do it, {total} devices stop working for a while. Added "
            f"together, that is {minutes} minutes of one device being gone. If you "
            f"restart at 02:00 and nobody is in the building, nobody misses a "
            f"phone, but the {cameras.count} cameras still record nothing. If you "
            f"restart at 09:00, {phones.count} desk phones are gone for about "
            f"{gone} minutes each."
        ),
        expert=(
            f"{total} PDs, {minutes} device-min. 02:00, empty floor: 0 users, "
            f"{cameras.count} cameras blind. 09:00: {phones.count} phones, "
            f"{gone} min each."
        ),
    )


def reload_trace(boot: list[BootState]) -> list[ReloadBootState]:
    """From a forwarding switch, through the reload, to the last device back.
    ``boot`` is the cold-boot trace: the draw at each stage is read from it."""
    groups = device_groups()
    total = sum(g.count for g in groups)
    longest = max(g.dark_seconds for g in groups)
    by = {s.label: s for s in boot}
    poe = by["PoE delivered to devices"]
    poe_w = poe.power_watts - boot[poe.step - 1].power_watts
    steady = boot[-1]

    def state(t: int, *, phase: str, label: str, description: str,
              regions: list[str], watts: int, fan: int, rate: int,
              powered: bool = True, reloading: bool = True,
              cost: int = 1) -> ReloadBootState:
        up = sum(g.count for g in groups if not reloading or (powered and t >= g.dark_seconds))
        return ReloadBootState(
            step=len(out), phase=phase, label=label, description=description,
            active_regions=regions, power_watts=watts, fan_percent=fan,
            data_rate_gbps=rate, elapsed_seconds=t, cycle_cost=cost,
            devices_powered=total if powered else 0, devices_up=up,
            device_dark_seconds=min(t, longest) if reloading else 0,
        )

    out: list[ReloadBootState] = []
    out.append(state(
        0, phase="forwarding", label="Forwarding, before the change",
        description=L(
            standard=(
                f"The switch is in service. {total} devices take power and network "
                f"from it over one cable each."
            ),
            novice=(
                f"The switch is working normally. {total} devices, such as phones, "
                f"cameras and Wi-Fi access points, get both their electricity and "
                f"their network from it, each through a single cable."
            ),
            expert=f"In service: {total} PDs on PoE.",
        ),
        regions=steady.active_regions, watts=steady.power_watts,
        fan=steady.fan_percent, rate=steady.data_rate_gbps, reloading=False,
    ))
    out.append(state(
        0, phase="forwarding", label="New image staged",
        description=L(
            standard=(
                "The new network OS image is copied into flash while the switch "
                "keeps forwarding. Nothing is dark yet; the image takes effect "
                "only at the reload."
            ),
            novice=(
                "The new version of the switch's software is copied onto the "
                "switch while it carries on working. Nothing has stopped yet. The "
                "new version is only used after the switch restarts."
            ),
            expert="Image staged in service; activates on reload.",
        ),
        regions=["cpu", "mgmt-panel"], watts=steady.power_watts,
        fan=steady.fan_percent, rate=steady.data_rate_gbps, reloading=False,
    ))
    out.append(state(
        0, phase="poweron", label="Reload: PoE off",
        description=L(
            standard=(
                f"The reload restarts the switch. In this scenario PoE stops with "
                f"it: the draw falls by the {poe_w} W that was going out of the "
                f"ports, and all {total} devices switch off. A second switch or an "
                f"MLAG pair upstream does not help a phone with one cable."
            ),
            novice=(
                f"The switch restarts, and in this example the power to the cables "
                f"stops too. The switch's draw falls by {poe_w} watts, the power it "
                f"was sending out, and all {total} devices go dark. A second switch "
                f"elsewhere in the network cannot help, because each phone has only "
                f"one cable and it ends here."
            ),
            expert=(
                f"Reload; PoE assumed off: -{poe_w} W, {total} PDs dark. MLAG does "
                f"not cover single-homed PDs."
            ),
        ),
        regions=["cpu", "psu-1", "psu-2", "poe-system", *_FANS],
        watts=steady.power_watts - poe_w, fan=100, rate=0, powered=False,
    ))
    out.append(state(
        LOADER_S, phase="nos", label="Boot loader starts the new image",
        description=L(
            standard=(
                "The supplies stayed on, so there is no standby stage, and with a "
                "network OS installed ONIE is not run. The boot loader starts the "
                "new image."
            ),
            novice=(
                "The switch was never unplugged, so it skips the first steps of a "
                "cold start. It also skips ONIE, the installer, because its "
                "software is already on board. It starts loading the new version."
            ),
            expert="No standby, no ONIE; loader to new image.",
        ),
        regions=["cpu"], watts=by["ONIE bootloader"].power_watts, fan=55,
        rate=0, powered=False, cost=2,
    ))
    nos = by["Network OS boots (OS10 / SONiC)"]
    out.append(state(
        NOS_S, phase="nos", label="Network OS boots",
        description=L(
            standard=(
                "The longest part of the reload: the Linux control plane and the "
                "switching services come up. Every powered device is still off."
            ),
            novice=(
                "This is the longest wait. The switch's operating system is "
                "starting up again. All the phones, cameras and access points are "
                "still off and cannot begin their own start-up yet."
            ),
            expert="NOS boot dominates; PDs unpowered.",
        ),
        regions=["cpu"], watts=nos.power_watts, fan=nos.fan_percent, rate=0,
        powered=False, cost=nos.cycle_cost,
    ))
    services = by["Control-plane services · config"]
    out.append(state(
        SERVICES_S, phase="nos", label="Services and configuration",
        description=L(
            standard=(
                "Management services start and the saved configuration is applied, "
                "including the per-port PoE settings."
            ),
            novice=(
                "The switch reads back its saved settings, including which sockets "
                "should send out power."
            ),
            expert="Config applied, PoE port settings included.",
        ),
        regions=services.active_regions, watts=services.power_watts,
        fan=services.fan_percent, rate=0, powered=False,
    ))
    tables = by["Forwarding tables programmed"]
    out.append(state(
        ASIC_S, phase="dataplane", label="Switching ASIC programmed",
        description=L(
            standard=(
                "The switching ASIC is initialized again and its tables are "
                "loaded. No port carries traffic yet."
            ),
            novice=(
                "The chip that moves traffic is set up again with its address "
                "lists. No socket is passing any traffic yet."
            ),
            expert="ASIC init and table load.",
        ),
        regions=tables.active_regions, watts=tables.power_watts,
        fan=tables.fan_percent, rate=0, powered=False, cost=3,
    ))
    links = by["Interfaces link up"]
    out.append(state(
        LINKS_S, phase="ports", label="Uplinks come back",
        description=L(
            standard=(
                "The uplinks negotiate link. The access ports have nothing to talk "
                "to, because the devices on them are still unpowered."
            ),
            novice=(
                "The switch's connections to the rest of the network come back. "
                "The sockets for phones and cameras have nothing to talk to, "
                "because those devices are still switched off."
            ),
            expert="Uplinks up; access PDs still dark.",
        ),
        regions=["asic", "sfp-uplinks", "qsfp-uplinks"], watts=links.power_watts,
        fan=links.fan_percent, rate=links.data_rate_gbps, powered=False,
    ))
    out.append(state(
        POE_S, phase="ports", label="PoE restored",
        description=L(
            standard=(
                f"Power returns to the ports {POE_S} s after the reload, and only "
                f"now does each device begin its own boot."
            ),
            novice=(
                f"Power comes back to the cables {POE_S} seconds after the restart "
                f"began. The devices are not working yet: each one now has to "
                f"start up from cold, like a computer that was unplugged."
            ),
            expert=f"PoE back at t+{POE_S} s; PD boot starts.",
        ),
        regions=poe.active_regions, watts=poe.power_watts, fan=poe.fan_percent,
        rate=links.data_rate_gbps, cost=2,
    ))
    converge = by["Protocols converge"]
    out.append(state(
        FORWARDING_S, phase="forwarding", label="Switch forwards, devices booting",
        description=L(
            standard=(
                "The protocols have converged and the switch forwards again. The "
                "devices are still booting, so none is counted up."
            ),
            novice=(
                "The switch itself is working again. The devices plugged into it "
                "are still starting up, so for the people using them nothing is "
                "back yet."
            ),
            expert="Switch forwarding; PDs mid-boot.",
        ),
        regions=converge.active_regions, watts=converge.power_watts,
        fan=converge.fan_percent, rate=converge.data_rate_gbps,
    ))
    phones = BOOT_S["phone"]
    cameras = BOOT_S["camera"]
    aps = BOOT_S["ap"]
    out.append(state(
        POE_S + phones, phase="forwarding", label="Phones are back",
        description=L(
            standard=(
                f"The small device ({BOOT_S['small']} s) and the phones ({phones} "
                f"s of boot) are working again."
            ),
            novice=(
                f"The phones have finished starting, about {phones} seconds after "
                f"getting power back, and so has one small device that was quicker."
            ),
            expert=f"Small device and phones up (+{phones} s).",
        ),
        regions=["access-ports", "poe-system"], watts=converge.power_watts,
        fan=converge.fan_percent, rate=converge.data_rate_gbps,
    ))
    out.append(state(
        POE_S + cameras, phase="forwarding", label="Cameras are back",
        description=L(
            standard=f"The cameras are recording again, {cameras} s after power.",
            novice=(
                f"The cameras are recording again, about {cameras} seconds after "
                f"their power came back. Nothing was recorded in between."
            ),
            expert=f"Cameras up (+{cameras} s).",
        ),
        regions=["access-ports", "poe-system"], watts=converge.power_watts,
        fan=converge.fan_percent, rate=converge.data_rate_gbps,
    ))
    out.append(state(
        POE_S + aps, phase="forwarding", label="Every device is back",
        description=L(
            standard=(
                f"The access points are last, {aps} s after power. Each was dark "
                f"for the {POE_S} s the switch needed to restore PoE plus its own "
                f"boot: {longest} s for an access point."
            ),
            novice=(
                f"The Wi-Fi access points are the last to come back. Each device "
                f"was gone for the {POE_S} seconds the switch took to send power "
                f"again, plus its own start-up time. For an access point that "
                f"adds up to {longest} seconds."
            ),
            expert=f"APs up; dark = {POE_S} s + PD boot, {longest} s worst case.",
        ),
        regions=steady.active_regions, watts=steady.power_watts,
        fan=steady.fan_percent, rate=steady.data_rate_gbps,
    ))
    return out
