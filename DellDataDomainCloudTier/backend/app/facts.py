"""What the Cloud Tier twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Invented for the story, in TB on the disks.
BOX_TB = 100
OLD_NEED_TB = 60      #: what the old backups need
SHARED_TB = 45        #: how much of that last night's backups need as well
#: One block in the cloud, drawn as three squares. Real ones are far smaller.
BLOCK_TB = 3

_FAQ = ("Dell support article 506168, Cloud Tier questions and answers",
        "https://www.dell.com/support/kbdoc/en-ht/506168/data-domain-restorer-ddr-and-long-term-retention-ltr-to-the-cloud-frequently-asked-questions-faq-faqs")
_FULL = ("Dell support article 000054303, when a Data Domain is nearly full",
         "https://www.dell.com/support/kbdoc/en-us/000054303/data-domain-how-to-resolve-issues-with-high-space-utilisation-or-a-lack-of-available-capacity-on-data-domain-restorers-ddrs")
_CLEAN = ("Dell support article 000019165, Cloud Tier cleaning",
          "https://www.dell.com/support/kbdoc/en-in/000019165/data-domain-an-introduction-to-long-term-retention-cloud-tier-cleaning-garbage-collection-on-data-domain-restorers-ddrs")
_ESTIMATE = ("Dell support article 000005806, Cleanable size is an estimate",
             "https://www.dell.com/support/kbdoc/en-so/000005806/86158-cleanable-size-is-an-estimate")
_BLOG = ("nsrd.info, Estimating Cloud Tier movement, 2019", "https://nsrd.info/blog/2019/01/18/basics-estimating-cloud-tier-movement/")

FACTS = [
    from_dell("A rule picks backups older than a set age. They are copied up, checked, and only then count as moved.", *_FAQ, "2026-12-29"),
    from_dell("\"Each cloud unit is a stand alone volume meaning that it is a self-contained deduplication unit.\" A system has at most two.", *_FAQ, "2026-12-29"),
    from_dell("Room at home comes back only when the clean-up has run: \"the only way to reclaim space in the active tier from deleted or migrated files\".", *_FULL,
              "2026-12-29"),
    from_dell("The clean-up at home runs once a week, on Tuesday at 06:00, unless changed. The one in the cloud runs after every fourth of those.", *_CLEAN, "2026-12-29"),
    from_dell("Pieces that other backups still use stay: \"some (or many) may not be removed as other files are using them for deduplication\".", *_ESTIMATE, "2026-12-29"),
    from_dell("In the cloud a block is deleted only when nothing in it is needed any more. A block with even a little living data is kept whole.", *_CLEAN, "2026-12-29"),
    from_dell("An old backup has to be fetched home before it can be read. From version 7.7 on some can be read directly from Amazon's cloud or Dell's ECS.", *_FAQ,
              "2026-12-29"),
    from_other("The box can estimate beforehand how much would come free. \"The object storage requirements and cloud tier licensing will be different from the amount "
               "freed up.\"", *_BLOG, "2026-12-29"),
    worked_out("Because a cloud unit shares pieces only within itself, it has to hold every piece the old backups need, also those that are still at home. Dell's "
               "articles say the first half; the second half follows."),
    worked_out("The old backups need 60 TB. 45 of them are needed by newer backups as well, so 15 come free, 85 stay, and the cloud holds 60. That is 145 TB for "
               "what was 100, and four in the cloud for each one that came free."),
    from_other("Amazon charges a fee per gigabyte for reading data back from its cheaper storage classes. The twin leaves that out.",
               "AWS, Amazon S3 storage classes",
               "https://docs.aws.amazon.com/AmazonS3/latest/userguide/storage-class-intro.html", "2026-12-30"),
    illustrative("100, 60 and 45 TB, the 1 TB that is fetched home, the 12 TB that nobody needs after a year, blocks of 3 TB, and the two customers on the use-case page. Real blocks "
                 "are a few megabytes at most."),
]

#: What was built differently from product_specs/DellDataDomainCloudTier.md, and why.
CHANGES = [
    "The share that old and new backups have in common, 45 of 60, is still invented. No page read gives a measured one, so the panel lets the reader set it from none to nine "
    "tenths.",
    "Dell's articles say that a cloud unit shares pieces only within itself. That it therefore stores again what is still at home is this twin's conclusion, and is marked so.",
    "The 57 TB of step 5 are worked out from which squares are needed and how they lie in blocks of three. The spec gave only the figure.",
    "Whether a later month sends pieces again that the cloud already has stays open. The twin shows the first month only and says so.",
]
