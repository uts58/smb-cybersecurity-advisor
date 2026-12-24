# Check-up content: draft for review

**DRAFT 0.2.0. Not approved.** For the outside reviewer, who may challenge anything here, including the founder's decisions. You don't need to open the data files.

The levels are our judgment. They are not odds, measurements or an audit.

## Founder decisions, 2026-12-24

1. Good habits can bring a risk to Low even when the harm would be high.
2. Email opened by a password alone is High, however little data you keep.
3. "Not sure" is scored as described below.
4. The five question changes are accepted and applied. There are still 15 questions.

## How scoring works

Each of five risks gets two ratings from the answers: how likely it is, and how much harm it would do. The two combine like this:

| | Low harm | Medium harm | High harm |
|---|---|---|---|
| **High likelihood** | Low | Medium | High |
| **Medium likelihood** | Low | Medium | Medium |
| **Low likelihood** | Low | Low | Low |

This follows Table I-2 in NIST SP 800-30. The design draft was stricter in the last column: High for medium likelihood and Medium for low. With that version, a dental office doing everything right could never get below Medium.

Ties go to the more likely risk, then the more harmful, then the order below.

NIST's [small-business guide](https://doi.org/10.6028/NIST.CSWP.50) supports many of the safeguards, though it is written for people who work alone. No NIST source says which answer means High. That part is ours.

## What moves each risk

The first matching line wins. Anything not listed gives the lowest rating shown. "Q" means question.

**1. You pay a fake invoice**

| | Likely | Harm |
|---|---|---|
| High | New bank details are checked by email reply, or not at all (Q5) | One person can send large payments (Q4); or checks are only "sometimes" and there's nobody to call (Q15) |
| Medium | Nobody trained (Q12); or new details "never come up" and not everyone is trained | Everything else |
| Low | You call a known number and at least some are trained; or it never comes up and everyone is trained | Never |

*Why:* a reply may reach the thief. NIST says to use contact details you already trust.

**2. Your files get locked and work stops**

| | Likely | Harm |
|---|---|---|
| High | No virus protection (Q6); updates put off (Q7); or two of: some devices don't update, nobody checks protection, nobody trained | No copy (Q8), unless hardly any work would stop; or most work would stop (Q14) and the copy is partial, in the same place or never tested (Q9); or some would stop, the copy is weak and there's nobody to call |
| Medium | Some devices don't update, or nobody trained | Everything else |
| Low | Neither gap | Hardly any work would stop, and the copy is separate and tested |

*Why:* protection and updates keep trouble out. A tested, separate copy limits the damage.

**3. Someone gets into a work email account**

| | Likely | Harm |
|---|---|---|
| High | No second sign-in step (Q1); or only some have it, and passwords are shared (Q2) or nobody is trained | Always |
| Medium | Only some have it; or passwords are shared | Never |
| Low | Everyone has it, and nothing is shared | Never |

*Why:* someone inside your email can reset your other passwords and send fake invoices in your name, whatever data you keep. NIST says passwords alone don't stop most attackers.

**4. A lost phone or laptop exposes customer details**

| | Likely | Harm |
|---|---|---|
| High | A stranger could probably open it (Q10) | Card, ID or health details (Q11) |
| Medium | Some don't lock | Bank details, or nobody to call |
| Low | All lock | Contact details at most, and someone to call |

**5. A past worker or helper still has access**

| | Likely | Harm |
|---|---|---|
| High | Two of: access ends "when we remember" (Q3), you're not certain what helpers can reach (Q13), passwords are shared | Card, ID or health details |
| Medium | One of those | Bank details; most work would stop; or nobody to call |
| Low | None | None of those |

## Special cases

- **"Not sure"** counts as the answer one step better than the worst. For Q3, Q9, Q13 and Q15 it counts as the worst, because not knowing is the gap. Results mark it in yellow and say whether finding out could move the level. Five or more adds: "these results are mostly careful guesses".
- **No copy (Q8):** we skip Q9.
- **Card, ID or health details:** we say laws or contracts may apply, that we can't tell which, and who to ask.
- **Working alone:** we skip Q4 and assume one person sends payments. The plan suggests bank payment alerts instead of a second approver.
- **Doing well:** when all five are Low, we say nothing is urgent, and small steps go under "Within a year".

## The plan

There are 16 possible steps, shown only when an answer calls for them. Order: highest risk first, then most help, least effort, lowest cost. The first four are for this month and the next five for the next three months. Steps that lower only Low risks wait for "Within a year".

## Do these feel right?

All five businesses are made up.

| Business | Result | First steps |
|---|---|---|
| **Fernhollow Plumbing** (the design's sample) | High: invoice, files, email. Medium: past worker, lost device | Call before paying; second approver; updates; second sign-in step |
| **Marrow Lane Dental:** health records, good habits | All Low, plus the note about rules | Nothing urgent. Four small steps within a year |
| **Juniper Books:** works alone, holds ID numbers, password only | High: invoice, files, email. Low: lost device, past worker | Call before paying; second sign-in step; separate copy; payment alerts |
| **Two Kettles Cafe:** shared passwords, no copy, contact details only | High: email. Medium: files, invoice. Low: past worker, lost device | Second sign-in step; training; password manager; call before paying |
| **Harbor Lane Print:** "not sure" to everything | High: invoice, files. Medium: past worker, email, lost device. Marked as guesses | Call before paying; second approver; updates; separate copy |

The design showed Fernhollow's email risk as Medium and past worker as Low. Those levels were samples.

## Question changes, now applied

1. **Q9:** "We don't have a copy" is gone, because we skip Q9 when there is no copy.
2. **Q11:** added "None of these". The hint says to leave out card numbers that only your card reader or payment company handles.
3. **Q2:** added "If more than one is true, pick the one lowest on the list."
4. **Q4:** not asked when someone works alone.
5. **Setup:** kind of business and number of devices are gone. People is "Just me" or "Two or more".

## Questions for the reviewer

1. If only some people have a second sign-in step, email is Medium, or High when passwords are shared or nobody is trained. Is that right?
2. If everyone has a second sign-in step, is email Low even when nobody is trained?
3. If some devices don't lock and you hold health details, is Medium enough?
4. Does an untested copy deserve the same harm rating as a partial one?
5. Are these the right five? We left out a break-in at a company you rely on, and losing your website or social media account.
6. Should Q1 also ask about the bank and accounting software?
7. Are the effort and cost labels realistic?
8. Would you change any of the founder's decisions above?
