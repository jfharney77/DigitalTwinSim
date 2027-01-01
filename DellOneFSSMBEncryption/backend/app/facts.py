"""What the SMB encryption twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The office in the story. Illustrative.
COMPUTERS = 100
OLD = 8
#: Shares on the storage box, and how many folders the small side door leads to. Illustrative.
SHARES = 12
SIDE_SHARES = 1
#: How many computers have made a new connection a little after the setting was changed. Illustrative.
RECONNECTED = 33

_READ = "2027-01-01"
_ARTICLE = ("Dell article 000206558, SMB encryption on PowerScale, changed 7 July 2025",
            "https://www.dell.com/support/kbdoc/000206558/how-to-disable-enable-smb-encryption-in-isilon-along-with-additional-information-on-smb2-smb3-verisons")
_ZONES = ("Dell community, SMB3 Encryption", "https://dell.com/community/en/conversations/isilon/smb3-encryption/647f863df4ccf8a8de538aec")
_OFF = ("Dell community, disable SMB3, potential impact", "https://www.dell.com/community/en/conversations/isilon/disable-smb3-potential-impact/6914b48cab6981352678018f")

FACTS = [
    from_dell("\"By default, SMB3 encryption is disabled.\"", *_ARTICLE, _READ),
    from_dell("The setting is called \"Enable encryption on encryption-capable SMB clients\". With it, \"Both encrypted and unencrypted clients are allowed access.\"", *_ARTICLE, _READ),
    from_dell("SMB3 \"is supported since Windows 8/Windows Server 2012\". Windows 7 and earlier don't have it.", *_ARTICLE, _READ),
    from_dell("A second setting, Reject Unencrypted Access, \"rejects both the SMB2 and SMB1 traffic\". It has no effect until encryption is switched on.", *_ARTICLE, _READ),
    from_dell("There is no setting that admits SMB3 alone.", *_ARTICLE, _READ),
    from_dell("The article says that Reject Unencrypted Access is on as delivered.", *_ARTICLE, _READ),
    from_dell("An owner found it set to No in the access zone, where \"the Access Zone setting (whether explicit or defaulted) overrides the global setting\". The two pages don't agree, so look at the zone itself.", *_ZONES, _READ),
    from_dell("The same owner: with the zone set to Yes, a Windows Server 2008 R2 is turned away from every share, encrypted or not. With No it gets in everywhere. He found no such setting for a single share; Dell's article speaks of one.",
              *_ZONES, _READ),
    from_dell("The command \"isi smb sessions list --verbose --format=table\" shows \"what version of the SMB protocol the clients are using.\"", *_ARTICLE, _READ),
    from_dell("An administrator switched encryption off. Some computers stayed with their old session for more than 20 minutes, and things ran about 15% faster afterwards. One person's figures from one site.", *_OFF, _READ),
    worked_out("92 of 100 computers can be sealed and eight can't. If each moves the same amount, 8% of the traffic can be read for as long as the eight may come in."),
    illustrative("The 100 computers, the eight old ones, the 12 shares, and the third that has made a new connection after a few minutes. That old sessions go on for a while after switching on is taken over from the owner who switched it off."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellOneFSSMBEncryption.md, and why.
CHANGES = [
    "The spec says nothing on the settings page tells that old computers go on in the open. Dell's wording for the setting does hint at it: \"on encryption-capable SMB clients\". The twin quotes it, and doesn't say that nothing is said.",
    "Dell's article and an owner of OneFS 8.2 disagree on whether the second setting is on as delivered. The current guide couldn't be opened, so the twin shows both and tells the reader to look at the zone.",
    "They disagree as well on whether it can be set for a single share. The side door is therefore a zone of its own, which both pages support.",
    "The 12 shares are drawn as squares, so that the third and the fifth step, which have the same ledger, look different on the map.",
]
