"""What a telemetry reporting interval costs (DCI-284).

Pure: inputs in, one :class:`TelemetryResponse` out. No clock, no I/O.

Three places pay for a shorter interval, and iDRAC sets a floor under it:

    per server   = metrics x bytes per value x 8 / seconds between samples
    per switch   = servers per switch x per server, against the uplink
    at collector = fleet x metrics x bytes per value / seconds, to parse
    on disk      = fleet x metrics x stored bytes per sample / seconds, to keep

Every limit is then asked one question: at what interval would it break?
The limit with the longest answer breaks first as the interval shortens.

**What is read from Dell, and what is not.** Read on 2026-12-19 (``SOURCES``):
the minimum report interval, which two Dell white papers give differently
(5 s in June 2020 for firmware 4.00, 10 s in May 2021 for custom reports on
4.40 and later); the 60 s Dell recommends as a minimum for its large reports;
that a report carries every device poll inside its interval (5 s polls in a
60 s report are 12 samples of each metric); the licence; and the list of
262 metric ids in 24 reports. One sample report in the 2020 paper was
measured: 179 bytes a value as compact JSON, 231 with the report's envelope
shared across its nine values. Dell's per-report table of interval bounds (the
Telemetry Reference Guide) answered 403 and was not read, so the twin uses the
two white papers' single figures and draws no per-report table.

**Estimates, all of them inputs:** 400 metric values a server, 250 bytes a
value on the wire, 48 servers on a 1 GbE uplink, 100 MB/s of JSON parsed per
core, eight collector cores, 30 days kept on 2 TB. The 1.37 bytes a stored
sample is the Gorilla paper's average on Facebook's own monitoring data, read
on the same day; on iDRAC's metrics it is an estimate too.
"""

from __future__ import annotations

from .leveling import L
from .models import (
    SourceLink,
    TelemetryBudget,
    TelemetryFloor,
    TelemetryInput,
    TelemetryLimit,
    TelemetryRequest,
    TelemetryResponse,
    TelemetryVerdict,
)

# --- inputs -------------------------------------------------------------------

METRICS = 400  # metric values a server reports each sample; estimate
BYTES_PER_VALUE = 250  # one MetricValue object in Redfish JSON; estimate
SERVERS_PER_SWITCH = 48  # a 48-port management switch, full
UPLINK_GBPS = 1.0  # that switch's uplink
PARSE_MB_S_PER_CORE = 100.0  # JSON a collector core parses; estimate
COLLECTOR_CORES = 8  # estimate
STORED_BYTES_PER_SAMPLE = 1.37  # Gorilla paper, on Facebook's data
RETENTION_DAYS = 30  # estimate
DISK_TB = 2.0  # estimate

#: What the spec this was built from assumed before the paper was read.
SPEC_STORED_BYTES_PER_SAMPLE = 1.4

# --- read from Dell -----------------------------------------------------------

IDRAC_FLOOR_S = 10  # May 2021 paper, custom reports, firmware 4.40 and later
IDRAC_FLOOR_EARLIER_S = 5  # June 2020 paper, firmware 4.00
IDRAC_RECOMMENDED_S = 60  # both papers, for the large reports
METRIC_IDS_LISTED = 262  # Dell's reference-tools README, counted
REPORTS_LISTED = 24  # the same README's own count

#: Measured on the sample PowerMetrics report in the June 2020 paper.
SAMPLE_REPORT_VALUES = 9
SAMPLE_VALUE_BYTES = 179  # mean of the nine values as compact JSON
SAMPLE_REPORT_BYTES = 2080  # the whole report as compact JSON

#: DCI-004's wear model reads one fan and supply record a day.
DAILY_MODEL_INTERVAL_S = 86_400

INTERVALS: tuple[int, ...] = (1, 5, 10, 15, 30, 60, 120, 300)
FLEETS: tuple[int, ...] = (48, 100, 500, 1000, 5000, 10_000, 50_000, 100_000)

SECONDS_PER_DAY = 86_400

