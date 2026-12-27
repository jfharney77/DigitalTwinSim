"""The traces this twin can play, as data: the bring-up, and the failure
scenario. ``sources`` carry the documents each scenario's behaviour is drawn
from; ``basis`` says in one sentence what is sourced and what is illustrative.
The traces themselves live in the pure engine."""

from __future__ import annotations

from .leveling import L
from .models import ScenarioInfo, SourceLink

DEFAULT_SCENARIO = "bring-up"

SCENARIOS: list[ScenarioInfo] = [
    ScenarioInfo(
        id="bring-up",
        name="Bring-up",
        summary=L(
            novice=(
                "The management computer inside the server starting itself, "
                "from the moment the power cord goes in. The server stays "
                "switched off the whole time."
            ),
            standard=(
                "iDRAC's own firmware bring-up, from AC applied to ready and "
                "watching. The host stays powered off throughout."
            ),
            expert="BMC bring-up from AC to ready; host off throughout.",
        ),
        intro=L(
            novice=(
                "Plug in a Dell PowerEdge server and, before anyone presses "
                "its power button, a small computer inside it starts up by "
                "itself. It is called iDRAC, and its job is to look after the "
                "big server: check its health and let an administrator "
                "control it from far away. A trickle of standby power wakes "
                "iDRAC's chip. The chip checks that its own software has not "
                "been tampered with, starts that software, and then opens "
                "the web page and the other tools administrators use. Only "
                "after that can anyone reach the server to switch it on. "
                "Play the trace and watch each stage light up the block it "
                "runs in."
            ),
            standard=(
                "Plug in a PowerEdge and, seconds before the host can do "
                "anything, a small always-on computer boots inside it: "
                "iDRAC, the management controller. Standby power wakes its "
                "SoC, a Root of Trust verifies its firmware, embedded Linux "
                "comes up, and the management services — web console, "
                "Redfish, Lifecycle Controller, sensor monitoring — come "
                "online. Only then is the server reachable to be powered "
                "on. Play the trace and watch each stage light up the block "
                "it runs in."
            ),
            expert=(
                "BMC cold start on standby power: SoC reset, Root of Trust "
                "verification, embedded Linux, then web console, Redfish, "
                "Lifecycle Controller and monitoring. Host off throughout."
            ),
        ),
        phases=["off", "standby", "reset", "bootldr", "kernel", "services", "ready"],
        hero_label="init progress",
        basis="Order and mechanism follow Dell's iDRAC9 documentation; watts and timings are illustrative.",
    ),
    ScenarioInfo(
        id="firmware-update-rollback",
        name="Firmware rollback",
        summary=L(
            novice=(
                "An update to the management computer's software goes wrong. "
                "The new copy fails its safety check when it starts, so the "
                "management computer goes back to the old copy on its own. "
                "The server keeps running the whole time. What is lost, for "
                "about two minutes, is the ability to manage it."
            ),
            standard=(
                "An iDRAC firmware update is uploaded, signature-verified and "
                "staged to the inactive flash partition. iDRAC restarts, the "
                "new image fails its boot check, and the bootloader rolls "
                "back to the previous partition. The host stays up "
                "throughout: management is lost for a bounded time, the "
                "workload is not."
            ),
            expert=(
                "Signed update staged to the inactive partition; boot check "
                "fails; automatic fallback to the running image in A. Host up throughout; "
                "management outage bounded."
            ),
        ),
        intro=L(
            novice=(
                "An administrator updates the software of iDRAC, the small "
                "management computer inside the server, while the server "
                "itself carries on with its work. iDRAC first checks that "
                "the update really came from Dell. It then writes the new "
                "software into the spare half of its storage chip, not the "
                "half it is running from. iDRAC restarts, the new copy "
                "fails its safety check, and iDRAC goes back to the old "
                "copy by itself. For about two minutes (an example figure) "
                "nobody can manage the server. The server never switches "
                "off. Play the trace and watch which numbers move and which "
                "do not."
            ),
            standard=(
                "An administrator updates iDRAC's firmware while the host "
                "runs its workload. The package is signature-checked and "
                "written to the flash partition iDRAC is not running from. "
                "iDRAC restarts, the new image fails its boot check, and "
                "the bootloader goes back to the old partition by itself. "
                "Management is dark for about two minutes, an illustrative "
                "figure. The host never changes power state. Play the trace "
                "and watch which numbers move and which do not."
            ),
            expert=(
                "Signed update staged to the inactive partition; boot-time "
                "verification rejects it; the bootloader falls back to A. "
                "Management dark for about two minutes (illustrative); host "
                "power state unchanged."
            ),
        ),
        phases=[
            "ready",
            "upload",
            "verify",
            "stage",
            "reboot",
            "bootcheck",
            "rollback",
            "restored",
        ],
        hero_label="management outage",
        basis=(
            "Sourced: signed packages (SHA-256, RSA-2048) and "
            "abort-on-failed-validation, two iDRAC images to ensure a "
            "bootable iDRAC, no server reboot for an iDRAC update, rollback "
            "or reset, and SD card or TFTP recovery. Sourced with a "
            "qualification: RED007 is published for iDRAC7 and iDRAC8, and "
            "the SUP0516, RAC0182, SUP0520 sequence is published for an "
            "iDRAC10 case on 17G servers, so the identifiers are Dell's and "
            "the generation is not this twin's. Inferred: that the switch "
            "to the other image is automatic, which Dell's two-image KB "
            "implies and does not describe. Reported rather than "
            "documented: the fans ramping up while iDRAC is away. "
            "Illustrative: every timing, the version strings, the partition "
            "letters, the cause of the failed boot check, the single boot "
            "attempt, and the RAC0182 reason text. Real failures do not "
            "always recover this cleanly."
        ),
        sources=[
            SourceLink(
                label="Dell iDRAC9 Security Configuration Guide: signed firmware updates, rollback to a prior trusted version",
                url="https://www.dell.com/support/manuals/en-us/idrac9-lifecycle-controller-v5.x-series/idrac9_security_configuration_guide/signed-firmware-updates?guid=guid-fea7bf03-d09a-4492-b782-be09234c037a&lang=en-us",
            ),
            SourceLink(
                label="Dell KB 000120131: iDRAC recovery procedure (two operating-system images, SD card and TFTP recovery)",
                url="https://www.dell.com/support/kbdoc/en-us/000120131/poweredge-idrac-recovery-procedure-with-firmimg-d7",
            ),
            SourceLink(
                label="Dell KB 000213056: rolling back iDRAC9 firmware (no server reboot required)",
                url="https://www.dell.com/support/kbdoc/en-us/000213056/steps-to-roll-back-idrac9-firmware-via-idrac9-gui",
            ),
            SourceLink(
                label="Dell KB 000343194 (iDRAC10 on 17G): a failed iDRAC update in the Lifecycle log (SUP0516, RAC0182, SUP0520), and a case that needed AC power removed",
                url="https://www.dell.com/support/kbdoc/en-us/000343194/customer-may-notice-idrac-update-failure-from-1-20-25-52-to-1-20-50-50-on-17g-servers",
            ),
            SourceLink(
                label="Dell KB 000126703: resetting iDRAC (only the iDRAC reboots; the running operating system is not affected)",
                url="https://www.dell.com/support/kbdoc/en-us/000126703",
            ),
            SourceLink(
                label="Dell KB 000135299 (iDRAC7/iDRAC8): RED007, unable to verify the update package signature",
                url="https://www.dell.com/support/kbdoc/en-us/000135299/idrac7-idrac8-red007-error-when-applying-latest-idrac-firmware-from-out-of-band-interface",
            ),
            SourceLink(
                label="Dell Community: reconnecting to the management port after an iDRAC9 7.00 update",
                url="https://www.dell.com/community/en/conversations/poweredge-hardware-general/idrac9-update-to-ver7000000-problems-reconnecting-to-management-port-after-flash/64c105fcf4ccf8a8decf4e66",
            ),
            SourceLink(
                label="Dell white paper: Cyber Resilient Security in PowerEdge Servers",
                url="https://dl.dell.com/manuals/common/dell-emc-poweredge-cyber-resilient-security.pdf",
            ),
        ],
    ),
    ScenarioInfo(
        id="predictive-failure",
        name="Predictive failure",
        summary=L(
            novice=(
                "Over sixty days a cooling fan and a power supply slowly "
                "wear out. The management computer's readings show it "
                "happening, a line drawn through the readings says when "
                "each part will give up, and both are changed before that "
                "day. Beside it is the same sixty days with no line drawn, "
                "which ends with the server losing power. The wear and the "
                "line are a teaching model, not a Dell feature."
            ),
            standard=(
                "Sixty days of daily readings on a working host. A fan "
                "bearing and a power supply wear along a knee-shaped curve; "
                "a rolling trend line projects when each reaches its limit; "
                "each is swapped in a planned window first. The same wear "
                "without the trend ends in a host outage. The detector and "
                "the wear model are illustrative."
            ),
            expert=(
                "Fan-bearing and supply wear over 60 days; rolling "
                "least-squares projection triggers planned swaps; "
                "counterfactual ends in an overcurrent trip. Illustrative "
                "model."
            ),
        ),
        intro=L(
            novice=(
                "A server's parts rarely fail without warning. A fan "
                "bearing gets stiff and the fan turns a little slower each "
                "week. A power supply wastes a little more electricity as "
                "heat. iDRAC, the small management computer inside the "
                "server, reads these things all day. This page plays sixty "
                "days of those readings. Watch the dots fall, watch the "
                "line that is fitted through them reach forward to the "
                "limit, and watch each part get changed before it stops. "
                "The second chart shows the same days when nobody draws "
                "the line. The wear, the limits and the line are a model "
                "built for this lesson. Dell documents the readings, the "
                "logbook and the alerts, not this prediction."
            ),
            standard=(
                "iDRAC's day job is watching hardware. This trace plays "
                "sixty days of it: a fan bearing and a power supply wear "
                "slowly, then faster, and seeded noise hides the start. A "
                "rolling least-squares line through the last ten days "
                "projects when each reading reaches its limit; when that "
                "is a week away or less, a warning is logged, an alert "
                "goes out and a service window is booked. Beside it runs "
                "the same seed with no trend line, which ends with a "
                "seized fan and a host that loses power. The readings, the "
                "System Event Log, the alert routes and telemetry "
                "streaming are Dell's. The wear model and the detector are "
                "this twin's illustration."
            ),
            expert=(
                "Sixty daily readings of fan speed and supply efficiency "
                "under seeded noise; power-law wear after onset; rolling "
                "ten-day least-squares fit on the linearised wear index; "
                "alert at a projected crossing within seven days. "
                "Counterfactual on the same seed ends in an overcurrent "
                "trip. Detector illustrative."
            ),
        ),
        phases=[
            "baseline",
            "fan-alert",
            "fan-window",
            "psu-watch",
            "psu-alert",
            "psu-window",
            "renewed",
        ],
        hero_label="days of warning",
        basis=(
            "Sourced: iDRAC monitors fans and power supplies without an "
            "agent, keeps a System Event Log and Lifecycle Controller "
            "logs, and sends alerts by email, SNMP and remote syslog; "
            "telemetry streaming needs the Datacenter licence and pushes "
            "reports over Redfish server-sent events, a Redfish "
            "subscription or remote syslog; the Fan Sensor report carries one "
            "metric, RPMReading, sensed every five seconds; FAN0000 and "
            "FAN0001 report fan speed below the lower warning and lower "
            "critical thresholds; one of two supplies in redundant mode "
            "can be removed without shutting the server down. Sourced with "
            "a qualification: Dell's telemetry article says the stream can "
            "be fed to analytics tools to predict failures, so the "
            "prediction it describes is done outside iDRAC. Not found in "
            "any Dell document read for this scenario: a fan-bearing or "
            "power-supply trend predictor inside iDRAC. Dell's support "
            "page lists predictive failures and names drive SMART alerts "
            "as the example. Not confirmed: which metrics the PSU Metrics "
            "telemetry report carries. Illustrative: the wear curves, "
            "every threshold value, the efficiency sensor and its noise, "
            "the trend detector and its rule, the log wording, the load, "
            "the two-day service window and every day number. The fan "
            "airflow, fan power, heat balance, supply efficiency curve and "
            "overcurrent trip are copied from this repo's R760 thermal "
            "twin, where most are estimates. The derivation is in MODEL.md."
        ),
        sources=[
            SourceLink(
                label="Dell iDRAC Telemetry Reference Guide: telemetry requires an iDRAC Datacenter license; lists the Fan Sensor and PSU Metrics reports",
                url="https://www.dell.com/support/manuals/en-us/oth-r760xl/idrac_telemetry_reference_guide_pub",
            ),
            SourceLink(
                label="Dell iDRAC Telemetry Reference Guide, Fan Sensor: one metric, RPMReading, sensing interval 5 seconds",
                url="https://www.dell.com/support/manuals/en-us/oth-r760xl/idrac_telemetry_reference_guide_pub/fan-sensor?guid=guid-70eed74a-9b0a-4337-8ae3-2d910ef03a74&lang=en-us",
            ),
            SourceLink(
                label="Dell Info Hub: Transform Datacenter Analytics with iDRAC9 Telemetry Streaming (Datacenter licence, Redfish SSE, subscription, remote syslog; telemetry fed to analytics tools to predict failure events)",
                url="https://www.dell.com/en-us/infohub/articles/transform-datacenter-analytics-with-idrac9-telemetry-streaming",
            ),
            SourceLink(
                label="Dell KB 000178016: iDRAC9 support and management guide (agent-free monitoring of fans and PSUs, predictive failures including drive SMART alerts, SEL and Lifecycle Controller logs, email alerting, remote syslog, telemetry streaming)",
                url="https://www.dell.com/support/kbdoc/en-us/000178016/support-for-integrated-dell-remote-access-controller-9-idrac9",
            ),
            SourceLink(
                label="Dell KB 000391086: troubleshooting FAN0000 and FAN0001 (fan speed below the lower warning and lower critical thresholds)",
                url="https://www.dell.com/support/kbdoc/en-ee/000391086/poweredge-fan0000-and-fan0001-errors",
            ),
            SourceLink(
                label="Dell KB 000127944: troubleshooting a server power supply unit (one of two redundant supplies can be removed without shutting down; replace one at a time)",
                url="https://www.dell.com/support/kbdoc/en-us/000127944/how-to-dell-server-tutorial-about-power-supply-units-psu",
            ),
        ],
    ),
    ScenarioInfo(
        id="memory-ce-history",
        name="Which DIMM to replace",
        summary=L(
            novice=(
                "Three memory sticks log errors that were fixed in time. The one with the most "
                "errors is the safest of the three. The twin reads where the errors land in each "
                "chip and works out which stick to replace, which to repair and which to keep."
            ),
            standard=(
                "Twelve weeks of correctable memory errors on three DIMMs. The addresses, not the "
                "count, tell a bad cell from a bad row, bank or device, and the fault mode gives the "
                "odds of an uncorrectable error. The noisiest DIMM is not the one replaced."
            ),
            expert=(
                "CE addresses to a fault-mode posterior, then P(UE) by horizon from a CTMC; "
                "keep, PPR or replace per DIMM."
            ),
        ),
        intro=L(
            novice=(
                "Memory chips develop faults. Most are tiny, a single cell; some are a whole row, a "
                "column, a bank, or the entire chip. The server's error correction fixes the errors "
                "these faults cause, and iDRAC logs each fix with the address where it happened. "
                "This scenario plays twelve weeks of that log for three memory sticks (DIMMs). Watch "
                "the bars: they show what kind of fault the twin thinks each chip has, and how likely "
                "it is to cause an error nobody can fix. The answer is not the stick with the most "
                "errors."
            ),
            standard=(
                "iDRAC logs every correctable memory error (CE) with its DIMM and, where the platform "
                "decodes it, the device, bank, row and column. This scenario reads twelve weeks of "
                "that log into a posterior over fault modes per device, then into the probability of "
                "an uncorrectable error (UE) over a horizon, and one action per DIMM. Move the "
                "horizon and the growth setting to see when the fault mode matters."
            ),
            expert=(
                "Twelve weeks of CEs on three DIMMs: per-device mode posterior from distinct "
                "bank/row/column counts, P(UE) from a uniformised CTMC with escalation, action by "
                "threshold."
            ),
        ),
        phases=["quiet", "first-errors", "patterns", "widening", "verdict"],
        hero_label="correctable errors",
        basis=(
            "Sourced: the DDR5 16 Gb x4 device's 32 banks, rows R0 to R15 and columns C0 to C10 "
            "(Micron's addendum, Table 1); a fault rate of 25 FIT per device and the mode mix of "
            "Hopper's DDR3 memory (Sridharan et al., ASPLOS 2015, section 7.2 and Table 2); that "
            "counting errors instead of faults misleads (the same paper, section 7); that certain "
            "correctable errors schedule post-package repair, which runs at the next reboot and "
            "maps in a spare row (Dell KB 000053203, DDR4 Intel generation). Not found in any "
            "document read: which ECC each PowerEdge, processor and DIMM width provide (Dell's "
            "memory RAS paper refused the fetch), whether 16G PowerEdge BIOS exposes PPR, and any "
            "published rate at which faults widen. Illustrative: ten devices per codeword, "
            "device-correcting ECC, the growth settings, the 0.1% threshold, the three faults, "
            "their addresses and their error times, and the log wording. The recommendation is "
            "the twin's model, not Dell's policy. The derivation is in spec_memfault.md."
        ),
        sources=[
            SourceLink(
                label="Sridharan et al., Memory Errors in Modern Systems: The Good, The Bad, and The Ugly (ASPLOS 2015): Table 2 DRAM fault modes in Hopper; 25 FIT per device; counting errors versus faults",
                url="https://pages.cs.wisc.edu/~remzi/Classes/739/Web/Papers/memoryerrors-asplos15.pdf",
            ),
            SourceLink(
                label="Micron 16Gb DDR5 SDRAM addendum (MT60B4G4, die revision D), Table 1: 16Gb addressing; on-die ECC; sPPR and hPPR",
                url="https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/7969/16gb-ddr5-sdram-dierevd.pdf",
            ),
            SourceLink(
                label="Dell KB 000053203: DDR4 self-healing with Intel Xeon Scalable processors (post-package repair scheduled by correctable errors, run at the next reboot)",
                url="https://www.dell.com/support/kbdoc/en-aw/000053203/what-is-ddr4-self-healing-on-dell-poweredge-servers-with-intel-xeon-scalable-processors?lang=en",
            ),
        ],
    ),
]

SCENARIO_BY_ID = {s.id: s for s in SCENARIOS}
