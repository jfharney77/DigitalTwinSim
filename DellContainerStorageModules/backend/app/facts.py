"""What the Container Storage Modules twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Three servers with four databases each, every database with a disk of its own. Illustrative.
SERVERS, EACH = 3, 4
DATABASES = SERVERS * EACH
#: The server that goes silent, counted from 0.
SILENT = 1

_DOCS = ("Dell Container Storage Modules documentation, Resiliency", "https://dell.github.io/csm-docs/docs/concepts/resiliency/")
_DESIGN = ("Dell Container Storage Modules documentation, version 1, Resiliency design", "https://dell.github.io/csm-docs/v1/concepts/resiliency/design/")
_FLEX = ("Dell Container Storage Modules documentation, PowerFlex recommendations",
         "https://dell.github.io/csm-docs/docs/getting-started/installation/helm/modules/resiliency/powerflex")
_PAPER = ("Dell Info Hub, Protect Red Hat OpenShift stateful applications with Dell Container Storage Module on Dell PowerStore",
          "https://www.dell.com/en-us/infohub/articles/protect-red-hat-openshift-stateful-applications-with-dell-container-storage-module-on-dell-powerstore")
_REDHAT = ("Red Hat, OpenShift 4.21, Detach volumes after non-graceful node shutdown",
           "https://docs.redhat.com/en/documentation/openshift_container_platform/4.21/html/storage/ephemeral-storage-csi-vol-detach-non-graceful-shutdown")

FACTS = [
    from_other("From Dell's documentation: Kubernetes guarantees \"that there will never be two copies of the same StatefulSet Pod running at the same time\", so it does not clean up such pods when "
               "their server fails.", *_DOCS, "2026-12-29"),
    from_other("From Dell's documentation: the module acts only on pods with a label. It works with PowerStore, PowerScale, PowerFlex, PowerMax and Unity XT. It must be switched off while the array is upgraded, and "
               "nobody should take its mark off a server by hand.", *_DOCS, "2026-12-29"),
    from_other("From Dell's documentation: use either this module or the way Kubernetes has for declaring a server dead, and not both.", *_DOCS, "2026-12-29"),
    from_other("From the design page: if this is switched on, the array is asked whether the disks \"are still doing I/O. If so, cleanup is aborted\". Otherwise the server is cut off from the disks first, "
               "and the pods are deleted after that.", *_DESIGN, "2026-12-29"),
    from_other("For PowerFlex that question is asked by default. The array notices a lost connection in about two seconds and watches for writes over five.", *_FLEX, "2026-12-29"),
    from_dell("Kubernetes calls a server lost after \"typically 40 seconds\". Dell's test shuts a server down, and the database stays down until an administrator steps in, or until the module moves it. The paper gives no time "
              "for the move.", *_PAPER, "2026-12-29"),
    from_other("In OpenShift an administrator can mark a server as out of service, and its databases then start elsewhere. The page warns against it while the server is still running, because the files can be damaged.",
               *_REDHAT, "2026-12-29"),
    from_other("Kubernetes itself replaces ordinary copies of a program when their server fails.",
               "Kubernetes, ReplicaSet",
               "https://kubernetes.io/docs/concepts/workloads/controllers/replicaset/", "2026-12-30"),
    illustrative("The three servers with four databases each, and the two bad days."),
    worked_out("3 times 4 is 12 databases. With one server gone 8 are left, the other two servers take 2 each, and then they carry 6."),
]

#: What was built differently from product_specs/DellContainerStorageModules.md, and why.
CHANGES = [
    "The spec does the asking and the cutting off in one step. Here they are two, so that the reader sees the server cut off before anything is started elsewhere.",
    "The spec asked whether the question about writes is asked by default. For PowerFlex it is. For the other arrays the pages read today say \"if enabled\", and the twin tells the reader to check.",
    "The spec asked what the module adds to the way Kubernetes has of declaring a server dead. That way needs a person who has checked, and Dell says to use only one of the two. A category and a use case say so.",
    "Dell's documentation is on github.io, so those facts are listed under other pages and say that the text is Dell's.",
    "The person on call is a block on the map, because the difference between the days is whether they are needed.",
]