BASICS = SourceLink(
    label="Dell white paper: Telemetry Streaming with iDRAC9, What You Need to Get Started (June 2020)",
    url="https://dl.dell.com/manuals/common/dell-emc-idrac9-telemetry-streaming-basics.pdf",
)
CUSTOM = SourceLink(
    label="Dell white paper: Telemetry Streaming with iDRAC9, Custom Reports Get Started (May 2021)",
    url="https://dl.dell.com/manuals/common/dell-emc-telemetry-customreports-getstarted.pdf",
)
TOOLS = SourceLink(
    label="Dell on GitHub: iDRAC Telemetry Reference Tools, the list of reports and metric ids",
    url="https://github.com/dell/iDRAC-Telemetry-Reference-Tools",
)
GORILLA = SourceLink(
    label="Pelkonen and others, Gorilla: A Fast, Scalable, In-Memory Time Series Database (VLDB 2015)",
    url="https://www.vldb.org/pvldb/vol8/p1816-teller.pdf",
)
SOURCES: list[SourceLink] = [BASICS, CUSTOM, TOOLS, GORILLA]

FLOORS: list[TelemetryFloor] = [
    TelemetryFloor(
        id="floor-later",
        seconds=IDRAC_FLOOR_S,
        what="Shortest report interval allowed, custom reports on firmware 4.40 and later",
        source=CUSTOM,
    ),
    TelemetryFloor(
        id="floor-earlier",
        seconds=IDRAC_FLOOR_EARLIER_S,
        what="Shortest report interval allowed, firmware 4.00",
        source=BASICS,
    ),
    TelemetryFloor(
        id="recommended",
        seconds=IDRAC_RECOMMENDED_S,
        what=(
            "Shortest interval Dell recommends for PowerMetrics, CPUMemMetrics, "
            "ThermalMetrics, GPUMetrics and the system usage report"
        ),
        source=CUSTOM,
    ),
]

INPUTS: list[TelemetryInput] = [
    TelemetryInput(
        id="metrics",
        label="Metric values a server sends each sample",
        value=METRICS,
        unit="values",
        basis="estimate",
        note=(
            f"Dell lists {METRIC_IDS_LISTED} metric ids in {REPORTS_LISTED} reports. A server "
            "sends one value for each fan, DIMM, drive and port, so the count depends "
            "on the build."
        ),
    ),
    TelemetryInput(
        id="bytes-per-value",
        label="Bytes a value takes on the wire",
        value=BYTES_PER_VALUE,
        unit="bytes",
        basis="estimate",
        note=(
            f"Measured on Dell's sample report: {SAMPLE_VALUE_BYTES} bytes a value as compact "
            f"JSON, {round(SAMPLE_REPORT_BYTES / SAMPLE_REPORT_VALUES)} with the report's "
            "envelope shared across its nine values."
        ),
    ),
    TelemetryInput(
        id="servers-per-switch",
        label="Servers on one management switch",
        value=SERVERS_PER_SWITCH,
        unit="servers",
        basis="estimate",
        note="A 48-port switch with every port used.",
    ),
    TelemetryInput(
        id="uplink",
        label="The switch's uplink",
        value=UPLINK_GBPS,
        unit="Gb/s",
        basis="estimate",
        note="One 1 GbE uplink, the slowest a management switch is likely to have.",
    ),
    TelemetryInput(
        id="parse-rate",
        label="JSON one collector core parses",
        value=PARSE_MB_S_PER_CORE,
        unit="MB/s",
        basis="estimate",
        note="It depends on the collector software. It is an input, not a product's figure.",
    ),
    TelemetryInput(
        id="collector-cores",
        label="Cores the collector has",
        value=COLLECTOR_CORES,
        unit="cores",
        basis="estimate",
        note="One small collector.",
    ),
    TelemetryInput(
        id="stored-bytes",
        label="Bytes a stored sample takes",
        value=STORED_BYTES_PER_SAMPLE,
        unit="bytes",
        basis="published",
        note=(
            "The Gorilla paper's average on Facebook's monitoring data. On iDRAC's "
            "metrics it is an estimate."
        ),
    ),
    TelemetryInput(
        id="retention",
        label="Days of samples kept",
        value=RETENTION_DAYS,
        unit="days",
        basis="estimate",
        note="",
    ),
    TelemetryInput(
        id="disk",
        label="Disk for stored samples",
        value=DISK_TB,
        unit="TB",
        basis="estimate",
        note="",
    ),
]

# --- prose --------------------------------------------------------------------

