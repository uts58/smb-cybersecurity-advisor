# Check-up questions

**The questions live in [`content/questions.json`](../../content/questions.json).** That file is the source of truth for their wording, answers, hints and order. [`content/REVIEW.md`](../../content/REVIEW.md) explains in plain words which answers move which risk. Both are drafts.

This page covers only how the questions behave on screen. The prototype keeps its own copy in `prototype/data.js`, so change `content/` first and then that file.

## Setup

Two facts: the business name, and whether "Just me" or "Two or more" people work there. We don't ask for the kind of business, number of devices, revenue or budget.

## On screen

- One question per page, with its section, hint and "Why we ask".
- Every question also has a "Not sure" answer. It is always allowed and never scolded. The results mark it in yellow and say what we assumed.
- Question 11 takes several answers. "None of these" and "Not sure" each clear every other answer, and picking another answer clears them.

## Skipped questions

| Question | Skipped when |
|---|---|
| 4. Second person checks large payments | "Just me" in setup |
| 9. Tried getting files back from the copy | Question 8 is "No" |

A skipped question isn't shown, counted or listed under "Check your answers". The rest are renumbered, so someone who works alone sees "Question 4 of 14" after question 3. If an earlier answer changes and a skipped question is needed again, we ask it before showing results.

## Still to test

Whether the check-up really takes 10 minutes. Try it with a few owners.
