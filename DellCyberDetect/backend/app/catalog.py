"""Component catalog: what you actually choose when you build content-based
ransomware detection into a storage estate, as backend data.

Written for a technically skilled reader new to cyber recovery: dwell time,
entropy, indicators of compromise, false negatives, immutability, RPO, and
forensic reporting are all spelled out on first use. Categories map to the
detection-map regions in ``anatomy.py`` via ``region_ids``, and
``tests/test_catalog.py`` enforces that every id resolves.

The first category is where detection *runs*, not what it detects, because
that placement decision is the one that determines how early an answer is
possible — and in an incident, earliness is most of the value.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="placement",
        name="Where detection runs",
        blurb=(
            "On the primary array, in the backup appliance, or in an "
            "isolated vault — the choice that sets how early an answer is "
            "possible."
        ),
        limits="Cyber Detect for Storage: PowerStore (July 2026), PowerMax (reported November 2026); Cyber Detect for PowerProtect in the vault",
        region_ids=["array"],
        options=[
            CatalogOption(
                id="primary-array",
                name="On primary storage",
                summary=(
                    "Analysis runs against snapshots on the production "
                    "array itself."
                ),
                details=L(
                    standard=(
                        "The earliest place the question can be asked. "
                        "Snapshots are already on the array, so there is no "
                        "replication lag to wait out before analysis can "
                        "begin — and the interval between corruption and "
                        "discovery is the number that decides how much an "
                        "incident costs. The trade is that the analysis "
                        "consumes array resources, and that anything running "
                        "on production is, in principle, reachable by an "
                        "attacker who has production. It is a detection "
                        "control, not a last line of defence, and should not "
                        "be mistaken for one."
                    ),
                    novice=(
                        "A snapshot is a saved copy of your data as it stood at one "
                        "moment. The array is the storage system your applications use "
                        "every day, and it already keeps those snapshots. Checking them "
                        "right there means the check can start at once, with no wait for "
                        "copies to travel somewhere else first. That matters because the "
                        "time between the damage starting and someone finding it decides "
                        "how much the incident costs. There are two prices. The checking "
                        "uses some of the array's own capacity for work. And an attacker "
                        "who has got into your everyday systems can, in principle, reach "
                        "anything that runs on them, including this. So treat it as an "
                        "early warning, and do not mistake it for your last line of "
                        "defence."
                    ),
                    expert=(
                        "Earliest possible answer: snapshots are array-local, so no "
                        "replication lag. Costs array resources and shares production's "
                        "attack surface. A detection control, not a last line of defence."
                    ),
                ),
            ),
            CatalogOption(
                id="backup-appliance",
                name="On the backup appliance",
                summary=(
                    "Analysis against backup copies on Data Domain, away "
                    "from production load."
                ),
                details=L(
                    standard=(
                        "Scanning where the backups land keeps the work off "
                        "the production array and covers data from systems "
                        "that never had array snapshots. It answers later than "
                        "primary-side analysis, by however long the backup "
                        "window is, which in practice means the difference "
                        "between discovering something in hours and "
                        "discovering it the next day. Dell's two announced "
                        "offerings are Cyber Detect for Storage (array "
                        "snapshots) and Cyber Detect for PowerProtect (inside "
                        "the Cyber Recovery vault); scanning on a production "
                        "backup appliance outside a vault is shown here as an "
                        "illustrative middle position, not a Dell product "
                        "name."
                    ),
                    novice=(
                        "A backup appliance is a separate machine that stores backup "
                        "copies; Data Domain is Dell's. Checking the copies there keeps "
                        "the extra work away from the storage your applications are "
                        "using, and it also covers systems that never had snapshots on "
                        "the array. The price is time. A backup only arrives after the "
                        "nightly backup run finishes, so the answer comes later: often "
                        "the next day, where checking on the array could answer within "
                        "hours. One caution about names. Dell has announced two products, "
                        "Cyber Detect for Storage (which reads array snapshots) and Cyber "
                        "Detect for PowerProtect (which runs inside the isolated vault). "
                        "Scanning on an ordinary backup appliance outside a vault is "
                        "shown here only as an in-between example. It is not the name of "
                        "a Dell product."
                    ),
                    expert=(
                        "Off the production array, and covers systems with no array "
                        "snapshots. Later by one backup window: next day, not hours. "
                        "Illustrative middle position only; Dell's announced offerings "
                        "are Cyber Detect for Storage and Cyber Detect for PowerProtect "
                        "(in-vault)."
                    ),
                ),
            ),
            CatalogOption(
                id="vault-side",
                name="Inside the isolated vault",
                summary=(
                    "Analysis behind the air gap, on copies the attacker "
                    "provably cannot have touched."
                ),
                details=L(
                    standard=(
                        "The most trustworthy result and the latest one. "
                        "Because the vault is unreachable from production, a "
                        "verdict issued there cannot have been influenced by "
                        "an attacker who owns the estate — which matters, "
                        "because a sufficiently patient adversary attacks the "
                        "detection before attacking the data. This repo's "
                        "PowerProtect twin models this environment in full, "
                        "including the CyberSense scan that is the same "
                        "content-analysis technology applied vault-side, which "
                        "Dell now sells as Cyber Detect for PowerProtect. Best "
                        "practice is both: early answers on the array, "
                        "authoritative ones in the vault."
                    ),
                    novice=(
                        "A vault is a separate, locked-away copy of your data that the "
                        "everyday systems cannot reach. The gap between the two is called "
                        "an air gap. A check run inside the vault gives the answer you "
                        "can trust most, because an attacker who controls everything "
                        "outside still cannot touch it or tamper with its result. That is "
                        "a real concern: a patient attacker goes after the alarm before "
                        "going after the data. The price is that this answer arrives "
                        "last, because copies have to reach the vault first. This repo's "
                        "PowerProtect twin shows the vault in full, including CyberSense, "
                        "the same read-the-contents technology, which Dell now sells for "
                        "the vault as Cyber Detect for PowerProtect. The best practice is "
                        "to use both: a fast answer on the array and a trusted one in the "
                        "vault."
                    ),
                    expert=(
                        "Most trustworthy verdict, and the latest: unreachable from "
                        "production, so an attacker who owns the estate cannot influence "
                        "it. Same content analysis as CyberSense, sold as Cyber Detect "
                        "for PowerProtect; see the PowerProtect twin. Best practice is "
                        "both placements."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="method",
        name="Detection method",
        blurb=(
            "What the analysis actually looks at — and why the answer is "
            "'the data itself'."
        ),
        limits="Byte-level content analysis; 99.99% accuracy (vendor claim, ESG report commissioned by Index Engines, 2024)",
        region_ids=["inspect"],
        options=[
            CatalogOption(
                id="content-analysis",
                name="Content analysis",
                summary=(
                    "Open the files and database pages; read the actual "
                    "bytes."
                ),
                details=L(
                    standard=(
                        "The method this twin is about. Rather than reasoning "
                        "from descriptions of data, the analysis opens what is "
                        "stored and examines whether it is still intelligible: "
                        "is this a valid database page, a well-formed "
                        "document, a coherent record? It is expensive, and "
                        "that expense is the point. Metadata is a description "
                        "the attacker also controls; content is not. A file "
                        "can be disguised from every angle except the one "
                        "asking whether it still means anything."
                    ),
                    novice=(
                        "This is the method the whole twin is about. Most tools judge a "
                        "file from the facts around it: its name, its size, when it "
                        "changed. Those facts are called metadata, and an attacker can "
                        "fake every one of them. Content analysis opens the file and "
                        "reads what is inside. It asks whether the contents still make "
                        "sense: is this still a real database page, a readable document, "
                        "a record that hangs together? Reading everything takes a lot of "
                        "work, and that work is what you are paying for. A scrambled file "
                        "can be dressed up to look normal in every way except one: it no "
                        "longer means anything when you read it."
                    ),
                    expert=(
                        "Opens the stored data and tests intelligibility: valid database "
                        "page, well-formed document, coherent record. Expensive by "
                        "design. Metadata is attacker-controlled; content is not."
                    ),
                ),
            ),
            CatalogOption(
                id="behavioural",
                name="Behavioural and metadata analysis",
                summary=(
                    "Extension changes, entropy spikes, mass renames, "
                    "unusual I/O rates."
                ),
                details=L(
                    standard=(
                        "The conventional approach, and worth keeping — it is "
                        "cheap, it runs continuously, and it catches the loud "
                        "attacks, which are still most of them. What it cannot "
                        "do is catch an attack designed against it, and "
                        "designing against it is not difficult: encrypt "
                        "slowly, preserve extensions, raise entropy "
                        "gradually, imitate the I/O profile of ordinary work. "
                        "Every one of those choices costs the attacker time "
                        "and they make it anyway. Treat this as a filter, not "
                        "as an assurance."
                    ),
                    novice=(
                        "This is the usual way to spot ransomware: watch how files "
                        "behave. Are lots of them being renamed at once? Are their name "
                        "endings changing? Has the data suddenly started to look random, "
                        "which is what entropy measures and what scrambling causes? Is "
                        "the storage far busier than normal? Watching for these signs is "
                        "cheap, runs all the time, and catches the noisy attacks, which "
                        "are still most attacks. So keep it. Its weakness is that an "
                        "attacker who knows what it watches for can avoid all of it: "
                        "scramble slowly, leave the names alone, let the randomness creep "
                        "up, and look like an ordinary working day. Going slowly costs "
                        "the attacker time, and they pay it anyway. Use this to filter "
                        "out the obvious cases, and do not take its silence as proof that "
                        "all is well."
                    ),
                    expert=(
                        "Cheap, continuous, catches the loud attacks, which are still "
                        "most of them. Evaded by design: slow encryption, preserved "
                        "extensions, gradual entropy, normal-looking I/O. A filter, not "
                        "an assurance."
                    ),
                ),
            ),
            CatalogOption(
                id="signatures",
                name="Signature matching",
                summary=(
                    "Identify known malware by its fingerprint."
                ),
                details=L(
                    standard=(
                        "Essential at the endpoint and largely beside the "
                        "point at the storage layer, for a simple reason: by "
                        "the time you are examining snapshots, the malware is "
                        "not what you are looking at. You are looking at what "
                        "it did. Signatures also only recognize what has been "
                        "catalogued, whereas the shapes that corruption takes "
                        "generalize — there are far fewer ways to wreck a file "
                        "than there are programs that do it."
                    ),
                    novice=(
                        "A signature is a fingerprint of a known piece of malicious "
                        "software. Matching fingerprints is essential on laptops and "
                        "servers, where the aim is to stop the program from running. It "
                        "helps much less when you are checking saved copies of data, "
                        "because the program is not in those copies. Its damage is. A "
                        "fingerprint list also only knows the programs someone has "
                        "already recorded. Damage is easier to learn, because there are "
                        "far fewer ways to wreck a file than there are programs that "
                        "wreck them, so knowing what damage looks like also covers "
                        "programs nobody has seen yet."
                    ),
                    expert=(
                        "Essential at the endpoint, largely irrelevant at the storage "
                        "layer: snapshots hold the damage, not the malware. Signatures "
                        "cover only catalogued families; corruption shapes generalize."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="model",
        name="The trained model",
        blurb=(
            "What turns raw content into a judgement, and how it was "
            "taught."
        ),
        limits="Trained on 7,500+ ransomware variants (Dell figure)",
        region_ids=["classifier", "models"],
        options=[
            CatalogOption(
                id="variant-corpus",
                name="Variant corpus training",
                summary=(
                    "Thousands of ransomware variants, analysed for what "
                    "their damage looks like from the inside."
                ),
                details=L(
                    standard=(
                        "The corpus teaches the classifier the statistical "
                        "shapes corruption takes rather than the identities of "
                        "the programs causing it, which is what lets it "
                        "recognize variants nobody has catalogued. Keeping it "
                        "current is a vendor responsibility and a real one: a "
                        "corpus is a perishable asset, and the honest question "
                        "to ask a vendor is how often it is refreshed and what "
                        "happens to accuracy on families added after your "
                        "deployment shipped."
                    ),
                    novice=(
                        "The classifier is the part that decides whether data looks "
                        "healthy or damaged, and it had to be taught. Its teaching "
                        "material, the corpus, is a collection of thousands of different "
                        "ransomware programs, studied for the marks each leaves inside "
                        "files. The point is to learn what damage looks like, not to "
                        "memorise the names of the programs. That is why it can recognise "
                        "damage from a program nobody has listed yet. The collection goes "
                        "stale as new ransomware appears, and keeping it fresh is the "
                        "vendor's job. Two fair questions to ask a vendor: how often is "
                        "it updated, and how well does it do on ransomware that appeared "
                        "after you bought the product?"
                    ),
                    expert=(
                        "Teaches the shapes of corruption, not program identities, so it "
                        "generalizes to uncatalogued variants. The corpus is perishable: "
                        "ask refresh cadence and accuracy on families added after "
                        "deployment."
                    ),
                ),
            ),
            CatalogOption(
                id="accuracy",
                name="Accuracy and error budget",
                summary=(
                    "99.99% by Dell's figure — but the two error types are not equally "
                    "expensive."
                ),
                details=L(
                    standard=(
                        "A false positive costs an unnecessary investigation "
                        "and some credibility. A false negative "
                        + term("false negative", "certifies a corrupted snapshot as clean")
                        + ", and somebody restores "
                        "from it — reinstating the attack from a copy the "
                        "product vouched for. Those are not comparable "
                        "outcomes, and a detection product should be evaluated "
                        "almost entirely on the second. When comparing "
                        "vendors, the useful question is not the headline "
                        "accuracy figure but which error the figure is "
                        "tuned against."
                    ),
                    novice=(
                        "The tool can be wrong in two ways, and they do not cost the "
                        "same. A false positive is a false alarm: it says a good copy is "
                        "damaged. That costs an investigation nobody needed and a little "
                        "trust. A false negative is a miss: it says a damaged copy is "
                        "clean. Someone then restores from that copy, and the attack is "
                        "back, from a copy the product vouched for. The second mistake is "
                        "far worse, so judge a detection product almost entirely on how "
                        "rarely it makes it. When you compare vendors, look past the "
                        "headline accuracy number and ask which of the two mistakes the "
                        "product was tuned to avoid."
                    ),
                    expert=(
                        "The two errors are asymmetric. A false positive costs an "
                        "investigation; a false negative certifies a corrupt snapshot and "
                        "reinstates the attack on restore. Evaluate on the second, and "
                        "ask which error the headline figure is tuned against."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="output",
        name="What the analysis produces",
        blurb=(
            "The difference between an alert and a usable recovery "
            "decision."
        ),
        limits="Forensic report naming the last provably clean copy",
        region_ids=["verdict"],
        options=[
            CatalogOption(
                id="clean-copy",
                name="Last known clean copy",
                summary=(
                    "A named snapshot and a timestamp, with the evidence "
                    "attached."
                ),
                details=L(
                    standard=(
                        "The deliverable that matters. During an incident "
                        "nobody needs to be told they are under attack; they "
                        "need to know which copy to restore. Without that, the "
                        "options are the newest copy — which reinstates the "
                        "attack — or something far enough back to feel safe, "
                        "which discards weeks of legitimate work. The gap "
                        "between those two is precisely what a precise answer "
                        "is worth, and it is usually the largest single number "
                        "in the incident's cost."
                    ),
                    novice=(
                        "This is the result that matters. In the middle of an attack "
                        "nobody needs telling that they are under attack. They need to "
                        "know which saved copy to bring back. Without that, there are two "
                        "bad choices. Bring back the newest copy, and the damage comes "
                        "back with it. Or go back far enough to feel safe, and throw away "
                        "weeks of good work. A precise answer, one named copy with a date "
                        "and time and the evidence for it, is worth exactly the "
                        "difference between those two choices. That difference is usually "
                        "the biggest single cost of the whole incident."
                    ),
                    expert=(
                        "The deliverable: a named snapshot and timestamp with evidence. "
                        "The alternatives are the newest copy, which reinstates the "
                        "attack, or a far-back one, which discards weeks of work. That "
                        "gap is usually the incident's largest cost."
                    ),
                ),
            ),
            CatalogOption(
                id="forensics",
                name="Forensic detail and scope",
                summary=(
                    "Which files, which systems, and when it started."
                ),
                details=L(
                    standard=(
                        "Beyond the recovery point, the analysis establishes "
                        "the shape of the incident: which data was touched, "
                        "how far back the earliest corruption goes, and "
                        "therefore "
                        + term("dwell time", "how long the attacker had access before acting")
                        + " — the dwell time. That last figure is what "
                        "regulators, insurers, and the eventual post-incident "
                        "review will all ask for first, and reconstructing it "
                        "after the fact without content evidence is close to "
                        "guesswork."
                    ),
                    novice=(
                        "Beyond naming the copy to restore, the analysis also describes "
                        "the attack itself. It shows which data was touched and how far "
                        "back the first damage goes. From that you can work out how long "
                        "the attacker was inside before doing anything, which is called "
                        "the dwell time. Regulators, insurers and the review held after "
                        "the incident will all ask for that number first. Without "
                        "evidence taken from the data itself, working it out afterwards "
                        "is close to guessing."
                    ),
                    expert=(
                        "Scope, earliest corruption and therefore dwell time, established "
                        "from content. The first figure regulators, insurers and the "
                        "post-incident review ask for; near guesswork without content "
                        "evidence."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="snapshots",
        name="Snapshot and retention policy",
        blurb=(
            "The timeline the analysis navigates — and how far back it "
            "goes."
        ),
        limits="Frequency sets granularity; retention sets how far back you can go",
        region_ids=["snap-1", "snap-4", "snap-7"],
        options=[
            CatalogOption(
                id="frequency",
                name="Snapshot frequency",
                summary=(
                    "How much work you lose between the last clean copy "
                    "and the corruption."
                ),
                details=L(
                    standard=(
                        "Snapshot interval sets the granularity of any "
                        "recovery point — this is the recovery point "
                        "objective, or RPO, in its most literal form. Hourly "
                        "snapshots mean at most an hour of work sits between "
                        "the clean copy and the first corrupt one. Daily "
                        "snapshots mean a day. Since content analysis can only "
                        "name a copy that exists, frequency is a limit on how "
                        "good the answer can possibly be, however good the "
                        "detection is."
                    ),
                    novice=(
                        "How often you take snapshots decides how much work can be lost. "
                        "The measure has a name, the recovery point objective or RPO: the "
                        "most recent moment you can go back to. With a snapshot every "
                        "hour, at most an hour of work sits between the last good copy "
                        "and the first damaged one. With one a day, it is a day. The "
                        "analysis can only point at a copy that exists, so however good "
                        "the detection is, it cannot do better than the gap between your "
                        "snapshots."
                    ),
                    expert=(
                        "Interval is the RPO in its literal form: hourly loses at most an "
                        "hour, daily a day. Content analysis can only name a copy that "
                        "exists, so frequency caps the quality of the answer."
                    ),
                ),
            ),
            CatalogOption(
                id="retention",
                name="Retention depth",
                summary=(
                    "Whether a clean copy still exists once dwell time is "
                    "measured in weeks."
                ),
                details=L(
                    standard=(
                        "The uncomfortable arithmetic of long dwell times: if "
                        "an attacker was inside for six weeks and retention is "
                        "four, every surviving copy is corrupt and there is "
                        "nothing for the analysis to find. Retention depth "
                        "should be set against realistic dwell times rather "
                        "than against storage cost, and realistic dwell times "
                        "are considerably longer than most estates assume."
                    ),
                    novice=(
                        "Retention is how long you keep old snapshots before deleting "
                        "them. It matters because attackers often sit inside a network "
                        "for a long time before acting; that waiting time is called dwell "
                        "time. Do the sum: if the attacker was inside for six weeks and "
                        "you keep four weeks of copies, every copy you still have is "
                        "damaged and the analysis has nothing clean to find. So decide "
                        "how far back to keep copies by how long attackers really stay "
                        "hidden, not by what the storage costs. They stay hidden for much "
                        "longer than most organisations assume."
                    ),
                    expert=(
                        "If dwell time exceeds retention, every surviving copy is "
                        "corrupt: six weeks inside against four weeks kept leaves nothing "
                        "to find. Size retention to realistic dwell times, not storage "
                        "cost."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="immutability",
        name="Immutability and isolation",
        blurb=(
            "Making sure the copy the analysis names still exists when you "
            "reach for it."
        ),
        limits="Retention Lock, operational air gap, isolated vault",
        region_ids=["recovery"],
        options=[
            CatalogOption(
                id="retention-lock",
                name="Immutable snapshots",
                summary=(
                    term("immutable snapshot", "Copies that cannot be deleted or altered, even with administrative credentials.")
                ),
                details=L(
                    standard=(
                        "A well-run attack deletes the backups before "
                        "encrypting anything, using the administrative access "
                        "it already has — which is why immutability is not a "
                        "compliance feature but a survival one. Locked copies "
                        "cannot be removed within their retention period by "
                        "anybody, including whoever holds the credentials. "
                        "Detection and immutability answer different halves of "
                        "the same problem: one tells you which copy, the other "
                        "guarantees the copy is still there."
                    ),
                    novice=(
                        "A well-run attack deletes the backups first, before it scrambles "
                        "anything, using the administrator passwords it has already "
                        "stolen. Immutable means unchangeable: a locked copy cannot be "
                        "deleted or altered by anyone until its keeping period ends, not "
                        "even by someone holding those passwords. So this is a survival "
                        "feature, not paperwork for an audit. Detection and locking solve "
                        "two halves of one problem. Detection tells you which copy to "
                        "use. Locking makes sure that copy is still there when you go to "
                        "fetch it."
                    ),
                    expert=(
                        "A competent attack deletes backups first with the admin access "
                        "it holds. Locked copies cannot be removed inside their retention "
                        "period by anyone. Detection names the copy; immutability "
                        "guarantees it exists."
                    ),
                ),
            ),
            CatalogOption(
                id="air-gap",
                name="Operational air gap",
                summary=(
                    "A vault reachable only from the vault side, and only "
                    "briefly."
                ),
                details=L(
                    standard=(
                        "The isolated vault this repo's PowerProtect twin "
                        "models in full: a copy in an environment with no "
                        "route in from production, where the link opens from "
                        "the vault side on a schedule and closes again. It is "
                        "the strongest guarantee available that a copy exists, "
                        "and it says nothing whatsoever about whether that "
                        "copy is clean — which is the gap this product fills."
                    ),
                    novice=(
                        "An air gap is a deliberate break in the connection between your "
                        "everyday systems and a protected copy of your data. The "
                        "protected copy sits in a vault with no way in from the everyday "
                        "side. The link is opened from inside the vault, on a timetable, "
                        "and then closed again. This repo's PowerProtect twin shows the "
                        "whole thing. It is the strongest promise you can get that a copy "
                        "still exists. It promises nothing about whether that copy is "
                        "clean, and that is the question this product answers."
                    ),
                    expert=(
                        "The isolated vault of the PowerProtect twin: no route in from "
                        "production, link opened from the vault side on a schedule. "
                        "Strongest guarantee a copy exists, silent on whether it is "
                        "clean."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="estate",
        name="Estate coverage",
        blurb=(
            "Which systems the analysis reaches, and what happens to the "
            "ones it does not."
        ),
        limits="PowerStore, PowerMax (reported November 2026), PowerProtect Cyber Recovery vault. File and object: illustrative",
        region_ids=["array"],
        options=[
            CatalogOption(
                id="block",
                name="Block storage — PowerStore and PowerMax",
                summary=(
                    "Detection on the arrays serving databases and virtual "
                    "machines."
                ),
                details=L(
                    standard=(
                        "Both twinned separately in this repo. Block arrays "
                        "hold the systems whose corruption is hardest to "
                        "notice and most expensive to restore incorrectly — "
                        "databases, where a partially-encrypted page can sit "
                        "undetected for a long time and then surface as a "
                        "puzzling application fault rather than as an "
                        "incident."
                    ),
                    novice=(
                        "Block storage is the kind of storage that databases and virtual "
                        "machines sit on. PowerStore and PowerMax are Dell's block "
                        "arrays, and each has its own twin in this repo. These systems "
                        "matter most here because damage to a database is the hardest to "
                        "notice and the most costly to restore wrongly. A database page "
                        "that is only partly scrambled can sit unseen for a long time. "
                        "When it finally shows up, it looks like a strange fault in an "
                        "application and not like an attack."
                    ),
                    expert=(
                        "PowerStore and PowerMax, both twinned here. Databases are where "
                        "corruption is hardest to see and costliest to restore wrongly: a "
                        "partially encrypted page surfaces late, as an application fault."
                    ),
                ),
            ),
            CatalogOption(
                id="file-object",
                name="File and object — PowerScale and beyond",
                summary=(
                    "Unstructured data, where most of the volume and most "
                    "of the exposure lives."
                ),
                details=L(
                    standard=(
                        "Unstructured file data is where ransomware usually "
                        "starts, because it is the largest surface and the "
                        "least closely watched. It is also where content "
                        "analysis works most naturally, since documents and "
                        "images have well-understood internal structure that "
                        "either parses or does not. Dell has not announced "
                        "Cyber Detect for PowerScale as of September 2026; "
                        "unstructured data reaches the analysis today through "
                        "backups scanned in the PowerProtect Cyber Recovery "
                        "vault. This option is illustrative."
                    ),
                    novice=(
                        "Unstructured data means ordinary files: documents, images and "
                        "the like, as opposed to databases. Ransomware usually starts "
                        "there, because there is so much of it and so few people watching "
                        "it. Reading contents also works well on files, since a document "
                        "or an image has a known internal layout that either reads "
                        "correctly or does not. A caution on what you can buy: as of "
                        "September 2026 Dell has not announced Cyber Detect for "
                        "PowerScale, its file storage. Today, files reach the analysis "
                        "only through backups that are scanned inside the PowerProtect "
                        "Cyber Recovery vault. This option is shown as an example, not as "
                        "a product."
                    ),
                    expert=(
                        "Largest and least watched surface, and a natural fit: documents "
                        "and images either parse or do not. No Cyber Detect for "
                        "PowerScale announced as of September 2026; file data is scanned "
                        "via backups in the Cyber Recovery vault. Illustrative."
                    ),
                ),
            ),
            CatalogOption(
                id="observability",
                name="Alerting and AIOps integration",
                summary=(
                    "Getting the verdict in front of the right people "
                    "quickly."
                ),
                details=L(
                    standard=(
                        "A finding that sits in a console nobody watches is "
                        "not a control. Integration with the estate's "
                        "observability and ticketing — this repo's CloudIQ "
                        "twin covers the AIOps side — is what turns an "
                        "analysis result into a response. During an incident "
                        "the useful measure of a detection product includes "
                        "how fast its answer reached a human who could act on "
                        "it."
                    ),
                    novice=(
                        "A finding that sits on a screen nobody looks at protects "
                        "nothing. The result has to reach the people who can act on it, "
                        "through the tools they already use to watch their systems and to "
                        "raise work tickets. This repo's CloudIQ twin covers that "
                        "monitoring side. During an attack, part of what makes a "
                        "detection product good is how fast its answer got to a person "
                        "who could do something about it."
                    ),
                    expert=(
                        "An unwatched finding is not a control. Integrate with "
                        "observability and ticketing (the CloudIQ twin covers AIOps); "
                        "time for the verdict to reach someone who can act is part of the "
                        "measure."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="operations",
        name="Running it",
        blurb=(
            "Scheduling, cost, and the rehearsal that decides whether any "
            "of this works."
        ),
        limits="Continuous or scheduled scanning; resource cost on the array",
        region_ids=["inspect", "recovery"],
        options=[
            CatalogOption(
                id="scanning-schedule",
                name="Scan scheduling",
                summary=(
                    "How often content analysis runs, and what it costs to "
                    "run it."
                ),
                details=L(
                    standard=(
                        "Continuous analysis of new snapshots shrinks the "
                        "interval between corruption and discovery to the "
                        "length of one scan, which is the whole game — in the "
                        "incident this twin traces, five of the six days were "
                        "spent before anyone had a reason to look. Reading "
                        "every byte is not free, so the schedule is a genuine "
                        "trade between detection latency and array resources, "
                        "and it should be made deliberately rather than left "
                        "at a default."
                    ),
                    novice=(
                        "If every new snapshot is checked as soon as it is taken, damage "
                        "is found within the time one check takes. That is the whole aim. "
                        "In the incident this twin plays out, five of the six days went "
                        "by before anyone had a reason to look. Reading every byte takes "
                        "real work from the array, though, so how often to scan is a true "
                        "trade: faster discovery against capacity left for your "
                        "applications. Make that choice on purpose. Do not leave it at "
                        "whatever setting the product shipped with."
                    ),
                    expert=(
                        "Continuous scanning cuts time-to-discovery to one scan; in this "
                        "twin's incident five of six days passed before anyone looked. "
                        "Reading every byte costs array resources, so set the schedule "
                        "deliberately."
                    ),
                ),
            ),
            CatalogOption(
                id="rehearsal",
                name="Recovery rehearsal",
                summary=(
                    "Practising the restore before you need it."
                ),
                details=L(
                    standard=(
                        "The step that is always agreed to and rarely done. A "
                        "recovery plan that has never been executed is a "
                        "hypothesis, and incidents are a poor time to test "
                        "one. Rehearsal also surfaces the unglamorous "
                        "blockers — who has the authority to declare an "
                        "incident, who can approve a restore, whether the "
                        "runbook references a system that was decommissioned "
                        "last year."
                    ),
                    novice=(
                        "Everyone agrees to practise a recovery, and few do it. A "
                        "recovery plan that has never been carried out is only a guess, "
                        "and the middle of an attack is a bad time to find out whether "
                        "the guess was right. A practice run also turns up the dull "
                        "obstacles. Who is allowed to declare an incident? Who can "
                        "approve bringing data back? Does the written procedure, the "
                        "runbook, point at a system that was switched off for good last "
                        "year?"
                    ),
                    expert=(
                        "Always agreed, rarely done. An unexecuted plan is a hypothesis. "
                        "Rehearsal surfaces authority to declare, authority to restore, "
                        "and stale runbook references."
                    ),
                ),
            ),
        ],
    ),
]
