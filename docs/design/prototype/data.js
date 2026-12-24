/* Sample content for the prototype. The business is made up, every risk
   level is illustrative, and the questions are a draft for the Product Manager. */

const BUSINESS = { name: "Fernhollow Plumbing & Heating", short: "Fernhollow", owner: "Dana Whitlock", email: "dana@fernhollow.example", date: "December 24, 2026" };

const NOT_SURE = "Not sure";

/* a: sample answer used to pre-fill the check-up */
const QUESTIONS = [
  { s: "Email and sign-ins", q: "When people sign in to work email, do they also need a code or a tap on their phone?",
    o: ["Yes, everyone", "Some people do", "No, just a password"], a: "Some people do",
    why: "A stolen password is far less useful to a thief when a second step is needed. This is often free to turn on." },
  { s: "Email and sign-ins", q: "How do people at your business keep track of work passwords?",
    o: ["A password manager app", "The web browser remembers them", "Memory, paper or a spreadsheet", "Several people share the same password"], a: "A password manager app",
    why: "Reused and shared passwords let one leak open many doors." },
  { s: "Email and sign-ins", q: "When someone leaves, how soon do you turn off their access?",
    hint: "Think of email, the scheduling app, accounting software and the bank.",
    o: ["The same day", "Within a week or so", "When we remember", "Nobody has left yet"], a: "When we remember",
    why: "Old accounts are easy to forget, and nobody notices when they are used." },
  { s: "Money and payments", q: "Before a large payment goes out, does a second person check it?",
    hint: "Large means an amount that would hurt to lose.",
    o: ["Yes, always", "Sometimes", "No, one person can send it"], a: "No, one person can send it",
    why: "A second pair of eyes catches most fake invoices before the money leaves." },
  { s: "Money and payments", q: "A supplier emails you new bank details. What happens next?",
    o: ["We call them on a number we already have", "We reply to the email to check", "We update the details and pay", "This never comes up"], a: "We reply to the email to check",
    why: "Thieves often pretend to be a supplier. If they control the email, replying reaches them, not your supplier." },
  { s: "Computers and files", q: "Do your work computers have virus protection that someone checks on?",
    hint: "The protection built into Windows or a Mac counts.",
    o: ["Yes, and someone checks it", "Yes, but nobody checks it", "No"], a: "Yes, and someone checks it",
    why: "Protection can switch itself off or go out of date without anyone noticing." },
  { s: "Computers and files", q: "Do your computers and phones install updates on their own?",
    o: ["Yes, all of them", "Some of them", "No, or people put it off"], a: "Some of them",
    why: "Updates close holes that criminals already know about." },
  { s: "Computers and files", q: "If your files vanished tonight, would you have another copy?",
    hint: "For example, customer records, quotes, schedules and accounts.",
    o: ["Yes, copied on its own to somewhere separate", "Yes, but it is on the same computer or account", "Only some of it", "No"], a: "Yes, but it is on the same computer or account",
    why: "A copy in a separate place is what gets you working again. One in the same place can be lost at the same time." },
  { s: "Computers and files", q: "Have you ever tried getting files back from that copy?",
    o: ["Yes, in the last year", "Yes, but a long time ago", "No, never tried", "We don’t have a copy"], a: NOT_SURE,
    why: "Many people find out that a copy doesn’t work on the day they need it." },
  { s: "Computers and files", q: "If a work phone or laptop was lost, could a stranger open it?",
    o: ["No, they all lock with a PIN, face or fingerprint", "Some of them don’t lock", "Yes, probably"], a: NOT_SURE,
    why: "If a locked device goes missing, you replace it. If an unlocked one does, you may have to tell your customers." },
  { s: "Computers and files", q: "What do you keep about customers and staff?", multi: true,
    hint: "Pick all that apply.",
    o: ["Names, addresses and phone numbers", "Bank account details", "Payment card numbers", "Social Security numbers or other ID", "Health information"], a: ["Names, addresses and phone numbers", "Bank account details"],
    why: "Some details do more harm if they leak, and you may have to tell the people affected." },
  { s: "People and partners", q: "In the last year, has your team been shown how to spot a fake email?",
    o: ["Yes, everyone", "Some people", "No"], a: "No",
    why: "Most trouble starts with a message that looks normal. A short talk helps." },
  { s: "People and partners", q: "Does an outside person or company have access to your computers or software?",
    hint: "For example, an IT helper, a bookkeeper or a web designer.",
    o: ["Yes, and we know what they can reach", "Yes, but we’re not certain what they can reach", "No"], a: NOT_SURE,
    why: "If they have a problem, it can become your problem too." },
  { s: "If something goes wrong", q: "If you couldn’t use any computers for a day, how much work would stop?",
    o: ["Hardly any", "Some of it", "Most of it", "All of it"], a: "Most of it",
    why: "It tells us how hard a computer problem would hit you." },
  { s: "If something goes wrong", q: "If something looked wrong tomorrow, would you know who to call?",
    o: ["Yes, it’s written down", "I have someone in mind", "No"], a: "I have someone in mind",
    why: "Knowing who to call in the first hour can keep a small problem small." },
];

