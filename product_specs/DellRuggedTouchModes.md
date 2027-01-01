# Rugged touch modes: take raindrops for fingers until somebody tells the screen that it is raining, and then sometimes miss the finger

- **Twin:** `DellRuggedTouchModes` · **Family:** client · **Status:** proposed
- **Nearest twin:** The spec for `DellProRugged10Tablet` says which sockets stay shut in the rain. `DellMonitorP2424HT` is about the way a touch takes to the computer. `DellProActivePenPN526` matches a pen to a screen. This one is about a screen that can't tell what is touching it.

## The idea

A tablet that may get wet lies on the bonnet of a car, and it rains. Nothing leaks. The screen is bright, the program runs, and boxes are being ticked that nobody has ticked. The glass doesn't feel pressure. It feels that something is lying on it that conducts a little, and a finger does that, and so does water. So it has to be told what to expect. There is a small program with three settings. The first is for dry fingers, the second for gloves and the third for drops. In the third the screen looks more closely and throws away whatever looks like water, and then a real finger is thrown away now and then as well. That is a fair price in the rain. It is a bad one the next morning in the office, when the sun shines and the setting is still on water. Then the tablet seems broken, because it overlooks every fifth touch. It can't know that the rain has stopped. Whoever changed the setting has to change it back.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| There are three settings: finger or passive pen, water, and glove. The first is meant for dry surroundings and is the default | read from Dell, summarised ([article 000175242](https://www.dell.com/support/kbdoc/ja-jp/000175242/rugged?lang=en)) |
| The title of that article in one of its versions says that rain drops may be registered as taps | read as a title in a search result ([same article](https://www.dell.com/support/kbdoc/ro-ro/000175242/latitude-rugged-systems-may-register-rain-drops-as-taps-on-touchscreen?lang=en)) |
| The water setting helps to tell drops from touches that are meant | read in the first article |
| With gloves or water set, a finger or a passive pen may not work properly. Dell names the wrong setting as the cause of screens that seem faulty | read from Dell, summarised ([article 000216091](https://dell.com/support/kbdoc/en-cv/000216091/latitude-7230-rugged-extreme-tablet-touchscreen-does-not-function-properly)) |
| The setting is made in a program called eGalaxDr.Touch. Some rugged laptops use another one | read in both articles |
| The Dell Pro Rugged 10 has a screen that is named as suited to water and gloves, and a housing rated IP-66 | read from Dell, summarised ([spec sheet](https://www.delltechnologies.com/asset/en-us/products/laptops-and-2-in-1s/briefs-summaries/dell-pro-rugged-10-tablet-product-brochure-spec-sheet.pdf.external)) |
| That the glass feels charge and not pressure, and that water disturbs it for this reason | from memory. It is how most screens of this kind work |
| 60 contacts, 40 of them by drops, and how many are judged wrongly | illustrative. No figures were found |

**Added up:** in the rain 60 things touch the glass, 20 fingers and 40 drops. With the dry setting 40 are judged wrongly, with the water setting 2 drops and 3 fingers, which is 5. In a dry office the water setting loses 12 of 60, which is one in five.

## The picture

No address of a picture was seen. Use a drawing of a tablet on the bonnet of a car. Do not copy anything.

## The map

A tablet lies flat under a grey sky. **Drops fall on it, and wherever one lands, a small tick appears in a box.** A hand comes in from the right, and under its finger there is the same tick. **Below the glass sits a doorkeeper who can't look up and only feels what is pressing on the ceiling.** In front of them is a dial with three pictures: a bare finger, a glove and a drop. **On the floor beside the doorkeeper is a basket for whatever they have thrown away, and among the drops in it lies a fingerprint.** At the edge of the picture is a window with the next day in it: sun, a desk, the same tablet, and the dial still points to the drop. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `what-is-on-the-glass`. **Ledger:** 60 contacts with the glass: judged rightly, drop taken for a finger, finger missed. The total is 60 on every step.

| Step | What happens | Rightly / drop as finger / finger missed | What the user says |
|---|---|---|---|
| 1 | In a dry hall, with the setting for fingers | 60 / 0 / 0 | nothing |
| 2 | The same setting, and it rains | 20 / 40 / 0 | it types by itself |
| 3 | Somebody sets it to water | 55 / 2 / 3 | much better |
| 4 | Next morning in the dry office, still set to water | 48 / 0 / 12 | the screen is broken |
| 5 | It is set back to fingers | 60 / 0 / 0 | nothing |

Step 4 makes the claim: nothing is broken, and the tablet was left in yesterday's weather. Step 2 is the worse one while it lasts, because boxes are ticked that nobody ticked, and a missed touch is at least noticed by the person who made it. The cost of the right setting in the rain is the three fingers in step 3. And there is one dial and not two: whoever wears gloves in the rain has to decide which of the two matters more.

## Components, builds and tour

- **Categories:** glass, drop, finger, glove, doorkeeper, dial, basket, next day.
- **Builds:** Dry and set to finger. Rain and set to finger. Rain and set to water. Dry and set to water.
- **Signature step:** `still-set-to-yesterdays-rain`
- **Question:** The touch screen of a rugged tablet that was out in the rain yesterday misses every fifth touch today. What does one look at first? A: whether water has got in. B: which touch setting is on. C: whether the battery is low. Answer: B.

## Tests that only this twin has

- The three figures add to 60 on every step.
- The setting never changes by itself, whatever the weather does.
- No drop is taken for a finger on a dry screen.
- In the rain the water setting judges fewer contacts wrongly than the setting for fingers, and in the dry it judges more wrongly.

## Open questions

- How many touches are really missed? Dell gives no figures, and somebody would have to count with a wet tablet.
- Do the newest models, such as the Dell Pro Rugged 10 and 12, still need this program? The first article names Dell Pro Rugged, and no list of models was read.
- Is there a key or a tile that changes the setting, so that nobody has to hunt for the program in the rain? The spec for `DellRuggedControlCenter` would be the place to look.
- What does the glove setting do with drops? Nothing was found.
