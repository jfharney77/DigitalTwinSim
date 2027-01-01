"""What the CloudPools twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: Dell's published figures.
SLIP_KB = 8
PIECE_MB = 2
SMALLEST_KB = 32
CACHE_DAYS = 1

#: The example: a film archive, one place on the map for each terabyte.
FILMS = 10_000
FILM_GB = 10
OLD_FILMS = 8_000
FETCHED_HOME = 1_000
IDLE_DAYS = 365
TOTAL_TB = FILMS * FILM_GB // 1000
PIECES_PER_FILM = FILM_GB * 1000 // PIECE_MB
SLIPS_MB = OLD_FILMS * SLIP_KB // 1000

_PAPER = ("Dell PowerScale: CloudPools and Amazon Web Services",
          "https://www.dell.com/en-us/infohub/articles/dell-powerscale-cloudpools-and-amazon-web-services")
_LOGS = ("Dell support, PowerScale: Reading CloudPools Log Messages",
         "https://www.dell.com/support/kbdoc/en-vc/000155500/reading-cloudpools-log-messages?lang=en")

FACTS = [
    from_dell("An archived file \"is truncated to an 8 KB file\", called a SmartLink file. The content goes up in pieces of 2 MB.", *_PAPER, "2026-12-30"),
    from_dell("\"SmartLink files are the sole means to access file data\" that was sent away.", *_PAPER, "2026-12-30"),
    from_dell("\"Any attempt to open a SmartLink file associated with a deleted account will fail.\"", *_PAPER, "2026-12-30"),
    from_dell("What is read is kept on the cluster for one day, and changes go up every nine hours. Both are defaults that can be changed.", *_PAPER, "2026-12-30"),
    from_dell("Fetching a file home for good is called recall. It is started from the command line only, and the copy in the cloud stays one more week by default.",
              *_PAPER, "2026-12-30"),
    from_dell("Files under 32 KB should not be archived. Archived files still count towards a user's quota at their full size.", *_PAPER, "2026-12-30"),
    from_dell("A copy command such as scp can't back up a SmartLink file. Backup software that speaks NDMP can store the slips, the content or both.",
              *_PAPER, "2026-12-30"),
    from_dell("Every node needs two licences, SmartPools and CloudPools. The archive job runs once a day by default.", *_PAPER, "2026-12-30"),
    from_dell("When the cloud can't be reached or refuses the account, the cluster writes an error into its log files. The page names no alarm.", *_LOGS, "2026-12-30"),
    worked_out("10,000 films of 10 GB are 100 TB. 8,000 of them are 80 TB, and their slips take 64 MB. One film is 5,000 pieces of 2 MB."),
    illustrative("The film archive: how many films there are, how many are old, how many are fetched home, the months, and the contract that somebody ends."),
]

#: What was built differently from product_specs/DellPowerScaleCloudPools.md, and why.
CHANGES = [
    "A sixth step was added, in which somebody opens a film after the account has gone. That is the moment when the loss is noticed.",
    "The spec asked whether the cluster notices a lost account. Dell's support page shows errors in the log files and names no alarm, so the twin says exactly that. "
    "Whether an alarm can be set up was not found.",
    "What a person sees on the screen when the opening fails is still not known. Dell says only that it fails.",
    "What the cloud provider charges for fetching is left out of the sums, because it depends on the provider.",
]