/* Level comes from two parts: how likely it is, and how much harm it would do.
   from: the answers that drove it, as [question number, what the answer means].
   open: a "not sure" answer that could move the level. */
const RISKS = [
  { id: "invoice", name: "You pay a fake invoice", level: "High", likely: "High", harm: "High",
    why: "Nothing would stop a convincing email with new bank details.",
    from: [[4, "One person can send a large payment alone."], [5, "You check new bank details by replying to the email. The reply may go to the thief."], [12, "Your team hasn’t been shown how to spot a fake email."]], open: null },
  { id: "locked", name: "Your files get locked and work stops", level: "High", likely: "Medium", harm: "High",
    why: "Your second copy could be lost along with the first.",
    from: [[8, "Your copy is on the same computer or account as the files."], [7, "Only some devices update themselves."], [14, "Most of your work would stop without computers."]],
    open: [9, "You weren’t sure if you’ve ever tested your copy, so we assumed you haven’t. If you have, this could drop to Medium."] },
  { id: "email", name: "Someone gets into a work email account", level: "Medium", likely: "High", harm: "Medium",
    why: "Some people sign in with only a password.",
    from: [[1, "Only some people use a second step to sign in."], [12, "Your team hasn’t been shown how to spot a fake email."]], open: null },
  { id: "lost", name: "A lost phone or laptop exposes customer details", level: "Medium", likely: "Medium", harm: "Medium",
    why: "Your devices may hold customer addresses and bank details.",
    from: [[11, "You keep names, addresses and bank account details."]],
    open: [10, "You weren’t sure if every device locks, so we assumed some don’t. If they all lock, this drops to Low."] },
  { id: "leaver", name: "A past worker or helper still has access", level: "Low", likely: "Medium", harm: "Low",
    why: "Old accounts may still be open, but you’re a small team and can check quickly.",
    from: [[3, "You turn off access when you remember."]],
    open: [13, "You weren’t sure who outside the business has access. If someone does and you don’t know what they can reach, this could rise to Medium."] },
];

/* In order: biggest drop in risk for the least effort comes first. cost is a rough guide only. */
const STEPS = [
  { id: "call", inPlace: "New bank details are checked by phone before paying", when: "This month", name: "Call before you pay new bank details", cost: "Free", help: "High", effort: "1 hour", who: "You", risk: "fake invoice",
    how: ["Make it a rule: any new or changed bank details get a phone call first.", "Use a number you already had, never the one in the email.", "Have a second person OK large payments."], nist: "AC-5 Separation of Duties" },
  { id: "second", inPlace: "A second sign-in step for everyone", when: "This month", name: "Turn on a second sign-in step for everyone", cost: "Free", help: "High", effort: "3 hours", who: "You", risk: "email break-in, fake invoice",
    how: ["Start with email, then the bank, then accounting software.", "Look for “two-step” or “2-step” in each one’s security settings.", "Do it with each person, so nobody gets locked out."], nist: "IA-2 Identification and Authentication (Organizational Users)" },
  { id: "updates", inPlace: "Automatic updates on every device", when: "This month", name: "Set every device to update itself", cost: "Free", help: "Medium", effort: "2 hours", who: "You", risk: "locked files",
    how: ["Turn on automatic updates on each computer, phone and tablet.", "Plan to replace anything too old to get updates."], nist: "SI-2 Flaw Remediation" },
  { id: "who", inPlace: "A written list of who to call in an emergency", when: "This month", name: "Write down who to call", cost: "Free", help: "Medium", effort: "1 hour", who: "You", risk: "locked files",
    how: ["One page: IT helper, bank fraud line, insurer, lawyer.", "Print it. You may not be able to open a file that day."], nist: "IR-8 Incident Response Plan" },
  { id: "backup", inPlace: "A separate, tested copy of business files", when: "Next three months", name: "Keep a separate copy of your files, and test it", cost: "Medium", help: "High", effort: "Half a day", who: "IT helper", risk: "locked files",
    how: ["Pick a backup service that keeps old versions and has its own sign-in.", "Set it to run every night.", "Get one folder back as a test, then repeat twice a year."], nist: "CP-9 System Backup" },
  { id: "phones", inPlace: "Every phone and laptop locks and can be erased", when: "Next three months", name: "Lock every phone and laptop, and be able to erase them", cost: "Low", help: "Medium", effort: "3 hours", who: "You", risk: "lost device",
    how: ["Turn on a PIN, face or fingerprint lock on every device.", "Set up a tool that can erase a lost device from afar."], nist: "AC-19 Access Control for Mobile Devices" },
  { id: "training", inPlace: "Staff shown how to spot fake emails", when: "Next three months", name: "Show the team how to spot a fake email", cost: "Low", help: "Medium", effort: "30 minutes, twice a year", who: "You", risk: "fake invoice, email break-in",
    how: ["Use a short video or ask your IT helper to run it.", "Agree on one person to ask when a message looks odd."], nist: "AT-2 Literacy Training and Awareness" },
  { id: "accounts", inPlace: "Access is removed when people leave", when: "Next three months", name: "Close old accounts", cost: "Free", help: "Medium", effort: "2 hours", who: "You", risk: "past worker, email break-in",
    how: ["List who can sign in to each work app and remove anyone who has left.", "Change any password they knew.", "Add “turn off access” to your last-day checklist."], nist: "AC-2 Account Management" },
  { id: "review", inPlace: "Setup checked by an IT professional", when: "Within a year", name: "Have an IT professional check your setup", cost: "High", help: "Low", effort: "One day", who: "IT helper", risk: "all of them",
    how: ["Do this after the steps above, so the check finds new problems and not known ones."], nist: "CA-2 Control Assessments" },
];

