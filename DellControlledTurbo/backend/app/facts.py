"""What the Dell Controlled Turbo twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The example processor, in steps of 0.1 GHz.
BASE = 26
ALL_CORES = 34
TOP = 40
CORES = 16
#: Most steps that the licence can take off.
MOST_BINS = 3

#: The example's work: how many thousand turns of the clock one answer takes.
KILOCYCLES = 13.6
#: How long an answer waits if the clock changes just then, in microseconds. Drawn, not measured.
PAUSE_US = 0.8

_TABLE = ("Dell Info Hub, BIOS settings for optimized performance on next-generation Dell PowerEdge servers",
          "https://www.dell.com/en-us/infohub/articles/bios-settings-for-optimized-performance-on-next-generation-dell-poweredge-servers")
_GUIDE = ("Dell Info Hub, PowerEdge BIOS performance and workload tuning guide for 16G", "https://www.dell.com/en-us/infohub/articles/poweredge-bios-performance-and-workload-tuning-guide-for-16g")
_DPAT = ("Dell support 000129434, Dell Processor Acceleration Technology", "https://www.dell.com/support/kbdoc/en-us/000129434")

FACTS = [
    from_dell("\"Dell Controlled Turbo helps to keep core frequency at the maximum all-cores Turbo frequency, which reduces jitter.\" It is off as delivered.", *_TABLE, "2026-12-30"),
    from_dell("Dell advises it for low latency, and leaves it off for computing centres and general business.", *_TABLE, "2026-12-30"),
    from_dell("It works only with processor power management at maximum performance and turbo on. The guide also turns it on for AI work, and leaves it off for databases and virtual machines. Only the tables for "
              "Intel processors have it.", *_GUIDE, "2026-12-30"),
    from_dell("With a licence for one server, one, two or three further steps can be taken off. A trial runs for 30 days.", *_DPAT, "2026-12-30"),
    from_dell("Dell names high-frequency trading as an example, and says that the technique \"may provide a better performing solution than turning the turbo off\".", *_DPAT, "2026-12-30"),
    from_dell("\"There is some latency in stepping frequency.\" How far turbo goes depends on the number of cores, power and temperature.", *_DPAT, "2026-12-30"),
    from_dell("The article's list of servers goes up to the R670 and R770 of the 17th generation. It was last changed in October 2024.", *_DPAT, "2026-12-30"),
    from_other("Intel calls a step of 0.1 GHz a bin.", "Intel support 000056901, turbo bins", "https://www.intel.com/content/www/us/en/support/articles/000056901.html", "2026-12-31"),
    worked_out(f"{TOP - ALL_CORES} of {TOP} steps are {100 * (TOP - ALL_CORES) // TOP}%. Turning turbo off altogether gives up {TOP - BASE}. A calculation of 60 minutes at 4.0 GHz takes "
               f"{round(60 * TOP / ALL_CORES)} at 3.4, which is 18% longer."),
    illustrative(f"The processor with {CORES} cores, 2.6 GHz as its base, 3.4 with all cores in turbo and 4.0 with a few. The answer that takes 13,600 turns of the clock, and the pause of {PAUSE_US} microseconds when the clock changes. "
                 "The two customers on the use-case page. Dell gives no figure for how much more even the answers become."),
]

#: What was built differently from product_specs/DellControlledTurbo.md, and why.
CHANGES = [
    "The clock alone doesn't make an answer late: at 3.4 GHz every answer is as slow as the slowest of the uneven ones. What makes some later still is the pause while the clock changes. Dell says that there is some, and not how "
    "long. The twin draws it as 0.8 microseconds and says that this is drawn.",
    "The spec says that Dell doesn't recommend it for throughput. The tuning guide also turns it on for AI work, so the twin names that beside low latency.",
    "The licence is needed only for the one, two or three further steps and not for the setting itself.",
    "A sixth step was added: one long calculation on one core, which takes 71 minutes in place of 60. That is who pays for the evenness.",
    "The newest servers: the licence article lists the R670 and R770. Whether each of today's processors offers all three steps wasn't found.",
    "Open: whether the setting holds the speed on a hot day. Dell says that it helps to, and that turbo depends on power and temperature. The twin says that heat can still break the row.",
]