INTRO = L(
    standard=(
        "Telemetry streaming pushes metric reports from iDRAC to a collector. "
        "The reporting interval is the setting an operator changes, and its cost "
        "falls on the collector and its disk, not on the management network."
    ),
    novice=(
        "With the Datacenter licence, iDRAC can send its readings to another "
        "computer over and over without being asked. That computer is called a "
        "collector. You choose how many seconds pass between one batch of readings "
        "and the next. A shorter gap means more data. The network that carries it "
        "has plenty of room. The collector has to read all of it and keep some of "
        "it, and that is where the cost is."
    ),
    plain=(
        "iDRAC can send its readings to a collector on a timer. You set the timer. "
        "A shorter timer means more data, and the collector and its disk pay for "
        "it. The network hardly notices."
    ),
    technical=(
        "Streaming cost scales with one over the sample period. Wire load stays "
        "small next to a 1 GbE uplink, so collector parse rate and retained "
        "storage are the terms that grow."
    ),
    expert=(
        "Cost goes as 1/interval. Network is the last limit; parse and retention "
        "come first, and the iDRAC floor before both."
    ),
)

VERDICT_BELOW_FLOOR = L(
    standard=(
        "iDRAC will not take this interval. Dell's later paper allows 10 s at the "
        "shortest and its earlier paper allowed 5 s, so the controller's own "
        "minimum is the first limit, before anything downstream."
    ),
    novice=(
        "You cannot set a gap this short. Dell's documents give a shortest gap: "
        "10 seconds in the newer one and 5 seconds in the older one. So the first "
        "thing that stops you is iDRAC itself. The network, the collector and the "
        "disk have not been asked to do anything hard yet."
    ),
    plain=(
        "iDRAC refuses a gap this short. Dell's shortest is 10 seconds, or 5 in an "
        "older document. That limit comes before any other."
    ),
    technical=(
        "Below the report interval floor (10 s per the 2021 paper, 5 s per the "
        "2020 one). The controller rejects it before any downstream limit applies."
    ),
    expert="Below the iDRAC floor (10 s; 5 s in the 2020 paper). Not settable.",
)

VERDICT_FITS = L(
    standard=(
        "Everything fits. At this interval the uplink, the collector's cores and "
        "the disk all have room, and iDRAC's minimum is the limit you would reach "
        "first by going shorter."
    ),
    novice=(
        "This works. The network link, the collector's processor and its disk can "
        "all keep up with this much data. If you made the gap shorter, the first "
        "thing to stop you would be iDRAC's own shortest gap."
    ),
    plain=(
        "This fits. The network, the collector and the disk all have room. Going "
        "shorter, iDRAC's own minimum would stop you first."
    ),
    technical=(
        "All four limits hold. The first to break on a shorter interval is the "
        "controller's report interval floor."
    ),
    expert="All limits hold. Next to break: the iDRAC floor.",
)

VERDICT_FITS_DOWNSTREAM = L(
    standard=(
        "Everything fits at this interval, but with a fleet this large iDRAC's "
        "minimum is no longer the first limit. A downstream one breaks before the "
        "interval gets that short."
    ),
    novice=(
        "This works at this gap. With this many servers, though, the collector or "
        "its disk would run out before you got down to iDRAC's shortest gap. The "
        "bars show which one is closest to full."
    ),
    plain=(
        "This fits for now. With this many servers the collector or its disk "
        "would fill before you reached iDRAC's minimum."
    ),
    technical=(
        "All four limits hold here. At this fleet size a collector limit breaks "
        "at an interval longer than the controller's floor."
    ),
    expert="Holds here. At this fleet size a collector limit precedes the iDRAC floor.",
)

VERDICT_STORAGE = L(
    standard=(
        "The disk is the limit. The samples kept over the retention period come "
        "to more than the disk holds, while the network is still far from full."
    ),
    novice=(
        "The disk fills up. Every reading that is kept takes a little space, and "
        "over the days you keep them the total is more than the disk can hold. "
        "The network link is still mostly empty."
    ),
    plain=(
        "The disk is too small for this. The kept readings add up to more than it "
        "holds. The network still has room."
    ),
    technical=(
        "Retained samples exceed the disk at this interval and fleet size. The "
        "uplink share is still small."
    ),
    expert="Retention exceeds disk. Uplink still has headroom.",
)

VERDICT_PARSE = L(
    standard=(
        "The collector's processor is the limit. More JSON arrives each second "
        "than its cores can parse, while the network is still far from full."
    ),
    novice=(
        "The collector cannot keep up. The readings arrive as text that has to be "
        "read and taken apart, and more arrives each second than its processor "
        "can get through. The network link is still mostly empty."
    ),
    plain=(
        "The collector's processor is too slow for this. More data arrives than "
        "it can read. The network still has room."
    ),
    technical=(
        "Inbound JSON exceeds the collector's parse rate across its cores. The "
        "uplink share is still small."
    ),
    expert="Parse rate exceeded. Uplink still has headroom.",
)

