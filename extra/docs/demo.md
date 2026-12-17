# Vyapar Saathi: demo story

## The villain

The GST portal's own **Search HSN** tool. Its description search accepts only the characters **0-9 and A-Z**, needs 3 to 40 characters, and shows at most 5 suggestions, matched against trade descriptions from e-invoices. Its results are "not legally binding" (GSTN advisory on HSN search, read from the copy hosted at comtax.up.nic.in). So a shopkeeper who thinks "पीतल के बर्तन" or "chappal" or "தேன்" gets nothing, in the country's own tax tool.

Every invoice needs an HSN code (4 digits up to ₹5 crore turnover, 6 above, Notification 78/2020). After the September 2025 rate change (Notification 9/2025, in force Sep 22 2025), most shopkeepers had to re-check their items.

## The current flow (what a small shopkeeper does today)

1. Writes the bill and needs the HSN and rate for an item, say brass utensils (पीतल के बर्तन) before Diwali.
2. Opens the portal's Search HSN, types "pital" or "बर्तन". Gets nothing useful: it only reads A to Z, and "pital" is not a word in any tariff line.
3. Searches Google, lands on a blog table that may be from before the rate change.
4. WhatsApps the CA or their munim, waits hours.
5. Guesses, or copies last year's rate.

The cost of a wrong guess (ClearTax summary, to be checked against the CGST Act):
- Rate too low: pay the shortfall plus 18% interest a year.
- Wrong HSN: penalty up to ₹25,000 under Section 125, plus the same under SGST.
- Rate too high and kept: pay the excess or ₹10,000, whichever is higher.

## The new flow

1. Types the item the way they say it, in their language: "पीतल के बर्तन".
2. Sees **5%**, the HSN, the schedule line it comes from, and the S. No. in the notification.
3. If the rate depends on price ("chappal"), the app asks for the price and answers.
4. If nothing in the schedule fits ("ghar ka kiraya", house rent, a service), it says so plainly instead of guessing.

## The aha moment (split screen)

Left: keyword search over the same schedule, representing today's tool. Right: Vyapar Saathi.

1. Type **पीतल के बर्तन**. Left: *No results*. Right: 5%, HSN 7418, "Table, kitchen or other household articles of copper; Utensils", Schedule I, S. No. 417. (Brass is a copper alloy. We dropped brass diyas from the demo: the notification does not settle their heading, it could be 8306, 7418 or 9405.)
2. Type **chappal 800 ki** → 5%. Then **joote 3000 wale** → 18%. Same model, the rule flips the rate on price. The ₹2,500 per pair line is in the notification itself: Schedule I S. No. 392 (up to ₹2,500, 5%) and Schedule II S. No. 202 to 206 (above, 18%).
3. Type **தேன்** (honey, in Tamil). Right: the honey line from Schedule I, with its S. No.
4. Type **ghar ka kiraya** (house rent, a service). Right: "not sure", with the reason "This looks like a service or rent, not goods." It knows what it doesn't know. (Don't use gold jewellery here: it is in Schedule IV at 3%, so once that schedule is in, it has a real answer.)
5. Type **sabun**. Right: "Pakka match nahi mila" and a choice, with toilet soap 5% and other soap 18% to pick from.

The line for the judges: "One embedding model, the official schedule and 200 lines of rules. No LLM, nothing made up, every answer points to its line in the notification."

## 30-second script

> 0 to 5s: "Every bill in India needs an HSN code and a GST rate. The government's own search only understands A to Z."
> 5 to 12s: (types पीतल के बर्तन) "A shopkeeper in Moradabad gets nothing there. Vyapar Saathi finds the line: 5%, with the notification it comes from."
> 12 to 20s: (chappal 800 ki, then joote 3000 wale) "Rates now depend on price. It reads the price and applies the rule: 5% here, 18% there."
> 20 to 26s: (தேன், then ghar ka kiraya) "Tamil works too. And when nothing fits, it says so instead of guessing."
> 26 to 30s: "One Param 2 embedding call per search, plain code after it, and every answer cites its source."

Record it with the query vectors cached (see architecture.md) so it never depends on the live API.
