"""What the DLm8700 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: What the mainframe is told, from Dell's guide.
ENGINES = 6
DRIVES_PER_ENGINE = 512
REAL_DRIVES = 0

#: When the library erases scratched tapes by itself, from Dell's guide.
START_ERASING_PCT = 85
GIVE_BACK_PCT = 5

#: Invented for the story, in TB as the mainframe wrote them.
LIBRARY_TB = 500
FIRST_TAPES_TB = 300
EXPIRED_TB = 120
SECOND_WAVE_TB = 100
THIRD_WAVE_TB = 80
TTL_DAYS = 30

_G = "Dell DLm8700 User Guide 7.0, "
_EMULATION = (_G + "Tape emulation",
              "https://www.dell.com/support/manuals/en-us/disk-library-for-mainframe-dlm8700/dlm_p_user_guide_8700_u_dd_7_0/tape-emulation?guid=guid-21b2ff15-574e-471f-9f07-1195b046f71e&lang=en-us")
_LIBRARIES = (_G + "Tape libraries",
              "https://www.dell.com/support/manuals/en-us/disk-library-for-mainframe-dlm8700/dlm_p_user_guide_8700_u_dd_7_0/tape-libraries?guid=guid-6c171551-561e-41d9-a167-6f71c9c815b1&lang=en-us")
_SCRATCH = (_G + "Scratch volumes",
            "https://www.dell.com/support/manuals/en-us/disk-library-for-mainframe-dlm8700/dlm_p_user_guide_8700_u_dd_7_0/scratch-volumes?guid=guid-4613daf6-1f1a-4ef8-99f7-21c2ee17b493&lang=en-us")
_ERASE = (_G + "Delete (erase) scratch volume data",
          "https://www.dell.com/support/manuals/en-us/disk-library-for-mainframe-dlm8700/dlm_p_user_guide_8700_u_dd_7_0/delete-erase-scratch-volume-data?guid=guid-2262ec90-c8f8-4043-b368-21bee9f98e27&lang=en-us")
_SPACE = (_G + "Space erase policy",
          "https://www.dell.com/support/manuals/en-us/disk-library-for-mainframe-dlm8700/dlm_p_user_guide_8700_u_dd_7_0/space-erase-policy?guid=guid-72c909c2-277a-4f9a-8691-3c23e61b8a33&lang=en-us")
_HCD = (_G + "Defining DLm devices with HCD",
        "https://www.dell.com/support/manuals/en-us/disk-library-for-mainframe-dlm8700/dlm_p_user_guide_8700_u_dd_7_0/defining-dlm-devices-with-hcd?guid=guid-7768aec8-4ae4-4ce2-b87a-0b994c45cc91&lang=en-us")
_VTE = (_G + "VTE",
        "https://www.dell.com/support/manuals/en-us/disk-library-for-mainframe-dlm8700/dlm_p_user_guide_8700_u_dd_7_0/vte?guid=guid-8765a2d5-ba4f-4efa-ad7a-aa233e8904f6&lang=en-us")
_ARCH = (_G + "DLm8700 architecture",
         "https://www.dell.com/support/manuals/en-us/disk-library-for-mainframe-dlm8700/dlm_p_user_guide_8700_u_dd_7_0/dlm8700-architecture?guid=guid-9fe2cae1-2d7c-4210-932a-eca062e37334&lang=en-us")
_LP = ("Dell, mainframe storage page", "https://www.dell.com/en-us/lp/storage-mainframe")

FACTS = [
    from_dell("One tape engine plays \"up to 512 virtual tape devices\", and six play up to 3,072.", *_EMULATION, "2026-12-29"),
    from_dell("Each tape \"is stored as a single file on one file system\". A scratched tape can be used again for new data later.", *_LIBRARIES, "2026-12-29"),
    from_dell("\"All the data in the scratched volume is retained at this time.\" After it has been erased, \"the data cannot be recovered\".", *_SCRATCH, "2026-12-29"),
    from_dell("By default, erasing starts when a tape library directory is 85% full, takes the oldest scratched tapes first, and goes on until 5% of the space has been won back. Set to 100%, "
              "nothing is ever erased by itself. A time to live can be set as well, counted from the day of scratching. Data of a tape still in use is never erased.", *_ERASE, "2026-12-29"),
    from_dell("The oldest go first \"so that the most recently scratched tapes can be available for some time before being erased\".", *_SPACE, "2026-12-29"),
    from_dell("The mainframe is told that the devices are 3490 or 3590 tape drives, 16 to a control unit.", *_HCD, "2026-12-27"),
    from_dell("Four FICON ports to an engine. A setup of several racks has one to eight engines.", *_VTE, "2026-12-29"),
    from_dell("Behind the engines: two data switches, two switches for the people who run it, and by default up to four Data Domain and two PowerScale systems.", *_ARCH, "2026-12-29"),
    from_dell("Release 7.0 brought the models 2700 and 8700, with 32 Gb FICON to the mainframe and 25 GbE to the storage.", *_LP, "2026-12-29"),
    worked_out("85% of 500 TB is 425, and 5% is 25, so each round of erasing brings the library from 425 TB down to 400. Dell writes \"five percent of the available disk space\". The twin takes that as "
               "5% of the whole library."),
    illustrative("A library of 500 TB, the amounts written, and a time to live of 30 days. All TB are sizes as the mainframe wrote them. On storage that keeps repeated data only once, "
                 "erasing a tape frees less than its size, and later."),
    illustrative("New tapes are taken to be blank or already erased ones, which Dell says are picked first. A scratched tape that is picked for new data loses its old data at once."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellDiskLibraryDLm8700.md, and why.
CHANGES = [
    "The spec had not found when erasing starts. Dell's guide says at 85% full, 5% at a time, and that contradicts the spec's third step, which filled the library to 90% with nothing erased. The "
    "amounts written are smaller now, and the last two steps read 360, 45 and 95 TB, then 360, 0 and 140.",
    "The spec had 80 TB written into 50 free. With Dell's rule the library starts erasing long before it runs out of room, in rounds of 25 TB while the writing goes on.",
    "Time to live is something the customer may set, and Dell gives no usual value. The 30 days are invented.",
    "Dell's drawing shows eight engines and its page on the engines allows up to eight. The twin draws six, because 3,072 drives is the number Dell gives for six.",
    "Dell's engine page lists 4, 8 and 16 Gb for the FICON ports, while Dell's drawing and its mainframe page say 32 Gb. The twin goes with 32 Gb and nothing on the map depends on it.",
]
