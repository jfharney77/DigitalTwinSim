"""What the NetWorker twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The story's own numbers, all illustrative.
SERVERS = 20
TB_EACH = 2
#: One part in this many is new since last night.
NEW_ONE_IN = 20
NODE_TB_PER_HOUR = 2
NIGHT_HOURS = 8
TOTAL_TB = SERVERS * TB_EACH

_HANDLING = ("Dell EMC NetWorker 19.8 Data Domain Boost Integration Guide, Client Direct data handling",
             "https://www.dell.com/support/manuals/en-us/networker/nw_p_ddboost_int_guide_19.8/client-direct-data-handling?guid=guid-27b75ec2-a097-461b-ace4-718e926a23cf&lang=en-us")
_ENVIRONMENT = ("Dell NetWorker and Data Domain Boost 19.10 Integration Guide, Client Direct deduplication environment",
                "https://www.dell.com/support/manuals/en-us/networker/networker_datadomainboost_integration_guide_19.10/client-direct-deduplication-environment?guid=guid-4481630b-ff35-431e-9c49-4b52e2f00829&lang=en-us")
_PORTS = ("Dell support article 000068035, client goes through the storage node",
          "https://www.dell.com/support/kbdoc/en-us/000068035/networker-client-direct-enabled-client-is-going-via-storage-node-rather-than-direct-to-the-dd")
_DEBUG = ("Dell support article 000010035, how to debug NetWorker backups", "https://www.dell.com/support/kbdoc/en-us/000010035")
_AWS = ("NetWorker Virtual Edition on the AWS Marketplace", "https://aws.amazon.com/marketplace/pp/B07FSQY1C9")

FACTS = [
    from_dell("With Client Direct, backups and restores \"bypass the NetWorker storage node\". The node \"manages the devices that the clients use but does not handle the backup data\".", *_HANDLING, "2026-12-30"),
    from_dell("Client Direct is on by default. A machine without a direct connection to the store uses the way through the storage node, by itself.", *_ENVIRONMENT, "2026-12-30"),
    from_dell("Software on each machine finds out what the store already has, and sends only the rest.", *_ENVIRONMENT, "2026-12-27"),
    from_dell("The usual reason for going through the node is a firewall. Ports 111, 2049, 2051 and 2052 have to be open between the machine and the store.", *_PORTS, "2026-12-30"),
    from_dell("When a machine goes the old way, NetWorker writes it in the log on its server: \"Unable to perform direct file save\", then \"setting up traditional save\".", *_DEBUG, "2026-12-30"),
    from_other("Up to 98% less network traffic together with a Data Domain, by Dell's own claim. The version there is 19.14, with a 90-day trial.", *_AWS, "2026-12-30"),
    worked_out("No new backup starts while the only storage node is off. This follows from its managing the store's devices. No Dell page that was read says it in so many words."),
    illustrative("20 servers with 2 TB each, one part in twenty new since last night, a node that passes on 2 TB an hour, and a night of 8 hours."),
    worked_out("20 x 2 TB are 40 TB, and at 2 TB an hour that is 20 hours. One part in twenty of 2 TB is 0.1 TB from each server, 2 TB in all, which is 95% less."),
    from_dell("The NetWorker server can be the storage node as well. Further storage nodes can stand on other machines.",
              "article 000031214", "https://www.dell.com/support/kbdoc/en-in/000031214/when-there-are-multiple-storage-node-resources-defined-for-the-networker-server", "2026-12-31"),
]

#: What was built differently from product_specs/DellNetWorker.md, and why.
CHANGES = [
    "The spec said that nobody is told when a server falls back to the node. Dell's article on debugging shows that NetWorker writes it in the log on its server, so the twin says that it is in a log somebody has to read.",
    "That no backup starts without the storage node is still an inference. Several Dell pages were tried and none says it plainly, so the fact list calls it worked out.",
    "The guides read are for 19.8 and 19.10. The current version is 19.14, and its guide was not found, so whether the default is unchanged there is open.",
    "In the third step the twin counts what reaches the node. The node may remove known pieces too, before it writes to the store.",
    "Each server's own program that removes known pieces is drawn as one block for all twenty.",
]