VERDICT_NETWORK = L(
    standard=(
        "The management uplink is full. With these inputs that takes far more "
        "data per server than the defaults assume."
    ),
    novice=(
        "The network link out of the management switch is full. That only happens "
        "here if each server sends much more data than this page assumes to begin "
        "with."
    ),
    plain="The network link is full. It takes far more data per server than the defaults.",
    technical="Switch load exceeds the uplink. Not reachable with the default inputs.",
    expert="Uplink saturated. Unreachable on defaults.",
)

VERDICTS: list[TelemetryVerdict] = [
    TelemetryVerdict(id="idrac-minimum", text=VERDICT_BELOW_FLOOR),
    TelemetryVerdict(id="fits", text=VERDICT_FITS),
    TelemetryVerdict(id="fits-downstream-first", text=VERDICT_FITS_DOWNSTREAM),
    TelemetryVerdict(id="storage", text=VERDICT_STORAGE),
    TelemetryVerdict(id="parse", text=VERDICT_PARSE),
    TelemetryVerdict(id="network", text=VERDICT_NETWORK),
]

POLL_NOTE = L(
    standard=(
        "A report carries every poll made inside its interval. Dell's example: "
        "with a 5 s poll and a 60 s report, each report holds 12 samples of each "
        "metric. So a longer report interval sends less often but not less, and "
        "the figures here are for one sample of each metric a report."
    ),
    novice=(
        "iDRAC reads its sensors on one timer and sends reports on another. A "
        "report includes every reading taken since the last report. Dell's "
        "example is a reading every 5 seconds and a report every 60 seconds: "
        "each report then holds 12 readings of each sensor. So sending less "
        "often does not send less data unless the sensors are also read less "
        "often. The numbers on this page assume one reading of each sensor in "
        "each report."
    ),
    plain=(
        "A report holds every reading taken since the last one. Read every 5 "
        "seconds and report every 60, and each report has 12 readings of each "
        "sensor. The numbers here assume one reading a report."
    ),
    technical=(
        "Samples per report are the report interval over the device poll "
        "frequency (60 s over 5 s gives 12). Byte rate follows the poll period; "
        "the figures here take poll equal to report interval."
    ),
    expert="Bytes follow the poll period, not the report interval (60 s / 5 s = 12 samples).",
)

DAILY_NOTE = L(
    standard=(
        "The wear scenario on this twin reads one fan and one supply record a "
        "day. Any interval iDRAC allows is hundreds to thousands of times finer, "
        "so a trend over weeks does not need a short interval."
    ),
    novice=(
        "This twin has a scenario where a fan and a power supply slowly wear "
        "out. It looks at one reading a day. Even the longest gap on this page "
        "gives hundreds of readings a day. Watching something wear out over "
        "weeks does not need readings every few seconds."
    ),
    plain=(
        "The wear scenario uses one reading a day. Every gap on this page is far "
        "shorter than that. A slow trend does not need a short gap."
    ),
    technical=(
        "The predictive-failure scenario fits daily records. Every allowed "
        "interval oversamples that by a factor of 288 to 8,640."
    ),
    expert="The daily wear fit is oversampled 288 to 8,640 times at any allowed interval.",
)

LICENSE = "iDRAC Datacenter licence for most reports"

BASIS = (
    "Dell's minimum intervals and the report behaviour are read from Dell. Every "
    "rate, count and capacity is an estimate you can read in the inputs table."
)

# --- the model ------------------------------------------------------------------


