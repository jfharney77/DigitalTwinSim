# PowerEdge cooling for third-party cards: turns the fans up for a card it doesn't know, because it can't ask how warm the card is

- **Twin:** [`DellForeignCardCooling/`](../DellForeignCardCooling/README.md) · **Family:** management · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerEdgeR760Thermal` works out the fans from the heat of parts it knows. The spec for [`DellPowerEdgeSmartFlow`](DellPowerEdgeSmartFlow.md) is about the way of the air. Here neither heat nor air is the reason, but not knowing.

## The idea

Someone puts a card into a server that they bought elsewhere. It works at once. But from this moment the server howls. Nothing is hot, and the card may even have a fan of its own. The reason is that the server doesn't recognise it. With a card from Dell's list it knows how much air it needs, and often it can read its temperature. From a stranger it gets nothing. So it does what a careful host does with a guest who may have an allergy and doesn't say. It assumes the worst and blows. This can be turned off, slot by slot, and then it is quiet. But the server hasn't learned anything by it. It has only stopped worrying. If the card now really gets hot, the server doesn't notice, and the one who turned it off is the only one who could have known.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| On servers of the 13th generation a third-party card sets off a fan response of its own, by what is usual for such cards, so that the air at the cards is no warmer than 55 °C | read from Dell, summarised ([article 000135682](https://www.dell.com/support/kbdoc/en-us/000135682)) |
| It can be turned off with a command. The normal cooling stays | read in the same article |
| On the 14th, the airflow is set for each slot. Automatic is the default and raises it when a foreign card is found | words of Dell's staff in the forum, summarised ([thread](https://www.dell.com/community/Systems-Management/iDRAC9-impossible-to-modify-Fan-Response-for-3rd-Party-PCI-cards/td-p/5975729)) |
| In a T640 with a foreign graphics card all six fans at the slots ran at full speed. After the change they ran at about 12 percent | a customer's words in the same thread |
| Setting an airflow by number needs a licence | a customer's words, summarised ([second thread](https://www.dell.com/community/en/conversations/poweredge-hardware-general/t640-rollback/689b789952a7a02679ab815a)). Which one depends on the version, it says there |
| If a card needs cooler air than 55 °C, the limit can be set to 45 | read from Dell, summarised ([cooling settings](https://www.dell.com/support/kbdoc/en-us/000257346/poweredge-how-to-change-the-fan-speed-offset)), in a copy from 2026-10-12 |
| How the newest servers do it | not read |
| The needs of the two cards in the trace, 25 and 60 | illustrative |

**Added up:** Of 100 percent of fan speed, 12 were enough in the customer's server as long as the card had little to do. So 88 were blown on suspicion. By the usual rule for fans, eight times the speed takes some five hundred times the power, and even if that is only roughly true, nearly all the noise was for nothing.

## The picture

No address of a picture was seen. Use a drawing of the slots from the side. Do not copy anything.

## The map

Four cards stand side by side in a server, and in front of them are the fans. **Three cards wear a small name tag with a number for the air they need. The fourth has none, and over it hovers a question mark.** From the first three a fine thread leads to a thermometer. **From the fourth no thread leads anywhere.** Behind the fans stands a control with a bar in two colours. **The lower part is what somebody has asked for, and the upper, much taller part is blown on suspicion.** At the edge there is a small switch for each slot. If it is turned, the upper part vanishes and the question mark stays. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `stranger`. **Ledger:** 100 percent of fan speed at the slots: asked for, blown on suspicion, not blown. The total is 100 on every step.

| Step | What happens | Asked for / on suspicion / not blown | What the card really needs |
|---|---|---|---|
| 1 | No card in the slot | 12 / 0 / 88 | nothing |
| 2 | A card from Dell's list | 25 / 0 / 75 | 25 |
| 3 | A foreign card in its place, idle | 12 / 88 / 0 | 12 |
| 4 | The slot is set by hand | 12 / 0 / 88 | 12 |
| 5 | The foreign card is given work | 12 / 0 / 88 | 60 |

Step 3 makes the claim: nothing is warm, and everything howls. Step 5 is why it did so. The figures are the same as in step 4, and only the last column has changed, the one that the server can't see.

## Components, builds and tour

- **Categories:** slots, cards from the list, foreign cards, fans, thermometers, setting for each slot, limit for the air, licence.
- **Builds:** A foreign network card that never gets warm. A graphics card with a fan of its own. A card without a fan that relies wholly on the server.
- **Signature step:** `loud-because-unsure`
- **Question:** A foreign card is put in, and the fans run at full speed. What has the server measured? A: that the card is hot. B: nothing, and that is why. C: that a fan has failed. Answer: B.

## Tests that only this twin has

- The three figures add to 100 on every step.
- With only known cards the middle figure is zero.
- Turning the response off never lowers what a known part asks for.
- A foreign card's real need never appears among the server's figures.

## Open questions

- What do the 16th and 17th generations do? The facts are from the 13th and 14th, and the twin should say so on its first page.
- Is there a way for a foreign card to report its temperature? Some can be read by a common standard, and then the question mark would go.
- Does Dell still give support if the response is off? It was asked in the forum and not answered.
