"""What the pages read on 2026-12-19 say about the PowerEdge R5715, as data.

Three kinds of figure live here and each constant says which it is:

* **Dell's pages.** The India product page's Tech Specs, the US product
  page's configurator (processors, drives, prices) and the StorageReview
  report Dell publishes on InfoHub (the four processors' cTDP and boost
  clocks, the tested build, the FIO table).
* **Proxmox's pages.** The backup server's documentation (chunk size, verify
  threads, the benchmark's sample output) and its source (a chunk is checked
  as it is uploaded).
* **Estimates.** Everything about the drive but its spindle speed, and every
  scenario size. Those are in ``clocks.py``.

Pure data: no I/O.
"""

from __future__ import annotations

from dataclasses import dataclass

# Each cited URL is one string literal (scripts/gen_sources.py matches whole literals).
PRODUCT_URL_IN = "https://www.dell.com/en-in/shop/ipovw/poweredge-r5715"
PRODUCT_URL_US = "https://www.dell.com/en-us/shop/ipovw/poweredge-r5715"
INFOHUB_URL = "https://www.dell.com/en-us/infohub/articles/from-database-and-virtualized-workloads-to-backup-dell-poweredge-r4715-and-r5715-for-smb-realities"
PBS_CLIENT_URL = "https://pbs.proxmox.com/docs/backup-client.html"
PBS_OVERVIEW_URL = "https://pbs.proxmox.com/docs/technical-overview.html"
PBS_MAINTENANCE_URL = "https://pbs.proxmox.com/docs/maintenance.html"
PBS_REQUIREMENTS_URL = "https://pbs.proxmox.com/docs/system-requirements.html"
PBS_UPLOAD_SOURCE_URL = "https://git.proxmox.com/?p=proxmox-backup.git;a=blob_plain;f=src/api2/backup/upload_chunk.rs;hb=HEAD"
EXOS_DATASHEET_URL = "https://www.seagate.com/content/dam/seagate/migrated-assets/www-content/datasheets/pdfs/exos-x20-channel-DS2080-2111US-en_US.pdf"
PERC_GUIDE_URL = "https://www.dell.com/support/manuals/en-us/perc-h965i-front/perc12_ug/summary-of-virtual-disk-configuration"

READ_ON = "2026-12-19"


@dataclass(frozen=True)
class Cpu:
    """One of the four processors Dell lists for the R4715 and R5715."""

    id: str
    model: str
    cores: int
    threads: int
    tdp_w: int              # Dell US page
    ctdp_min_w: int         # InfoHub report, table of four processors
    ctdp_max_w: int
    base_ghz: float         # Dell US page
    boost_ghz: float        # InfoHub report
    l3_mb: int              # Dell US page
    price_delta_usd: float  # Dell US page, against the selected EPYC 9015


CPUS = (
    Cpu("9015", "EPYC 9015", 8, 16, 125, 120, 155, 3.6, 4.1, 64, 0.0),
    Cpu("9135", "EPYC 9135", 16, 32, 200, 200, 240, 3.65, 4.3, 64, 145.02),
    Cpu("9255", "EPYC 9255", 24, 48, 200, 200, 240, 3.2, 4.3, 128, 2523.44),
    Cpu("9335", "EPYC 9335", 32, 64, 210, 200, 240, 3.0, 4.4, 128, 3393.59),
)
CPU_BY_ID = {c.id: c for c in CPUS}
SMALLEST = CPUS[0]
LARGEST = CPUS[-1]

# --- Dell's product pages ----------------------------------------------------
STARTING_PRICE_USD = 8298.99        # US page, "Starting at", 2026-12-19
DIMM_SLOTS = 24
MAX_MEMORY_TB = 1.5
DIMM_SPEED_MTS = 5200               # Tech Specs: "Up to 5200 MT/s"
BAYS_LFF = 12                       # "Up to 12 x 3.5-inch SAS/SATA"
BAYS_SFF = 16                       # "Up to 16 x 2.5-inch SAS/SATA drives"
PCIE_SLOTS = 4                      # slots 2, 3, 7 and 9: x16 Gen5 full height
OCP_SLOTS = 2                       # slots 4 and 10
FANS = 6                            # "Up to six hot plug fans"
PSU_WATTS = (800, 1100)             # Platinum or Titanium
HEIGHT_MM = 86.80
WIDTH_MM = 482.00
DEPTH_BEZEL_MM = 802.40
MAX_WEIGHT_KG = 26.85
LARGEST_DRIVE_TB = 24               # US page: 24TB Hard Drive SAS ISE 12 Gbps 7.2K
DRIVE_RPM = 7200                    # US page: every 3.5-inch hard drive is "7.2K"

# --- The StorageReview report on Dell's InfoHub ------------------------------
RAW_TB_QUOTED = 288                 # "can reach 288TB of raw capacity in a single node"
TESTED_DRIVES = 12                  # "12x 20TB HDDs in RAID6"
TESTED_DRIVE_TB = 20
TESTED_CPU = "9015"                 # the only processor tested in the R5715
TESTED_MEMORY_GB = 384
TESTED_PBS_VERSION = "4.2.0"
TESTED_NIC_GBE = 1                  # "somewhat limited by the system's 1GbE networking connection"
# FIO on Windows Server, RAID 6 HDD array, one thread and four threads.
FIO_SEQ_READ_MBS = (1475.89, 2198.89)
FIO_SEQ_WRITE_MBS = (2665.31, 3726.63)
FIO_RAND_READ_IOPS = (256, 919)
FIO_RAND_READ_LATENCY_MS = (125.11, 139.00)
FIO_RAND_WRITE_IOPS = (1248, 1195)

# --- Proxmox Backup Server's documentation and source -------------------------
PBS_CHUNK_MIB = 4                   # "split into chunks of the same length (typically 4 MiB)"
PBS_VERIFY_READERS_DEFAULT = 1      # "defaults being 1 reader and 4 verify threads"
PBS_VERIFY_THREADS_DEFAULT = 4
PBS_VERIFY_THREADS_MAX = 32         # "Possible values range from 1 to 32 threads"
# The benchmark's sample output in the documentation: one thread, on a machine
# the page scores at about 100% of a Ryzen 7 2700X. Not an EPYC measurement.
PBS_SAMPLE_TLS_MBS = 1267.41
PBS_SAMPLE_VERIFY_MBS = 783.43
PBS_SAMPLE_SHA256_MBS = 2066.73
PBS_SAMPLE_DECOMPRESS_MBS = 1233.35
