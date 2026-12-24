# Check-up content: draft for review

**DRAFT 0.1.0. Not approved.** For the founder and an outside reviewer. You don't need to open the data files.

The levels are our judgment. They are not odds, measurements or an audit.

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
| High | No second sign-in step (Q1); or only some have it, and passwords are shared (Q2) or nobody is trained | You keep bank, card, ID or health details (Q11) |
| Medium | Only some have it; or passwords are shared | Contact details only |
| Low | Everyone has it, and nothing is shared | Never |

*Why:* NIST says passwords alone don't stop most attackers.

**4. A lost phone or laptop exposes customer details**

| | Likely | Harm |
|---|---|---|
| High | A stranger could probably open it (Q10) | Card, ID or health details |
| Medium | Some don't lock | Bank details, or nobody to call |
| Low | All lock | Contact details only |

**5. A past worker or helper still has access**

| | Likely | Harm |
|---|---|---|
| High | Two of: access ends "when we remember" (Q3), you're not certain what helpers can reach (Q13), passwords are shared | Card, ID or health details |
| Medium | One of those | Bank details; most work would stop; or nobody to call |
| Low | None | None of those |

## Special cases

- **"Not sure"** counts as the answer one step better than the worst. For Q3, Q13 and Q15 it counts as the worst, because not knowing is the gap. Results mark it in yellow and say whether finding out could move the level. Five or more adds: "these results are mostly careful guesses".
- **No copy (Q8):** we skip Q9.
- **Card, ID or health details:** we say laws or contracts may apply, that we can't tell which, and who to ask.
- **Size:** changes steps only. Someone working alone gets "turn on payment alerts" instead of "have a second person approve".
- **Kind of business:** unused. What you keep matters more.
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
| **Two Kettles Cafe:** shared passwords, no copy, contact details only | Medium: files, email, invoice. Low: past worker, lost device | Call before paying; second approver; updates; second sign-in step |
| **Harbor Lane Print:** "not sure" to everything | High: invoice, files. Medium: past worker, email, lost device. Marked as guesses | Call before paying; second approver; updates; separate copy |

The design showed Fernhollow's email risk as Medium and past worker as Low. Those levels were samples.

## Proposed question changes

None is applied yet. The count stays at 15.

1. **Q9:** remove "We don't have a copy". Skipping covers it.
2. **Q11:** add "None of these", and tell people to leave out cards that only their payment company handles.
3. **Q2:** add "If more than one is true, pick the one lowest on the list."
4. **Q4:** don't ask people who work alone.
5. **Setup:** drop kind of business and number of devices. Ask only "Just me" or "Two or more".

## Questions for the reviewer

1. Is it right that good habits bring a risk to Low even when the harm would be high?
2. Two Kettles has no second sign-in step and shares passwords, yet email is only Medium because it keeps little data. Should that be High?
3. If everyone has a second sign-in step, is email Low even when nobody is trained?
4. Is "one step better than the worst" fair for "not sure", or should we assume the worst?
5. If some devices don't lock and you hold health details, is Medium enough?
6. Does an untested copy deserve the same harm rating as a partial one?
7. Are these the right five? We left out a break-in at a company you rely on, and losing your website or social media account.
8. Should Q1 also ask about the bank and accounting software?
9. Are the effort and cost labels realistic?
