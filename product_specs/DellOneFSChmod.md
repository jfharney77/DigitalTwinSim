# OneFS permissions: say "done" when Linux closes a folder that Windows has written a list for, and leave it open

- **Twin:** `DellOneFSChmod` · **Family:** storage · **Status:** proposed
- **Nearest twin:** The spec for `DellOneFSFilenameCase` has Windows open the wrong one of two files. The spec for `DellNFSSixteenGroups` keeps people out who should get in. This one is about a door that somebody has closed, and that stands open.

## The idea

Linux and Windows think differently about who may do what. For Linux there are nine little switches on a file: three for the owner, three for one group, three for everybody else. For Windows there is a list with names, as long as one likes. A file server that serves both must keep both, and OneFS does it like this. If nobody has written a list, the switches count. If there is one, the list counts, for everybody, and the switches are only for show. That is sensible. Now somebody on Linux wants to close their folder. They type the command that every Linux user knows: only for me. It comes back without a word, and without a word means that it has worked. But the folder has a list, from the time when it was made under Windows. The list hasn't been touched. The folder is as open as before. In the display there is a tiny plus sign that says so, and one has to know it.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| If a file has a real list, all access is checked against the list, for every kind of client | read from Dell, summarised ([paper on OneFS and permissions](https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-authentication-identity-management-and-authorization)) |
| If it has none, OneFS makes one up for Windows from the switches, and doesn't store it | read in the same paper |
| How the two are treated is a policy for the whole cluster, and the default is called Balanced | read in the same paper. Its choices in detail couldn't be read |
| A plain `chmod 700` on a folder with a list left the list as it was. A plus sign in the display shows that there is one | read from Dell, summarised ([article 000199996](https://www.dell.com/support/kbdoc/en-za/000199996/powerscale-reversi&)) |
| On the cluster itself `chmod -b 700` throws the list away and puts the switches in its place. Dell says that the customer should agree first | read in the same article |
| Somebody on Red Hat saw the same: the command ran, and nothing changed until the list was removed on the cluster | read in Dell's forum, summarised ([thread](https://dell.com/community/Isilon/Problem-nfs-export-on-Red-Hat-client-not-preserve-file-access/m-p/7343213)) |
| Fifty people in the department, and three colleagues whom the list names for a reason | illustrative |

**Added up:** Fifty people get in by the list. The owner wants to be alone, and after the command 49 still get in who shouldn't. If the list is thrown away, 1 gets in and 49 don't, and among the 49 are the three who should have stayed.

## The picture

No address of a picture was seen. Use a drawing of a door with nine switches and a list beside it. Do not copy anything.

## The map

A door is seen from the front. **On its frame are nine small switches in three rows, and beside it hangs a list with names, held by a nail.** **Before the door stands a porter who looks at the list, if there is one, and only otherwise at the switches.** **Somebody comes from the left, throws six switches, hears them click, and goes away content.** **The porter hasn't looked up. People go on walking in, one after the other, and each is on the list.** At the very edge of the frame is a small plus sign, no larger than a fly. From the right, from inside the house, somebody else comes with pliers. **They pull out the nail, the list falls, and now the switches count.** On the floor lies the list, and three names on it are underlined in red. A third person stands at a desk with a pencil and strikes out names on a list one by one. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `the-switch-clicks`. **Ledger:** the fifty people in the department: rightly in, wrongly in, out. The total is 50 on every step.

| Step | What happens | Rightly in / wrongly in / out | Shut out by mistake |
|---|---|---|---|
| 1 | The folder is for all, and the Windows list says so | 50 / 0 / 0 | 0 |
| 2 | The owner wants it for themselves and types `chmod 700` on Linux. No error appears | 1 / 49 / 0 | 0 |
| 3 | On the cluster the list is thrown away with `chmod -b 700` | 1 / 0 / 49 | 0 |
| 4 | The same on another folder, where three colleagues should have kept their place | 1 / 0 / 49 | 3 |
| 5 | On that folder the list is changed instead, from Windows | 4 / 0 / 46 | 0 |

Step 2 makes the claim: the command has run, the switches show what was wanted, and 49 people can still read everything. Step 3 is the cure for a simple wish. Step 4 is its cost, for nine switches can't say "me and these three". Step 5 is the way that always works, and it has to be done by somebody who knows that the list is there.

## Components, builds and tour

- **Categories:** nine switches, list, nail, porter, click, plus sign, pliers, pencil.
- **Builds:** Linux only. Windows only. A folder made in Windows and used from Linux.
- **Signature step:** `six-clicks-and-nobody-looks-up`
- **Question:** A Linux user types chmod 700 on a folder in OneFS that has a Windows list. No error appears. Who can open it? A: only the owner. B: whoever the list allows. C: nobody. Answer: B.

## Tests that only this twin has

- The three figures add to 50 on every step.
- As long as the list hangs, the switches change no one's access.
- The plus sign is there exactly as long as the list is.
- No step in which access is wrong ever shows an error.

## Open questions

- What does each of the cluster's policies do with this command? Besides Balanced there are others, and with one of them the list may be thrown away or changed. The guide has to be read, and the build must name its policy.
- Does the command really come back without an error in each case? The forum and the article describe it so, for particular versions.
- Would NFSv4, which knows lists itself, show the owner what is there? It wasn't read, and it would be the friendliest way out.