def samples_per_report(poll_s: int, interval_s: int) -> int:
    """Samples of each metric in one report (Dell: 5 s and 60 s give 12)."""
    return max(1, interval_s // poll_s)


def sample_period_s(interval_s: int, poll_s: int | None = None) -> int:
    """Seconds between samples of one metric: the poll, if it is the shorter."""
    return interval_s if poll_s is None else min(poll_s, interval_s)


def per_server_mbps(period_s: float, metrics: int = METRICS, bytes_per_value: int = BYTES_PER_VALUE) -> float:
    return metrics * bytes_per_value * 8 / period_s / 1e6


def uplink_share(period_s: float, servers: int = SERVERS_PER_SWITCH, uplink_gbps: float = UPLINK_GBPS) -> float:
    return servers * per_server_mbps(period_s) / (uplink_gbps * 1000)


def json_mb_per_s(period_s: float, fleet: int) -> float:
    return fleet * METRICS * BYTES_PER_VALUE / period_s / 1e6


def collector_cores(period_s: float, fleet: int, parse_mb_s_per_core: float = PARSE_MB_S_PER_CORE) -> float:
    return json_mb_per_s(period_s, fleet) / parse_mb_s_per_core


def stored_gb_per_day(period_s: float, fleet: int, stored_bytes: float = STORED_BYTES_PER_SAMPLE) -> float:
    return fleet * METRICS * stored_bytes * SECONDS_PER_DAY / period_s / 1e9


def limits(interval_s: int, fleet: int, poll_s: int | None = None) -> list[TelemetryLimit]:
    """The four limits, the first to break first. Each downstream load goes as
    one over the sample period, so the period it breaks at is its share times
    the period; the floor is on the report interval itself."""
    period = sample_period_s(interval_s, poll_s)
    retained = stored_gb_per_day(period, fleet) * RETENTION_DAYS
    cores = collector_cores(period, fleet)
    switch = SERVERS_PER_SWITCH * per_server_mbps(period)
    rows = [
        ("idrac-minimum", "iDRAC's shortest interval", float(IDRAC_FLOOR_S), float(interval_s), "s"),
        ("storage", "Disk for kept samples", retained, DISK_TB * 1000, "GB"),
        ("parse", "Collector cores to parse", cores, float(COLLECTOR_CORES), "cores"),
        ("network", "Management uplink", switch, UPLINK_GBPS * 1000, "Mb/s"),
    ]
    out = []
    for id_, name, used, capacity, unit in rows:
        share = used / capacity
        if id_ == "idrac-minimum":
            breaks_at, binds = float(IDRAC_FLOOR_S), interval_s < IDRAC_FLOOR_S
        else:
            breaks_at, binds = share * period, share > 1
        out.append(
            TelemetryLimit(
                id=id_,
                name=name,
                used=round(used, 4),
                capacity=capacity,
                unit=unit,
                share=round(share, 6),
                breaks_at_s=round(breaks_at, 4),
                binds=binds,
            )
        )
    # Stable sort: on a tie the order above stands.
    return sorted(out, key=lambda limit: -limit.breaks_at_s)


def verdict_id(found: list[TelemetryLimit]) -> str:
    broken = [limit for limit in found if limit.binds]
    if broken:
        return broken[0].id
    return "fits" if found[0].id == "idrac-minimum" else "fits-downstream-first"


def budget(interval_s: int, fleet: int, poll_s: int | None = None) -> TelemetryBudget:
    period = sample_period_s(interval_s, poll_s)
    found = limits(interval_s, fleet, poll_s)
    per_day = stored_gb_per_day(period, fleet)
    mb_s = json_mb_per_s(period, fleet)
    return TelemetryBudget(
        interval_s=interval_s,
        sample_period_s=period,
        samples_per_report=1 if poll_s is None else samples_per_report(poll_s, interval_s),
        settable=interval_s >= IDRAC_FLOOR_S,
        per_server_mbps=round(per_server_mbps(period), 4),
        switch_mbps=round(SERVERS_PER_SWITCH * per_server_mbps(period), 4),
        uplink_share=round(uplink_share(period), 6),
        samples_per_s=round(fleet * METRICS / period, 2),
        json_mb_per_s=round(mb_s, 4),
        json_tb_per_day=round(mb_s * SECONDS_PER_DAY / 1e6, 4),
        collector_cores=round(collector_cores(period, fleet), 4),
        stored_gb_per_day=round(per_day, 3),
        retained_gb=round(per_day * RETENTION_DAYS, 2),
        wire_to_stored=round(BYTES_PER_VALUE / STORED_BYTES_PER_SAMPLE, 1),
        limits=found,
        binding_limit=found[0].id,
        verdict_id=verdict_id(found),
    )


def telemetry(request: TelemetryRequest) -> TelemetryResponse:
    return TelemetryResponse(
        request=request,
        budget=budget(request.interval, request.fleet, request.poll),
        rows=[budget(interval, request.fleet) for interval in INTERVALS],
        intervals=list(INTERVALS),
        fleets=list(FLEETS),
        inputs=INPUTS,
        floors=FLOORS,
        metric_ids_listed=METRIC_IDS_LISTED,
        reports_listed=REPORTS_LISTED,
        daily_model_interval_s=DAILY_MODEL_INTERVAL_S,
        intro=INTRO,
        verdicts=VERDICTS,
        poll_note=POLL_NOTE,
        daily_note=DAILY_NOTE,
        license=LICENSE,
        basis=BASIS,
        sources=SOURCES,
    )
