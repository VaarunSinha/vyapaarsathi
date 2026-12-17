# Vyapar Saathi: interface

Built for a 50-year-old shopkeeper on a cheap Android phone, between customers. One screen, one box, one big number.

## Principles

- One text box, large type. No menus, no sign-in, no settings.
- Labels in Hindi first, with English beside them. The box takes any script.
- The answer is the rate in one big number, then the HSN, then where it comes from.
- Every answer shows its source. Unchecked rows say so.
- Never guess: "not sure" and "which one do you mean?" are proper answers.

## Screens and states

| State | What the shopkeeper sees | Actions |
|---|---|---|
| **Empty** | Title "व्यापार साथी", one line of help, the box with an example placeholder, example chips | Tap a chip or type |
| **Searching** | "खोज रहे हैं…" in the answer card | none |
| **Match** | Big rate (5%), HSN, row description, a note if a rule applied, a warning if packaged-only, the citation line | Open the line details, other close lines |
| **Ask price** | HSN and description, a note that the rate depends on the price, a number box | Enter price, then Match |
| **Choice** | "Pakka match nahi mila" with the prompt "Hum andaaza nahi lagate. Neeche ki lines mein aapka saaman ho to chuniye...", and up to 3 lines with their rates (for example toilet soap 5% and other soap 18% for "sabun") | Tap one |
| **Not sure** | "?" and "pakka nahi", then "Abhi jawab nahi mila" and the server's reason, for example "This looks like a service or rent, not goods. This finder covers goods in the GST rate schedule only.", "Cars with petrol or diesel engines are not in this rate schedule. Only electric and fuel cell motor vehicles are listed." or "Please type the item name, for example शहद or chappal." | Try another name |
| **Error** | "Something went wrong. Try again." | Retry |
| **Compare** | Second column: keyword search results or "No results", with read-aloud | `/compare.html` |

## Copy

- Placeholder: "जैसे: पीतल के बर्तन, chappal 800 ki"
- Button: "खोजें"
- Not sure: "पक्का मिलान नहीं मिला।"

## Not in scope

Voice input (no speech model allowed), bill scanning (text-only model), saving a shop's item list, invoice export.
