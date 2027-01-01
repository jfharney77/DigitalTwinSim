"""The tour: everything in the open, one setting, and eight lines that it never touched."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-lamp-is-green-and-eight-are-open"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk along the lines between a company's computers and its files, to see who can read along.", standard="Seven stops from an open network to a sealed one, and to the few machines that can't take part.",
            expert="SMB3 encryption and the legacy clients it leaves behind."),
    beats=[
        beat("files-on-a-box", "Files on one box", "A box of files, and 100 computers", ["computers", "main-zone", "scanner"], dict(
            novice="On the right is a storage box with twelve shared folders. On the left are 100 computers that fetch files from it all day, one square for each. Below them is the scanner in the hall, which stores its pictures there too.",
            standard="A PowerScale box with twelve shares on the right, and its 100 computers on the left. The scanner in the hall is one of them.", expert="12 SMB shares, 100 clients, one of them a scanner."), ms=20_000),
        beat("some-are-old", "Some of them are old", "Eight of them are old", ["computers", "scanner"], dict(
            novice="To seal what they exchange, both sides have to know how. 92 computers do. Eight are too old, and the scanner is one of those.",
            standard="Sealing needs SMB3, which Windows has had since Windows 8 and Windows Server 2012. Eight machines here are older.", expert="92 with SMB3, 8 without.")),
        beat("like-postcards", "Like postcards", "As delivered", ["open-line", "main-zone", "encrypt"], dict(
            novice="As the box is delivered, nothing is sealed. Every file travels like a postcard, and whoever stands along the way can read it.",
            standard="Encryption is off as delivered. Every line can be read, and every share can be reached over it.", expert="Default: clear text."), whole=True, ms=20_000),
        beat("the-first-setting", "The first setting", "Encryption is switched on", ["encrypt", "sealed-line", "computers"], dict(
            novice="Now encryption is on. Computers that connect anew are sealed, and the others follow during the morning. By noon all of them have connected again. The settings page says: on.",
            standard="Encryption is on. Every new connection is sealed where the computer knows how, and by noon all connections will be new.", expert="Enabled; clients renegotiate through the morning."), whole=True, ms=26_000,
             question=question(L, dict(novice="It is noon, and the setting has been on for hours. How do you find out whether every file now travels sealed?",
                                       standard="Encryption is on. How do you find out whether everything really is encrypted?", expert="Encryption enabled. How do you verify coverage?"),
                               [(dict(novice="The settings page says that it is on, so it does", standard="The setting says so", expert="Read the setting"), False),
                                (dict(novice="By looking at what each connected computer speaks", standard="By looking which dialect each connected computer speaks", expert="List sessions by dialect"), True),
                                (dict(novice="By measuring whether copying has become slower", standard="By measuring the speed", expert="Benchmark it"), False)],
                               dict(novice="The setting says what the box offers. Whether the other side can take it is seen only in the list of connected computers.",
                                    standard="The setting says what the box offers. The list of sessions shows who took it.", expert="The setting is an offer; the negotiated dialect is the evidence."))),
        beat(SIGNATURE_STEP_ID, "It is on, and eight are open", "The setting is on, and eight are open", ["encrypt", "computers", "open-line", "main-zone"], dict(
            novice="The first setting is on, and 92 squares are green. Now look at the last eight. They couldn't be sealed, and the box let them in as before. Their line runs in the open, in orange, to all twelve folders. Every file that the scanner or the seven others "
                   "touch can be read on the way. Nobody gets an error, and nobody gets a warning. The setting tells you what the box offers, and the list of connected computers tells you the truth.",
            standard="92 are sealed. Eight can't be, and the setting lets them in unencrypted, to every share. No error appears anywhere, because nothing has failed: \"Both encrypted and unencrypted clients are allowed access\", says Dell. The list of sessions shows "
                     "them, and the setting doesn't.",
            expert="92 encrypted, 8 clear-text on all 12 shares, no error. Opportunistic by design; only the session list shows it."), whole=True, ms=36_000),
        beat("the-second-setting", "The second setting, and its price", "Nothing unsealed gets in", ["reject", "scanner", "open-line"], dict(
            novice="A second setting turns away whoever can't be sealed. Nothing can be read any more. And on Tuesday morning people stand in front of a scanner that doesn't work.",
            standard="Reject Unencrypted Access closes the gap and shuts out the eight. Nothing can be read, and the scanner is dead.", expert="Reject on: no clear text, 8 outages."), whole=True),
        beat("a-side-door", "A side door", "A side door with one folder", ["side-zone", "open-line", "main-zone"], dict(
            novice="Where the old ones have to stay, they get an entrance of their own with a single folder behind it. They are still in the open, and eight remains eight. But a listener now finds one folder and not twelve. Under the map on the first page you can try both settings "
                   "yourself.",
            standard="An access zone with one folder keeps the old ones working. Their number hasn't changed. What can be read along has shrunk from twelve shares to one. Try both settings in the panel under the map.",
            expert="A legacy zone with one share: same count, smaller exposure."), whole=True, ms=26_000),
    ],
)
