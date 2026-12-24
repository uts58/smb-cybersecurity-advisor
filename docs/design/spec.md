# Design spec

**Approved by the founder on 2026-12-24.** The check-up questions and the scoring (risk levels and step order) are still drafts. They live in [`content/`](../../content/REVIEW.md), which wins if this page disagrees.

Open `prototype/index.html` by double-clicking it. The dark strip at the top is a prototype control: use "Go to screen" to see every screen and state. The business is made up. Its answers are samples, and its results are what the rules in `content/` give for them. They don't change if you change an answer, except that choosing "Just me" in setup shows the plan for someone who works alone.

## Idea

It should feel like a good home inspection report: plain findings, the reason for each, and what to do next. White sheets with ruled lines, one green for actions, no scare colours. Yellow means one thing in the product: "you weren't sure, so we guessed."

## Flow

Welcome → sign-in (Keycloak) → setup → up to 15 questions → check answers → risks → plan → report. Home always offers the next useful action. Chat ("Ask") sits beside this flow and is never required.

| Screen | Its job |
|---|---|
| Welcome | Say what you get and how long it takes. |
| Sign-in | Keycloak pages with our theme: sign in, create account, second step. The app shows a short hand-off page. |
| Setup | Business name, and "Just me" or "Two or more" people. No revenue or budget. |
| Check-up | One question per page, with why we ask. Each answer saves on "Next". Resume from Home. Skipped questions aren't shown or counted. |
| Risks | Top five as High, Medium or Low, with the answers behind each level, what a "not sure" was counted as, and whether finding out could change the level. |
| Plan | Steps for the highest risks first, then most help, least effort and lowest cost, grouped by when. NIST control inside "How to do it". |
| Report | Choose the reader, preview, download PDF. See "Client report" below. |
| Ask | Answers with sources, and past chats. |
| Settings | Account, the two setup facts, "Use your own AI" under Advanced. |

Questions are in [checkup-questions.md](checkup-questions.md).

## Risk levels

A level combines how likely something is with how much harm it would do. The draft rules are in `content/rules.json`, explained in [REVIEW.md](../../content/REVIEW.md). They combine like this, following NIST SP 800-30, Table I-2:

| | Low harm | Medium harm | High harm |
|---|---|---|---|
| **Likely: High** | Low | Medium | High |
| **Likely: Medium** | Low | Medium | Medium |
| **Likely: Low** | Low | Low | Low |

Fixed rules set levels and step order, not the AI, so the same answers always give the same result. There are no money figures anywhere. "Cost" on a plan step is only free, low, medium or high. The existing calculators are used through chat, with numbers the owner supplies.

## Client report

It must never reveal a gap by accident.

- By default it lists only safeguards fully in place, including finished plan steps. No risks, no planned steps.
- Partly done items are left out, never reworded as complete. The app tells the owner which ones, outside the report.
- The owner can add planned steps. The option says this shows what isn't done yet.
- The report says it isn't a full assessment.
- If nothing is fully in place, show an empty state and link to the plan instead of offering a download.

Insurer and owner versions include partial items, risks and planned steps.

## States

- **Empty:** say what will appear and link to the next question.
- **Loading:** name the steps with "Done / Working on it / Next". Show it only after one second.
- **Error:** what happened, what is safe, one action. Never show raw error text.
- **Could not save:** keep the answer on screen and retry.
- **Long AI answer:** show steps and a Stop button. After Stop, keep the question.
- **Signed out:** say answers are saved, then return to the same page.
- **Own AI:** form, testing, failed (say which field to fix), worked, in use. "Use this AI" appears only after a passing test, and any edit hides it again. A saved key is never sent back to the browser. Going back to the built-in AI deletes the key. If their service fails later, say so; don't switch silently.

## Copy rules

- Aim for eighth-grade reading. Short sentences, "you" and "we".
- Name the event, not the jargon: "your files get locked", not "ransomware".
- Avoid ALE, ROSI, MFA, endpoint and posture. NIST controls come second.
- Never scold or frighten. "Not sure" is a normal answer.
- Buttons say what happens: "Work out my risks".
- Say "judgment", not "score". Never say compliant, certified, secure or guaranteed.
- Every report says it is based on the owner's own answers and is not an audit.

## Accessibility (WCAG 2.2 AA)

- Text contrast 4.5:1; control borders and icons 3:1.
- Levels use a word plus a count of filled blocks, never colour alone.
- On page change, move focus to the `h1` and update the page title.
- Focus ring: 3px, never hidden behind the phone tab bar.
- Buttons, fields and answer rows are at least 44px tall.
- Native radios in a `fieldset`; errors linked and announced.
- Works at 320px wide and with reduced motion.
- Paste and password managers work in every sign-in field.

## Tokens

| Token | Value | Use |
|---|---|---|
| desk / paper | `#EDF1ED` / `#FFFFFF` | page / sheets and fields |
| ink / ink-2 | `#17211C` / `#4A5850` | text / secondary text |
| rule / rule-strong | `#CBD5CE` / `#75837A` | dividers / control borders |
| green / green-dark / green-tint | `#17593F` / `#0F4430` / `#E3EFE8` | actions / hover / selected |
| canary / canary-rule | `#FFF1AE` / `#8A6A00` | "not sure" only |
| red / red-tint | `#9A2A1C` / `#FBEAE7` | errors only, never risk levels |
| focus | `#1A56DB` | focus ring |

**Type:** Public Sans (SIL Open Font License 1.1, bundled, self-hosted). Body 17px/1.55, small 15px, lead 19px, h2 20px, h1 26 to 36px at weight 750.
**Spacing:** 4, 8, 12, 16, 24, 32, 48, 72px. **Corners:** 4px. **Widths:** 672px for forms, 1024px for pages. **Layout changes** at 768px and 960px, where the tab bar becomes a top menu.
Icons and the logo mark are our own simple SVGs. The mark is a placeholder.

## Components

Header, TabBar, Button (primary, quiet, link), Field, Select, AnswerOption (radio, checkbox, not sure), QuestionProgress, Sheet, Notice (plain, error), StatusBox, WorkSteps, LevelBadge, RiskRow, PlanStep, Disclosure, AnswerList, ReportPaper, ChatTurn, SourceList, KeyValueList.

## Defaults chosen, open to change

1. The client report shows only what is fully in place. Planned steps are off until the owner adds them.
2. "Use your own AI" covers chat only. Search keeps the built-in embedding model, because changing it means rebuilding the search index.
3. U.S. English, light theme only.
4. The name stays "Cybersecurity Advisor".
5. One owner per business; no team accounts yet.
