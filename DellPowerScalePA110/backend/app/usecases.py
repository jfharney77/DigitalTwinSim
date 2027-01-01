"""Two buyers: one whose files are asked for again and again, and one whose files are read once. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("design-office", "The same model, every morning", "An engineering firm has 200 designers on a cluster of four nodes. The cluster is half empty and slow from eight to ten.",
         ["The designers open the same large model and its parts, one after the other. The processors of the four nodes are full, while the drives still have some time left.",
          "A fifth full node would help, and most of its price would go into drives for a cluster that is half empty. A PA110 brings the processor and keeps the model in memory. In this twin's "
          "made-up numbers the queue of 400 is gone after an hour.",
          "The firm shouldn't expect that from the real one. Dell measured about 13% on one kind of work with the older P100. The honest way is to borrow one for two weeks, connect the 200 designers "
          "to it, and measure on a Monday."],
         [item("node", "accelerator", 1, "Processors are short, drives are not."), item("requests", "same-files", 200, "Everybody opens the same model."),
          item("memory", "p100-large", 1, "The model has to fit; ask for the PA110's sizes."), item("connection", "heavy-users", 200, "All designers go through this node."),
          item("cluster", "few-fast", 4, "Four nodes that can feed it."), item("room", "enough", 1, "The cluster is half empty.")],
         [("Room bought and not needed", "none"), ("Before paying", "measure it on a Monday morning")]),
    case("measurement-archive", "Every file once", "An institute stores measurements. A program reads each file a single time, soon after it arrives, and never again.",
         ["Here nothing repeats. Whatever the PA110 keeps in memory is never asked for a second time, and it is thrown out to make room for the next file, which isn't asked for again either.",
          "The drives set the pace, so the institute needs more of them: another ordinary node. That it brings room as well is welcome here, because the archive grows every day.",
          "It is a large cluster too, and for the older P100 Dell advised against accelerators in large clusters. For this buyer the PA110 is the wrong box."],
         [item("node", "storage-node", 2, "More drives, more requests answered."), item("requests", "all-different", 1, "Each file is read once."),
          item("cluster", "large", 1, "Dell suggests storage nodes there."), item("room", "nearly-full", 1, "The archive needs the room anyway.")],
         [("What a PA110 would change", "nearly nothing"), ("What to buy", "nodes with drives")]),
]
