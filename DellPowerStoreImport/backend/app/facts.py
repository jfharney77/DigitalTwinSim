"""What the PowerStore import twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The story: one volume, half of it copied after a day, and what people write anew. Illustrative.
VOLUME_TB = 10
HALFWAY_TB = 5
WRITTEN_TB = 1
#: How much one cell on the map stands for.
CELL_TB = 0.5

_READ = "2027-01-01"
_PAPER = ("Dell PowerStore: Migration Technologies", "https://www.dell.com/en-us/infohub/articles/dell-powerstore-migration-technologies")
_GUIDE = ("Dell PowerStore, Importing External Storage to PowerStore Guide", "https://dl.dell.com/topicspdf/pwrstr-import_en-us.pdf")

FACTS = [
    from_dell("At the start the servers' paths are turned to the PowerStore. \"A background copy of the data from the source system to the PowerStore system starts.\"", *_PAPER, _READ),
    from_dell("\"Any new writes from the clients are made to PowerStore and forwarded to the source system to ensure rollback.\"", *_PAPER, _READ),
    from_dell("The last step is called cutover. It is allowed only when both systems are equal. After it the copying and the forwarding stop. \"Once the systems cut over, there is no rollback.\"", *_PAPER, _READ),
    from_dell("\"Cancel allows you to cancel the import process with the click of a button and change the active path back to the source.\" What had been copied is removed.", *_GUIDE, _READ),
    from_dell("\"Any I/O failures or network outages can cause import to fail during any of the states.\"", *_GUIDE, _READ),
    from_dell("Without an interruption it works only with a helper program on each server, called a host plug-in. \"A reboot might be required as part of the installation of the host plug-in.\" Without the helper there is a short "
              "interruption when the paths are turned.", *_PAPER, _READ),
    from_dell("Old systems it takes volumes from: Dell's Unity, SC, PS, VNX2, XtremIO, VMAX3 and PowerMax, and NetApp AFF. Since PowerStoreOS 4.0 there is a general way for others, without the helper.", *_PAPER, _READ),
    from_dell("When file shares are imported and somebody reads what hasn't been copied yet, \"PowerStore recalls the data from the source\".", *_PAPER, _READ),
    from_dell("The paper's advice: \"Anticipate performance impacts during import\".", *_PAPER, _READ),
    worked_out("When both are equal, the 10 TB are there twice, so 20 TB are in use for 10. A day after the last step, with 1 TB written anew, 9 TB are still the same on both and 1 TB is only on the new one."),
    illustrative("The volume of 10 TB, half of it copied after a day, 1 TB written anew in three days and another 1 TB after the last step, and the two customers. That volumes are read from the old system like file shares as long as they "
                 "haven't been copied is an assumption of the story."),
]

#: What was built differently from product_specs/DellPowerStoreImport.md, and why.
CHANGES = [
    "A step was added in which one really turns back, because the way back is the idea and the spec only speaks of it.",
    "The reads of what hasn't been copied yet were from memory in the spec. Dell's paper describes them for file shares and not for volumes, so the twin marks them as an assumption.",
    "Whether each write waits for both systems was not found. The paper only says to expect an effect on speed, and the twin says no more than that.",
    "No limit was found for how long one may wait before the last step. Dell's guide names none.",
    "If the old system fails in the middle, the import fails. What becomes of the half that was only there isn't said, and the twin names it as a risk.",
    "New writes are passed back without the helper program too, by Dell's paper. Whether that holds for the general way for other makers' systems was not found, so the buyer with such a system is told to ask.",
]
