# DellOneFSSMBEncryption

A twin of OneFS SMB encryption. Its one idea: **File storage that encrypts the line to every computer that can do it: one switch then decides whether old computers that can't are let in unsealed or turned away.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellOneFSSMBEncryption.md`](../product_specs/DellOneFSSMBEncryption.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellOneFSSMBEncryption        # backend :8413, frontend :5586
```

Trace endpoint: `GET /api/seal` (7 steps, the last 5 of them the act, `seal`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-lamp-is-green-and-eight-are-open` (`#tour/the-lamp-is-green-and-eight-are-open`); the beat before it, `the-first-setting`, carries the question.

## The act

The 100 computers, in computers. The rows add to the last column on every step.

| Step | Label | Sealed | Open, anyone can read along | Turned away | All computers |
|---|---|---|---|---|---|
| 2 | As delivered | 0 | 100 | 0 | 100 |
| 3 | Encryption is switched on | 33 | 67 | 0 | 100 |
| 4 | The setting is on, and eight are open | 92 | 8 | 0 | 100 |
| 5 | Nothing unsealed gets in | 92 | 0 | 8 | 100 |
| 6 | A side door with one folder | 92 | 8 | 0 | 100 |

Under the map the reader sets "Computers without SMB3" (5 choices) and "Encryption" (2 choices) and "Whoever can't encrypt" (3 choices). The page looks up one of 30 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "By default, SMB3 encryption is disabled." [Dell article 000206558, SMB encryption on PowerScale, changed 7 July 2025](https://www.dell.com/support/kbdoc/000206558/how-to-disable-enable-smb-encryption-in-isilon-along-with-additional-information-on-smb2-smb3-verisons), read 2027-01-01.
- The setting is called "Enable encryption on encryption-capable SMB clients". With it, "Both encrypted and unencrypted clients are allowed access." [Dell article 000206558, SMB encryption on PowerScale, changed 7 July 2025](https://www.dell.com/support/kbdoc/000206558/how-to-disable-enable-smb-encryption-in-isilon-along-with-additional-information-on-smb2-smb3-verisons), read 2027-01-01.
- SMB3 "is supported since Windows 8/Windows Server 2012". Windows 7 and earlier don't have it. [Dell article 000206558, SMB encryption on PowerScale, changed 7 July 2025](https://www.dell.com/support/kbdoc/000206558/how-to-disable-enable-smb-encryption-in-isilon-along-with-additional-information-on-smb2-smb3-verisons), read 2027-01-01.
- A second setting, Reject Unencrypted Access, "rejects both the SMB2 and SMB1 traffic". It has no effect until encryption is switched on. [Dell article 000206558, SMB encryption on PowerScale, changed 7 July 2025](https://www.dell.com/support/kbdoc/000206558/how-to-disable-enable-smb-encryption-in-isilon-along-with-additional-information-on-smb2-smb3-verisons), read 2027-01-01.
- There is no setting that admits SMB3 alone. [Dell article 000206558, SMB encryption on PowerScale, changed 7 July 2025](https://www.dell.com/support/kbdoc/000206558/how-to-disable-enable-smb-encryption-in-isilon-along-with-additional-information-on-smb2-smb3-verisons), read 2027-01-01.
- The article says that Reject Unencrypted Access is on as delivered. [Dell article 000206558, SMB encryption on PowerScale, changed 7 July 2025](https://www.dell.com/support/kbdoc/000206558/how-to-disable-enable-smb-encryption-in-isilon-along-with-additional-information-on-smb2-smb3-verisons), read 2027-01-01.
- An owner found it set to No in the access zone, where "the Access Zone setting (whether explicit or defaulted) overrides the global setting". The two pages don't agree, so look at the zone itself. [Dell community, SMB3 Encryption](https://dell.com/community/en/conversations/isilon/smb3-encryption/647f863df4ccf8a8de538aec), read 2027-01-01.
- The same owner: with the zone set to Yes, a Windows Server 2008 R2 is turned away from every share, encrypted or not. With No it gets in everywhere. He found no such setting for a single share; Dell's article speaks of one. [Dell community, SMB3 Encryption](https://dell.com/community/en/conversations/isilon/smb3-encryption/647f863df4ccf8a8de538aec), read 2027-01-01.
- The command "isi smb sessions list --verbose --format=table" shows "what version of the SMB protocol the clients are using." [Dell article 000206558, SMB encryption on PowerScale, changed 7 July 2025](https://www.dell.com/support/kbdoc/000206558/how-to-disable-enable-smb-encryption-in-isilon-along-with-additional-information-on-smb2-smb3-verisons), read 2027-01-01.
- An administrator switched encryption off. Some computers stayed with their old session for more than 20 minutes, and things ran about 15% faster afterwards. One person's figures from one site. [Dell community, disable SMB3, potential impact](https://www.dell.com/community/en/conversations/isilon/disable-smb3-potential-impact/6914b48cab6981352678018f), read 2027-01-01.

**Worked out from those**

- 92 of 100 computers can be sealed and eight can't. If each moves the same amount, 8% of the traffic can be read for as long as the eight may come in.

**Chosen for this example**

- The 100 computers, the eight old ones, the 12 shares, and the third that has made a new connection after a few minutes. That old sessions go on for a while after switching on is taken over from the owner who switched it off.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec says nothing on the settings page tells that old computers go on in the open. Dell's wording for the setting does hint at it: "on encryption-capable SMB clients". The twin quotes it, and doesn't say that nothing is said.
- Dell's article and an owner of OneFS 8.2 disagree on whether the second setting is on as delivered. The current guide couldn't be opened, so the twin shows both and tells the reader to look at the zone.
- They disagree as well on whether it can be set for a single share. The side door is therefore a zone of its own, which both pages support.
- The 12 shares are drawn as squares, so that the third and the fifth step, which have the same ledger, look different on the map.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- all computers are the total on every step
- the five states
- the same count reaches less by the side door
- an old computer is never sealed
- the second setting does nothing alone and with the first nobody is readable

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
