"""Management scenarios for iDRAC9.

Same shape as the R760 use cases, but a "build" here is mostly a set of
*enabled capabilities* — a license tier plus the interfaces, network mode and
features it unlocks — rather than parts bolted into a chassis. Every config
line's category_id/option_id must resolve against catalog.py (enforced in
tests/test_catalog.py), and each capability's home blocks light up on the
subsystem diagram.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

LIGHTS_OUT_DEPLOY = UseCase(
    id="lights-out-deploy",
    title="Lights-out OS deployment",
    summary=(
        "Install an operating system on a brand-new, headless server in a "
        "datacenter you will never physically visit — from your desk."
    ),
    narrative=[
        (
            L(
                standard=(
                    "The scenario: a server has just been racked and cabled in a "
                    "colo hundreds of miles away. It has no operating system, no "
                    "keyboard, no monitor, and no one standing next to it. In the old "
                    "world this meant a technician with a crash cart and a USB stick. "
                    "With iDRAC it is a task you do from your chair: the management "
                    "controller booted the moment the cords went in, so the server is "
                    "already reachable on the network before it has ever run a line "
                    "of host code."
                ),
                novice=(
                    (
                        "Picture a server that has just been bolted "
                        "into a rack and plugged in. The rack is in a "
                        "rented datacenter, called a colo, hundreds of "
                        "miles from you. The server has no operating "
                        "system on it. It has no keyboard and no "
                        "screen, and nobody is standing beside it. "
                        "This used to be a job for a technician on "
                        "site with a crash cart, which is "
                        + term(
                            "crash cart",
                            "a trolley carrying a screen and keyboard",
                        )
                        + ", and a USB stick. With iDRAC you do the job "
                        "from your chair. iDRAC is a small computer "
                        "inside the server that looks after it. It "
                        "started up the moment the power cords were "
                        "pushed in. So the server can already be "
                        "reached over the network, before its main "
                        "processor has run anything at all."
                    )
                ),
                expert=(
                    "A freshly racked server in a remote colo: no OS, no "
                    "console, no hands. iDRAC booted on AC, so it is "
                    "reachable before any host code has run, and the "
                    "crash cart is not needed."
                ),
            )
        ),
        (
            L(
                standard=(
                    "The flow is entirely out-of-band. You open the HTML5 web console "
                    "on iDRAC's dedicated management port, launch Virtual Console to "
                    "see the real screen, and use Virtual Media to mount an "
                    "installer ISO from your workstation as if it were a USB drive on "
                    "the front of the server. You power the host on remotely, watch it "
                    "POST, and drive the installer — or hand the whole job to the "
                    "Lifecycle Controller, which can deploy a supported OS from its "
                    "own driver repository with no external media at all."
                ),
                novice=(
                    "Everything happens out-of-band. That means it goes "
                    "through the management controller and its own "
                    "network port, not through the server's own operating "
                    "system or its ordinary network ports. You open "
                    "iDRAC's web page in a browser. You start Virtual "
                    "Console to see the server's real screen. You use "
                    "Virtual Media to offer the server an installation "
                    "disc, which is really an ISO file on your own "
                    "computer, as if it were a USB drive plugged into the "
                    "front. Then you switch the server on from where you "
                    "sit, watch it run its start-up checks (called POST), "
                    "and work through the installer yourself. Or you give "
                    "the whole job to the Lifecycle Controller, a tool "
                    "built into iDRAC. It can install a supported "
                    "operating system using drivers it carries with it, "
                    "with no disc or file from you at all."
                ),
                expert=(
                    "Fully out-of-band: HTML5 console on the dedicated "
                    "port, Virtual Console for the screen, Virtual Media "
                    "to mount the ISO, remote power-on, watch POST, drive "
                    "the installer. Or let the Lifecycle Controller "
                    "deploy a supported OS from its own driver "
                    "repository."
                ),
            )
        ),
        (
            L(
                standard=(
                    "None of this needs an agent in the operating system, because "
                    "there is no operating system yet — that is the point. The "
                    "management plane is separate from the production plane, so it can "
                    "build the production plane from nothing. The one prerequisite is "
                    "the license: Virtual Console and Virtual Media are Enterprise "
                    "features, which is why lights-out shops standardize on Enterprise "
                    "or above across the fleet."
                ),
                novice=(
                    "Many management tools need a helper program, called "
                    "an agent, running inside the operating system. None "
                    "is needed here, and none could be, because there is "
                    "no operating system yet. That is the whole idea. The "
                    "management side of the server is separate from the "
                    "side that does the real work, so it can build the "
                    "working side starting from nothing. There is one "
                    "condition, and it is the license. Virtual Console "
                    "and Virtual Media come only with Enterprise. That is "
                    "why organisations that run their datacenters with "
                    "nobody on site buy Enterprise or a higher license "
                    "for every server."
                ),
                expert=(
                    "No in-band agent, because there is no OS: the "
                    "management plane is separate and builds the "
                    "production plane from nothing. Prerequisite: Virtual "
                    "Console and Virtual Media are Enterprise features, "
                    "hence Enterprise or above fleet-wide."
                ),
            )
        ),
    ],
    config=[
        UseCaseItem(
            category_id="license", option_id="lic-enterprise", qty=1,
            rationale=(
                "Virtual Console and Virtual Media are Enterprise features — "
                "the whole scenario depends on them."
            ),
        ),
        UseCaseItem(
            category_id="network", option_id="net-dedicated", qty=1,
            rationale=(
                "A dedicated management port so the server is reachable "
                "before any host NIC is even configured."
            ),
        ),
        UseCaseItem(
            category_id="presence", option_id="pres-vconsole", qty=1,
            rationale="See the real console — POST, boot menu, installer — remotely.",
        ),
        UseCaseItem(
            category_id="presence", option_id="pres-vmedia", qty=1,
            rationale="Mount the installer ISO to the headless server across the network.",
        ),
        UseCaseItem(
            category_id="lifecycle", option_id="lc-controller", qty=1,
            rationale=(
                "Alternative to media entirely: deploy the OS from the "
                "on-board driver repository."
            ),
        ),
        UseCaseItem(
            category_id="interface", option_id="if-webgui", qty=1,
            rationale="The point-and-click surface a human drives the install from.",
        ),
    ],
    outcomes=[
        Stat(label="Technician trips", value="Zero"),
        Stat(label="Reachable", value="Before the host has an OS"),
        Stat(label="License", value="Enterprise (console + media)"),
        Stat(label="Media", value="Remote ISO or on-board LC repo"),
    ],
)

FLEET_AUTOMATION = UseCase(
    id="fleet-automation",
    title="Zero-touch fleet provisioning",
    summary=(
        "Bring a rack of identical servers to a known-good configuration "
        "automatically, with no one configuring them one by one."
    ),
    narrative=[
        (
            L(
                standard=(
                    "The scenario: fifty servers arrive for a new cluster. Configuring "
                    "each one by hand — BIOS settings, RAID layout, iDRAC network, "
                    "boot order — is slow and, worse, inconsistent; the one server "
                    "somebody fat-fingered is the one that pages you at 3 a.m. months "
                    "later. The goal is to make configuration a versioned artifact, "
                    "applied identically and automatically."
                ),
                novice=(
                    "Fifty servers arrive for a new cluster, a group of "
                    "machines meant to work as one. Each needs the same "
                    "settings: the BIOS options, how the disks are "
                    "grouped (the RAID layout), iDRAC's own network "
                    "address, and the order of devices to start from. "
                    "Doing that by hand fifty times is slow. Worse, it is "
                    "never quite the same twice. The one server where "
                    "somebody mistyped a setting is the one that wakes "
                    "you at 3 a.m. months later. The aim is to turn the "
                    "setup into a file. The file is kept under version "
                    "control, and it is applied to every server "
                    "automatically and in exactly the same way."
                ),
                expert=(
                    "Fifty servers for a new cluster. Hand configuration "
                    "of BIOS, RAID, iDRAC network and boot order is slow "
                    "and inconsistent. The goal: configuration as a "
                    "versioned artifact, applied identically and "
                    "automatically."
                ),
            )
        ),
        (
            L(
                standard=(
                    "iDRAC and the Lifecycle Controller make the fleet self-"
                    "configuring. A Server Configuration Profile captures a golden "
                    "machine's entire setup — BIOS, iDRAC, RAID, NIC — as one file. "
                    "With Zero-Touch Provisioning, each new server on first power-on "
                    "reaches a provisioning service, pulls that profile, and applies "
                    "it before anyone logs in. Everything is driven over the Redfish "
                    "API, so the whole process lives in the same infrastructure-as-"
                    "code pipeline as the rest of the estate, and System Lockdown Mode "
                    "then freezes the result against drift."
                ),
                novice=(
                    "iDRAC and its built-in Lifecycle Controller let the "
                    "servers set themselves up. First, one server is "
                    "configured exactly right. Its whole setup is saved "
                    "as a single file called a Server Configuration "
                    "Profile, covering the BIOS, iDRAC, the disk grouping "
                    "and the network ports. Then Zero-Touch Provisioning "
                    "takes over. The first time each new server gets "
                    "power, it contacts a provisioning service on the "
                    "network, downloads that file and applies it, before "
                    "any person has logged in. All of it is controlled "
                    "through Redfish, the interface that programs use to "
                    "talk to iDRAC. So the process sits in the same set "
                    "of scripts as everything else the organisation runs, "
                    "a practice called infrastructure as code. At the "
                    "end, System Lockdown Mode freezes the settings so "
                    "they cannot slowly drift away from the file."
                ),
                expert=(
                    "A Server Configuration Profile captures the golden "
                    "machine (BIOS, iDRAC, RAID, NIC). Zero-Touch "
                    "Provisioning has each server pull and apply it on "
                    "first power-on. All over Redfish, in the "
                    "infrastructure-as-code pipeline; System Lockdown "
                    "Mode then freezes the result."
                ),
            )
        ),
        (
            L(
                standard=(
                    "This is where a dedicated management network and a consistent "
                    "license tier stop being nice-to-haves. Automatic server "
                    "configuration is an Enterprise feature; the dedicated NIC keeps "
                    "provisioning traffic off production; and lockdown ensures the "
                    "carefully-applied profile is the profile that is still there next "
                    "quarter. The payoff is fifty servers that are genuinely identical."
                ),
                novice=(
                    "Two things that sound optional turn out to be "
                    "necessary here. One is a separate network for "
                    "management, and the other is having the same license "
                    "on every server. Letting a server configure itself "
                    "automatically needs an Enterprise license. The "
                    "dedicated management port keeps all the setup "
                    "traffic away from the network the business runs on. "
                    "And lockdown makes sure the profile that was applied "
                    "so carefully is still the one in place three months "
                    "later. The reward is fifty servers that really are "
                    "identical."
                ),
                expert=(
                    "Automatic server configuration needs Enterprise, the "
                    "dedicated NIC keeps provisioning off production, and "
                    "lockdown holds the profile in place. Result: fifty "
                    "genuinely identical servers."
                ),
            )
        ),
    ],
    config=[
        UseCaseItem(
            category_id="license", option_id="lic-enterprise", qty=1,
            rationale="Automatic server configuration (incl. ZTP) is an Enterprise feature.",
        ),
        UseCaseItem(
            category_id="interface", option_id="if-redfish", qty=1,
            rationale="Drives the whole flow from the same IaC pipeline as everything else.",
        ),
        UseCaseItem(
            category_id="lifecycle", option_id="lc-scp", qty=1,
            rationale="Captures the golden config as one importable file.",
        ),
        UseCaseItem(
            category_id="lifecycle", option_id="lc-ztp", qty=1,
            rationale="Each server pulls and applies the profile on first power-on, untouched.",
        ),
        UseCaseItem(
            category_id="network", option_id="net-dedicated", qty=1,
            rationale="Keeps provisioning traffic on an isolated management network.",
        ),
        UseCaseItem(
            category_id="security", option_id="sec-lockdown", qty=1,
            rationale="Freezes the applied configuration against later drift.",
        ),
    ],
    outcomes=[
        Stat(label="Per-server touch", value="None after racking"),
        Stat(label="Config", value="One versioned profile, applied to all"),
        Stat(label="Consistency", value="Locked against drift"),
        Stat(label="Driven by", value="Redfish + Lifecycle Controller"),
    ],
)

PREDICTIVE_TELEMETRY = UseCase(
    id="predictive-telemetry",
    title="Predictive telemetry at scale",
    summary=(
        "Stream fine-grained health and performance data off every server so "
        "failures are caught weeks before they cause an outage."
    ),
    narrative=[
        (
            L(
                standard=(
                    "The scenario: a large fleet where the expensive failures are the "
                    "ones nobody saw coming — a fan slowly losing RPM, an inlet "
                    "temperature creeping up, a PSU drawing more than its neighbors. "
                    "Polling each server occasionally over SNMP catches these late, if "
                    "at all. What is needed is a continuous, high-resolution feed of "
                    "what every machine is actually doing."
                ),
                novice=(
                    "Think of a very large number of servers. The "
                    "failures that cost the most are the ones nobody saw "
                    "coming. A fan is slowly losing speed. The air going "
                    "into a server is getting warmer by a little each "
                    "week. One power supply is drawing more than the ones "
                    "beside it. The usual method is to ask each server "
                    "for a reading now and then, using an older protocol "
                    "called SNMP. That finds problems like these late, or "
                    "not at all. What is needed is a steady, detailed "
                    "stream of readings showing what every machine is "
                    "actually doing."
                ),
                expert=(
                    "At fleet scale the costly failures are slow ones: a "
                    "fan losing RPM, inlet temperature creeping, a PSU "
                    "out of line with its neighbours. Occasional SNMP "
                    "polling sees them late. A continuous high-resolution "
                    "feed is needed."
                ),
            )
        ),
        (
            L(
                standard=(
                    "iDRAC Datacenter turns the always-running monitoring engine into "
                    "a telemetry source: it streams detailed metric reports — "
                    "temperatures, power, fan speeds, performance counters — out to an "
                    "external collector over Redfish at configurable rates. Feed that "
                    "into an analytics stack and drift becomes visible as a trend line "
                    "long before it becomes an alert, so parts get replaced on a "
                    "maintenance window instead of at 3 a.m. The advanced power and "
                    "thermal controls in the same tier then let you act on what you "
                    "see — capping draw during a rack-level crunch, for instance."
                ),
                novice=(
                    "iDRAC already watches the server's sensors all the "
                    "time. The Datacenter license turns that into a "
                    "stream of readings, called telemetry. iDRAC sends "
                    "detailed reports of temperatures, power, fan speeds "
                    "and performance to a separate computer that collects "
                    "them. It uses Redfish to do so, and how often it "
                    "sends them can be set. Put those readings into "
                    "software that analyses them, and a slow change shows "
                    "up as a line sloping upward on a chart long before "
                    "it sets off an alarm. A part can then be replaced "
                    "during planned maintenance, not in an emergency at 3 "
                    "a.m. The same license adds finer control of power "
                    "and heat, so you can act on what you see. One "
                    "example is limiting how much power servers may draw "
                    "when a whole rack is running short."
                ),
                expert=(
                    "iDRAC Datacenter streams metric reports "
                    "(temperature, power, fan speed, performance "
                    "counters) to an external collector over Redfish at "
                    "configurable rates. Drift shows as a trend before it "
                    "is an alert, so parts are swapped in a maintenance "
                    "window. The tier's power and thermal controls let "
                    "you act, for example by capping draw."
                ),
            )
        ),
        (
            L(
                standard=(
                    "Because the management controller is out-of-band, this telemetry "
                    "keeps flowing even when the host is unhealthy or wedged — you can "
                    "watch a server misbehave and reach it to intervene when an "
                    "in-band agent would already be gone. The cost of entry is the "
                    "Datacenter license (telemetry streaming is exclusive to it) and "
                    "hardening the management plane itself, since it now carries the "
                    "keys to the whole fleet's health data."
                ),
                novice=(
                    "iDRAC is out-of-band: it is a separate computer from "
                    "the server's main processor, with its own "
                    "connection. So the readings keep coming even when "
                    "the server itself is unwell or has frozen. You can "
                    "watch a server misbehave and still reach it to step "
                    "in. A monitoring program running inside the server's "
                    "operating system would have stopped by then. There "
                    "are two costs. One is the Datacenter license, "
                    "because no other license includes telemetry "
                    "streaming. The other is the work of securing the "
                    "management network itself, because it now carries "
                    "the health data of every server the organisation "
                    "owns."
                ),
                expert=(
                    "Being out-of-band, the telemetry survives an "
                    "unhealthy or wedged host, where an in-band agent "
                    "would be gone. Cost: the Datacenter license "
                    "(telemetry streaming is exclusive to it) and "
                    "hardening of the management plane that now carries "
                    "fleet-wide health data."
                ),
            )
        ),
    ],
    config=[
        UseCaseItem(
            category_id="license", option_id="lic-datacenter", qty=1,
            rationale="Telemetry streaming and advanced thermal/power are Datacenter-only.",
        ),
        UseCaseItem(
            category_id="lifecycle", option_id="lc-telemetry", qty=1,
            rationale="The high-rate metric feed itself — the point of the build.",
        ),
        UseCaseItem(
            category_id="interface", option_id="if-redfish", qty=1,
            rationale="The transport telemetry reports are pushed over, into the collector.",
        ),
        UseCaseItem(
            category_id="network", option_id="net-dedicated", qty=1,
            rationale="Keeps the metric stream off production and flowing when the host is down.",
        ),
        UseCaseItem(
            category_id="security", option_id="sec-mfa", qty=1,
            rationale="The management plane now holds fleet-wide health data — guard its logins.",
        ),
    ],
    outcomes=[
        Stat(label="Failure warning", value="Weeks, not minutes"),
        Stat(label="Data rate", value="Streamed, configurable"),
        Stat(label="Works when", value="Host is unhealthy or off"),
        Stat(label="License", value="Datacenter (telemetry-exclusive)"),
    ],
)

USE_CASES: list[UseCase] = [
    LIGHTS_OUT_DEPLOY,
    FLEET_AUTOMATION,
    PREDICTIVE_TELEMETRY,
]
