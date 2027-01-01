"""What the OpenManage and ServiceNow twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The made-up month.
FAULTS = 40
TYPED = 22          #: tickets somebody thought of typing in
STILL_TRUE = 10     #: of those, the ones that still say what the console says
AT_DELL = 12        #: faults for which Dell has a case as well
CLOSED_EARLY = 4    #: tickets closed while the part is still broken
AFTER_PASSWORD = 9  #: faults that come up once the link's password has run out

#: From Dell's guides.
SYNC_MINUTES = 15

_GUIDE = ("OpenManage Integration with ServiceNow 2.3.0 User's Guide, Overview",
          "https://www.dell.com/support/manuals/en-bd/openmanage-integration-servicenow/snow_ug_2.3.0/Overview-of-Dell-OpenManage-Integration-with-ServiceNow?guid=guid-b69943a0-ba9c-4ef1-903b-4c8e0c823c97&lang=en-us")
_INCIDENTS = ("2.3.0 User's Guide, View and manage incidents created for OpenManage Enterprise events",
              "https://www.dell.com/support/manuals/en-bd/openmanage-integration-servicenow/snow_ug_2.3.0/incident-managementview-and-manage-incidents-created-for-the-openmanage-enterprise-events?guid=guid-32f8d22d-a69b-4564-a918-5278c31cdf07&lang=en-us")
_ACK = ("2.3.0 User's Guide, Acknowledgment of events for OME alerts",
        "https://www.dell.com/support/manuals/en-bd/openmanage-integration-servicenow/snow_ug_2.3.0/acknowledgment-of-events-for-ome-alerts?guid=guid-c43c7cef-4963-4e8f-ae7d-9d0da594aad6&lang=en-us")
_CASES = ("2.3.0 User's Guide, View and monitor incidents of Services Connection",
          "https://www.dell.com/support/manuals/en-bd/openmanage-integration-servicenow/snow_ug_2.3.0/incident-managementview-and-monitor-incidents-of-services-connection-and-services-connection-plugi~?guid=guid-af9aaefb-d1cf-4453-892d-f51363ca2e07&lang=en-us")
_URGENCY = ("2.3.0 User's Guide, Incident creation",
            "https://www.dell.com/support/manuals/en-bd/openmanage-integration-servicenow/snow_ug_2.3.0/incident-creation?guid=guid-2d312b27-5ed5-439c-a784-ede00f29955e&lang=en-us")
_VERSIONS = ("Support for Dell OpenManage Integration with ServiceNow, list of versions", "https://www.dell.com/support/kbdoc/000177827")
_OLD = ("Version 1.1 User's Guide, November 2020", "https://dl.dell.com/topicspdf/openmanage-integration-servicenow_Users-Guide2_en-us.pdf")

FACTS = [
    from_dell("It is an app inside ServiceNow, a help desk that many firms use. It connects that help desk to OpenManage Enterprise, Dell's console for servers.", *_GUIDE, "2026-12-30"),
    from_dell("\"For the alerts in critical and warning states, ServiceNow creates corresponding incidents.\" An incident is a ticket.", *_INCIDENTS, "2026-12-30"),
    from_dell("The app can mark an alert as seen in the console once its ticket exists, if its account there has administrator rights.", *_ACK, "2026-12-30"),
    from_dell("Open cases at Dell are fetched too and become tickets. By default that happens every 15 minutes, and a changed case changes its ticket.", *_CASES, "2026-12-30"),
    from_dell("Alerts are fetched from the console every 15 minutes by default. This is from an older guide; the pages read of the new one don't give the figure.", *_OLD, "2026-12-30"),
    from_dell("Tickets are resolved and closed by people with the right role. Closing one also closes \"the corresponding alert\", which the guide describes as the help desk's own copy. "
              "It doesn't say that anything changes in the console.", *_INCIDENTS, "2026-12-30"),
    from_dell("A ticket for a critical alert starts with the urgency \"1-High\", one for a warning with \"2-Medium\".", *_URGENCY, "2026-12-30"),
    from_dell("Alerts and the health of the servers can be fetched on a schedule or on demand. Open cases can be followed \"as incidents\" to their resolution.", *_VERSIONS, "2026-12-30"),
    illustrative("40 faults in a month. By hand, 22 get a ticket and 10 of those stay true. Dell has a case for 12. Four tickets are closed too early, and 9 faults come up after the password has run out."),
    worked_out("22 typed less 10 still true leaves 12 that say something old, and 40 less 22 leaves 18 with no ticket. With the console linked, 40 less the 12 at Dell leaves 28 that agree."),
    illustrative("That the link stops when its password runs out and that nobody is told. No page read says whether anything warns of it, so ask before relying on it."),
    illustrative("The two firms on the use-case page."),
]

#: What was built differently from product_specs/DellOpenManageServiceNow.md, and why.
CHANGES = [
    "The spec left open whether a ticket closes by itself. The guide says that people with the right role close it, so in this twin the link opens tickets and never closes one.",
    "The spec asked for the interval of fetching. It is 15 minutes, and the map shows it on a clock.",
    "The tour's question is about the 12 tickets that are still wrong once the console is linked, because the question has to stand right before the signature step. The spec's question, about an "
    "empty list, belongs to the last step and is answered there.",
    "Each month is counted for itself, so the four tickets closed early don't carry over into the month in which the password runs out.",
]