/* step: the plan step that would finish a partly done item. No step means it is fully in place. */
const IN_PLACE = [
  { t: "Work passwords kept in a password manager", c: "IA-5" },
  { t: "Virus protection on work computers, checked by a person", c: "SI-3" },
  { t: "A second sign-in step for some staff", c: "IA-2", step: "second" },
  { t: "A second copy of business files, kept in the same account", c: "CP-9", step: "backup" },
  { t: "Automatic updates on some devices", c: "SI-2", step: "updates" },
];

const CHATS = [
  { id: "invoice", title: "Why is the fake invoice first?", when: "Today", turns: [
    { q: "Why is the fake invoice at the top of my list? We’ve never had one.",
      a: ["It’s first because one mistake could do a lot of harm, and right now nothing would stop it.",
          "You said one person can send a large payment alone. You also said that when a supplier emails new bank details, you reply to that email to check. If a thief is in your supplier’s email, the thief answers you.",
          "The fix is free: call the supplier on a number you already have, and have a second person OK large payments. It’s the first step in your plan."],
      src: [{ t: "Your check-up, questions 4 and 5", x: "Second person checks large payments: “No, one person can send it.” New bank details: “We reply to the email to check.”" },
            { t: "NIST SP 800-53, AC-5 Separation of Duties (PDF page 63)", x: "“Separation of duties addresses the potential for abuse of authorized privileges and helps to reduce the risk of malevolent activity without collusion.”", p: "In plain words: don’t let one person move money alone." }] } ] },
  { id: "backup", title: "Is online storage a backup?", when: "December 21", turns: [
    { q: "Isn’t our online storage already a backup?",
      a: ["Partly. It protects you if a laptop breaks. But if files get locked or deleted on your computer, the online copy can change too.",
          "A backup needs its own sign-in and should keep older versions. Your plan has a step for this."],
      src: [{ t: "Your check-up, question 8", x: "“Yes, but it is on the same computer or account.”" },
            { t: "NIST SP 800-53, CP-9 System Backup (PDF page 152)", x: "The control asks organizations to back up user-level and system-level information, and to protect the backup.", p: "In plain words: keep copies, and keep them safe." }] } ] },
  { id: "insurer", title: "What will my insurer ask?", when: "December 18", turns: [
    { q: "What will a cyber insurer ask me?",
      a: ["It varies, so ask your agent for the form. Expect questions about second sign-in steps, backups and how you check payments. Your plan covers all three.",
          "I don’t know your insurer’s exact rules, and this report doesn’t replace their form."],
      src: [{ t: "Your action plan, steps 1, 2 and 5", x: "Payment calls, second sign-in step, separate backup." }] } ] },
];
