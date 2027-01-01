"""What the Data Search Engine twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The collection drawn here (illustrative).
PASSAGES = 100_000_000
NUMBERS = 1024
LOOKED_AT = 5000
ANSWERS = 10
#: Memory of the one server drawn here, in GB (illustrative).
SERVER_GB = 256

#: An original is a 4-byte number for each place; a note is one bit for each and 14 bytes of corrections.
BYTES_PER_NUMBER = 4
CORRECTION_BYTES = 14
#: How many times more originals are opened than answers are wanted, unless told otherwise.
SECOND_LOOK = 3

ORIGINAL_BYTES = NUMBERS * BYTES_PER_NUMBER
NOTE_BYTES = NUMBERS // 8 + CORRECTION_BYTES

_NEWS = ("Dell, AI Data Platform advancements",
         "https://www.dell.com/en-us/newsroom/announcements/dell-ai-data-platform-advancements-unlock-the-power-of-enterprise-data-to-accelerate-ai-outcomes")
_BRIEF = ("Dell Data Engines solution brief",
          "https://www.delltechnologies.com/asset/en-us/products/storage/briefs-summaries/dell-data-engines-solution-brief.pdf")
_BBQ = ("Elastic documentation, Better Binary Quantization", "https://www.elastic.co/docs/reference/elasticsearch/index-settings/bbq")
_TEST = ("Elastic Search Labs, Better Binary Quantization in Lucene and Elasticsearch",
         "https://www.elastic.co/search-labs/de/blog/better-binary-quantization-lucene-elasticsearch")
_ELASTIC = ("Elastic, Elastic and the Dell AI Data Platform", "https://www.elastic.co/blog/elastic-dell-ai-data-platform")

FACTS = [
    from_dell("The Data Search Engine was made with Elastic and announced for the first half of 2026. It finds files on PowerScale and ObjectScale with MetadataIQ and takes "
              "in \"only updated files\".", *_NEWS, "2026-12-30"),
    from_dell("It \"supports full-text and vector search\". Dell's data engines run on a PowerEdge-based computer called DDAE660, with PowerScale or ObjectScale recommended for "
              "the files.", *_BRIEF, "2026-12-30"),
    from_other("\"The Dell Data Search Engine, powered by Elasticsearch\", with Elastic's highest price level. Elastic's article of March 2026 calls the joint offer available, "
               "and names up to 12 times the speed for building the index with graphics cards.", *_ELASTIC, "2026-12-30"),
    from_other("A note turns each number into one bit, \"plus an additional 14 bytes of corrective data\". \"If you request k:10, Elasticsearch retrieves 30 candidates for "
               "re-ranking.\" A newer setting keeps the notes on disk as well.", *_BBQ, "2026-12-30"),
    from_other("Elastic's own tests: 74% of the right answers from notes alone on one set of texts, and above 90% with three times the candidates on another set of a million. "
               "On 138 million passages, 50 opened originals gave 70% and 200 gave 90%. Memory there fell from about 535 GB to about 19 GB.", *_TEST, "2026-12-30"),
    from_other("\"Each vector links to a few of its nearest neighbors, so a search can reach any vector in a few hops\", and a question isn't compared with every one. The method is called HNSW.",
               "Elastic, What is HNSW", "https://www.elastic.co/what-is/hnsw", "2026-12-31"),
    from_other("The links have to be in memory too. Elastic reckons 4 bytes for each link, with 16 links for each passage unless something else is set.",
               "Elastic documentation, Tune approximate kNN search", "https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/approximate-knn-search", "2026-12-31"),
    worked_out("100 million x 16 x 4 bytes are 6.4 GB for the links. They come on top of the originals or the notes, and the figures on the map leave them out."),
    worked_out("An original is 1,024 x 4 = 4,096 bytes and a note 1,024 / 8 + 14 = 142, which is 29 to 1. For 100 million passages that is 409.6 GB and 14.2 GB."),
    worked_out("That Dell's product uses these notes, and keeps them in memory, follows from its being Elasticsearch. No Dell page read here says so. Ask before sizing a server."),
    illustrative("100 million passages, 5,000 looked at for a question, a server with 256 GB, the thirty candidates and their order, and the customers."),
]

#: What was built differently from product_specs/DellDataSearchEngine.md, and why.
CHANGES = [
    "The spec's open question about notes on disk is settled for Elasticsearch: that setting exists and is the default at its highest price level. The act keeps the older layout with the "
    "notes in memory, which is the one Elastic measured, and the page says so.",
    "Elastic's test on 138 million passages needed 200 opened originals, and not 30, to get nine of ten answers right. The step after the signature step and the tour say this.",
    "The spec found no hardware. Dell's brief names the DDAE660, so the facts do too.",
]
