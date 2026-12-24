/* Prototype behaviour only: hash routes, sample state, no network, nothing stored. */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

const state = {
  answers: QUESTIONS.map((q, i) => (i < 6 ? q.a : null)), solo: false,
  done: new Set(), audience: "client", planned: false,
  ai: "default", timer: null, chat: [], fromReview: false,
};
const fillSample = () => { state.answers = QUESTIONS.map(q => q.a); };
/* Skipped questions aren't shown or counted, so the numbers an owner sees have no gaps.
   Addresses keep the full numbering: #/checkup/5 is always the bank details question. */
const isAsked = n => !QUESTIONS[n - 1].skip?.(state);
const asked = () => QUESTIONS.map((q, i) => i + 1).filter(isAsked);
const shown = n => asked().indexOf(n) + 1;
const total = () => asked().length;
const firstOpen = () => asked().find(n => state.answers[n - 1] === null);
const planSteps = () => Object.entries(PLAN[state.solo ? "solo" : "team"]).flatMap(([when, ids]) => ids.map(id => ({ ...STEPS.find(s => s.id === id), when })));
const later = (fn, ms) => { state.timer = setTimeout(fn, ms); };

/* ---------- shared pieces ---------- */
const icon = {
  home: '<path d="M4 11 12 4l8 7v9h-5v-6H9v6H4z"/>',
  risks: '<path d="M4 6h16M4 12h11M4 18h6"/>',
  plan: '<path d="m4 6 1.5 1.5L8 5M4 12l1.5 1.5L8 11M4 18l1.5 1.5L8 17M12 6h8M12 12h8M12 18h8"/>',
  report: '<path d="M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6"/>',
  ask: '<path d="M4 5h16v11H11l-4 4v-4H4z"/>',
};
const svg = n => `<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true">${icon[n]}</svg>`;
const mark = `<svg class="mark" viewBox="0 0 28 28" width="28" height="28" aria-hidden="true"><path d="M3 2h17l5 5v19H3z" fill="#17593F"/><path d="M20 2v5h5z" fill="#FFF1AE"/><path d="m8 15 4 4 8-8" fill="none" stroke="#fff" stroke-width="3"/></svg>`;
const brand = href => `<a class="brand" href="${href}">${mark}<span>Cybersecurity Advisor</span></a>`;
const steps = list => `<ol class="work">${list.map(([t, s]) => `<li class="${s}"><span class="dot" aria-hidden="true"></span>${t}<span class="state">${{ done: "Done", now: "Working on it", next: "Next" }[s]}</span></li>`).join("")}</ol>`;
const notice = (kind, title, body, actions = "") => `<div class="notice ${kind}" ${kind === "bad" ? 'role="alert"' : ""}><h2>${title}</h2><p>${body}</p>${actions ? `<div class="actions">${actions}</div>` : ""}</div>`;

/* ---------- screens ---------- */
const N = { Low: 1, Medium: 2, High: 3 };
/* The word carries the meaning. The blocks repeat it by count, never by colour alone. */
const level = l => `<span class="level l${N[l]}"><span class="blocks" aria-hidden="true"><i></i><i></i><i></i></span><b>${l}</b></span>`;
const miniRow = r => `<li><span>${r.name}</span>${level(r.level)}</li>`;

const welcome = () => `
<div class="wrap hero">
  <div>
    <h1>Find your biggest cyber risks, and what to fix first</h1>
    <p class="lead">Answer 15 plain questions about your business. You get a ranked list of risks, a plan in the right order, and a report you can share.</p>
    <div class="actions"><a class="btn" href="#/signin/start">Start the check-up</a><a class="btn quiet" href="#/signin">Sign in</a></div>
    <p class="note">Takes about 10 minutes. You don’t need to be technical, and “not sure” is a fine answer.</p>
  </div>
  <aside class="sheet mini" aria-labelledby="mini-h">
    <h2 id="mini-h">What you’ll get</h2>
    <p class="muted">Sample results for a 12-person plumbing company</p>
    <ol>${RISKS.slice(0, 3).map(miniRow).join("")}</ol>
  </aside>
</div>
<div class="wrap band">
  <h2>How it works</h2>
  <ol class="three">
    <li><h3>Answer 15 questions</h3><p>They’re about everyday things: email, payments, phones, backups. Stop any time and pick up later.</p></li>
    <li><h3>See what matters most</h3><p>Each risk is marked high, medium or low, with the answers that put it there.</p></li>
    <li><h3>Work through your plan</h3><p>The steps that help most for the least effort come first. Many of them are free.</p></li>
  </ol>
  <h2>What this is not</h2>
  <p>It’s guidance, not a guarantee. It doesn’t scan your computers, and it doesn’t certify that you meet a law or standard. The advice is based on free guidance from NIST, the U.S. government’s standards agency.</p>
</div>`;

const authPage = inner => `<div class="auth"><div class="auth-brand">${brand("#/welcome")}</div><div class="sheet auth-box">${inner}</div><p class="muted center">Prototype note: Keycloak serves this page with our theme.</p></div>`;
const pw = `<div class="field"><label for="pw">Password</label><div class="with-btn"><input id="pw" type="password" autocomplete="current-password" required><button type="button" class="btn quiet" data-act="showpw" aria-pressed="false">Show<span class="vh"> password</span></button></div></div>`;
const signin = err => authPage(`
  <h1>Sign in</h1>
  ${err === "error" ? '<p class="err box" role="alert">That email and password don’t match. Check both and try again, or reset your password.</p>' : ""}
  ${err === "expired" ? '<p class="info box" role="status">You were signed out because you’d been away for a while. Your answers are saved.</p>' : ""}
  <form data-go="#/signin/code">
    <div class="field"><label for="em">Email</label><input id="em" type="email" autocomplete="username" value="${BUSINESS.email}" required></div>
    ${pw}
    <button class="btn wide" type="submit">Sign in</button>
  </form>
  <p><a href="#/signin">Forgot your password?</a></p>
  <p>New here? <a href="#/signin/create">Create an account</a></p>`);
const create = () => authPage(`
  <h1>Create an account</h1>
  <p>So your answers are saved and only you can see them.</p>
  <form data-go="#/setup">
    <div class="field"><label for="nm">Your name</label><input id="nm" autocomplete="name" value="${BUSINESS.owner}" required></div>
    <div class="field"><label for="em">Work email</label><input id="em" type="email" autocomplete="username" value="${BUSINESS.email}" required></div>
    ${pw.replace("current-password", "new-password").replace("</label>", '</label><p class="hint" id="pwh">At least 12 characters. A few random words work well.</p>').replace('type="password"', 'type="password" aria-describedby="pwh"')}
    <button class="btn wide" type="submit">Create account</button>
  </form>
  <p>Have an account? <a href="#/signin">Sign in</a></p>`);
const code = () => authPage(`
  <h1>Enter your code</h1>
  <p>Open your authenticator app and type the 6-digit code for Cybersecurity Advisor.</p>
  <form data-go="#/home">
    <div class="field"><label for="otp">6-digit code</label><input id="otp" class="short" inputmode="numeric" autocomplete="one-time-code" maxlength="6" required></div>
    <button class="btn wide" type="submit">Continue</button>
  </form>
  <p><a href="#/signin">Use a recovery code instead</a></p>`);
const handoff = () => `<div class="auth"><div class="sheet auth-box"><h1>Taking you to secure sign-in</h1><p role="status">This should only take a moment.</p><p><a href="#/signin/create">Continue if nothing happens</a></p></div></div>`;

const people = () => (state.solo ? "Just me" : "Two or more");
const setup = () => `
<div class="wrap narrow">
  <h1>Tell us about your business</h1>
  <p class="lead">Two quick facts, so the advice fits a business like yours.</p>
  <form class="sheet pad" data-go="#/checkup/1">
    <div class="field"><label for="bn">Business name</label><p class="hint" id="bnh">This goes on your report.</p><input id="bn" aria-describedby="bnh" autocomplete="organization" value="${esc(BUSINESS.name)}" required></div>
    <fieldset><legend>How many people work at the business?</legend>${["Just me", "Two or more"].map(o => `<label class="opt"><input type="radio" name="people" value="${o}" ${o === people() ? "checked" : ""}><span>${o}</span></label>`).join("")}</fieldset>
    <button class="btn" type="submit">Save and start the questions</button>
  </form>
</div>`;

const nextQ = () => firstOpen() || 1;
const carryOn = () => `<a class="btn" href="#/checkup/${nextQ()}">Carry on</a>`;
const answered = () => asked().filter(n => state.answers[n - 1] !== null).length;
const pips = cur => `<div class="pips" aria-hidden="true">${asked().map((n, k, all) => `<i class="${n === cur ? "cur" : state.answers[n - 1] !== null ? "on" : ""}${k && QUESTIONS[n - 1].s !== QUESTIONS[all[k - 1] - 1].s ? " gap" : ""}"></i>`).join("")}</div>`;

const home = kind => {
  if (kind === "new") return `<div class="wrap narrow"><h1>Welcome, Dana</h1>${notice("plain", "Start with the check-up", `Your risks, plan and report all come from it. It’s ${total()} questions and takes about 10 minutes.`, '<a class="btn" href="#/setup">Start the check-up</a>')}</div>`;
  if (kind === "done") return `<div class="wrap narrow"><h1>Welcome back, Dana</h1>
    ${notice("plain", "Your next step: call before you pay new bank details", "It’s free, takes about an hour, and helps with your biggest risk.", '<a class="btn" href="#/plan">Open your plan</a>')}
    <div class="sheet"><ul class="links">
      <li><a href="#/results">Your top 5 risks</a><span>From the check-up on ${BUSINESS.date}</span></li>
      <li><a href="#/checkup/9">Firm up 3 “not sure” answers</a><span>One of them could lower a risk</span></li>
      <li><a href="#/checkup/review">Change your answers</a><span>We suggest a fresh look every 6 months</span></li>
    </ul></div></div>`;
  const next = firstOpen();
  if (!next) return home("done");
  return `<div class="wrap narrow"><h1>Welcome back, Dana</h1>
    <div class="notice plain"><h2>Pick up at question ${shown(next)}</h2><p>You’ve answered ${answered()} of ${total()}. About ${Math.max(1, Math.round((total() - answered()) * .6))} minutes left. Everything so far is saved.</p>${pips(next)}<div class="actions"><a class="btn" href="#/checkup/${next}">Carry on</a><a class="btn quiet" href="#/checkup/review">See my answers</a></div></div>
    <p>Your risks, plan and report will be ready when you finish. Until then, you can <a href="#/chat">ask a question</a>.</p></div>`;
};

const checkup = (n, err) => {
  const all = asked(), i = n - 1, q = QUESTIONS[i], v = state.answers[i], back = all[all.indexOf(n) - 1], type = q.multi ? "checkbox" : "radio";
  const isOn = o => (Array.isArray(v) ? v.includes(o) : v === o);
  const opt = (o, k) => `<label class="opt${o === NOT_SURE ? " unsure" : ""}"><input type="${type}" name="a" value="${esc(o)}" ${isOn(o) ? "checked" : ""}><span>${esc(o)}${o === NOT_SURE ? "<small>That’s fine. We’ll use a careful guess and mark it.</small>" : ""}</span></label>`;
  return `<div class="wrap ask-grid">
  <div class="progress"><p><strong>Question ${shown(n)} of ${total()}</strong> <span class="muted">${q.s}</span></p>${pips(n)}</div>
  <form id="qform" data-n="${n}" novalidate>
    ${err === "offline" ? '<p class="err box" role="alert">We couldn’t save that answer. Check your internet connection. Your answer is still here, and we’ll keep trying.</p>' : ""}
    <fieldset ${q.hint ? 'aria-describedby="qh"' : ""}><legend><h1>${q.q}</h1></legend>
      ${q.hint ? `<p class="hint" id="qh">${q.hint}</p>` : ""}
      <p class="err" id="qerr" role="alert"></p>
      ${[...q.o, NOT_SURE].map(opt).join("")}
    </fieldset>
    <div class="actions spread"><button class="btn" type="submit">${state.fromReview ? "Save answer" : n === 15 ? "Check my answers" : "Next"}</button>
    ${back && !state.fromReview ? `<a class="btn quiet" href="#/checkup/${back}">Back</a>` : ""}
    <button class="link" type="button" data-act="savelater">Save and finish later</button></div>
  </form>
  <aside class="why"><h2>Why we ask</h2><p>${q.why}</p></aside></div>`;
};
const saved = () => `<div class="wrap narrow"><h1>Your answers are saved</h1><p class="lead">Come back any time. Sign in on any device and we’ll take you to the next question.</p><div class="actions"><a class="btn" href="#/home">Go to home</a><a class="btn quiet" href="#/welcome">Sign out</a></div></div>`;
const review = () => {
  const missing = firstOpen();
  const row = n => {
    const q = QUESTIONS[n - 1], a = state.answers[n - 1];
    return `<div><dt>${shown(n)}. ${q.q}</dt><dd>${a === null ? '<span class="muted">Not answered yet</span>' : [].concat(a).includes(NOT_SURE) ? "<mark>Not sure</mark>" : esc([].concat(a).join("; "))}</dd><dd class="chg"><a href="#/checkup/${n}" data-act="fromreview">${a === null ? "Answer" : "Change"}<span class="vh"> question ${shown(n)}</span></a></dd></div>`;
  };
  return `<div class="wrap"><h1>Check your answers</h1>
  <p class="lead">Change anything that looks wrong. “Not sure” is marked in yellow. You can come back to those later.</p>
  <div class="sheet answers">${[...new Set(QUESTIONS.map(q => q.s))].map(s => `<h2>${s}</h2><dl>${asked().filter(n => QUESTIONS[n - 1].s === s).map(row).join("")}</dl>`).join("")}</div>
  <div class="actions">${!missing ? '<a class="btn" href="#/results/working">Work out my risks</a>' : `<a class="btn" href="#/checkup/${missing}">Go to question ${shown(missing)}</a>`}</div></div>`;
};

/* Results: laid out like an inspection sheet, highest level first. */
const askLink = (n, verb) => (isAsked(n) ? `<a href="#/checkup/${n}" data-act="fromreview">${verb} question ${shown(n)}</a>` : "");
const riskRow = (r, i) => `<li class="risk">
  <span class="num" aria-hidden="true">${i + 1}</span>
  <div class="what"><h2>${r.name}</h2><p>${r.why}</p></div>
  <div class="lv">${level(r.level)}</div>
  ${r.open ? `<p class="open"><mark>${r.open[1]}</mark> ${askLink(r.open[0], "Answer")}</p>` : ""}
  <details><summary>Why it’s ${r.level.toLowerCase()}<span class="vh">: ${r.name}</span></summary>
    <h3>Answers behind this</h3>
    <ul class="from">${r.from.map(([n, t]) => `<li>${t} ${askLink(n, "Change")}</li>`).join("")}</ul>
    <dl class="kv"><div><dt>How likely it is</dt><dd>${r.likely}</dd></div><div><dt>How much harm it would do</dt><dd>${r.harm}</dd></div></dl>
  </details></li>`;
const results = kind => {
  if (kind === "working") return `<div class="wrap narrow"><h1>Working out your risks</h1><div role="status"><p class="lead">This usually takes less than a minute.</p>${steps([["Reading your answers", "done"], ["Ranking your risks", "now"], ["Finding NIST guidance", "next"], ["Building your plan", "next"]])}</div><p>You can close this page. We’ll keep going, and your results will be on the home page.</p><p><a href="#/results">Skip the wait (prototype only)</a></p></div>`;
  if (kind === "error") return `<div class="wrap narrow"><h1>Your risks</h1>${notice("bad", "We couldn’t finish your results", "Something went wrong on our side. Your answers are safe, and you don’t need to enter them again.", '<a class="btn" href="#/results/working">Try again</a><a class="btn quiet" href="#/checkup/review">See my answers</a>')}</div>`;
  if (kind === "empty") return `<div class="wrap narrow"><h1>Your risks</h1>${notice("plain", "Nothing to show yet", `Your risks appear here after you finish the check-up. Questions left: ${total() - answered()}.`, carryOn())}</div>`;
  return `<div class="wrap">
  <h1>Your biggest risk is paying a fake invoice</h1>
  <p class="lead">Here are your top five, most serious first. A simple phone call rule takes care of much of the first one.</p>
  <section class="sheet findings" aria-labelledby="find-h">
    <header><p class="stamp" id="find-h">What we found</p><p>${esc(BUSINESS.name)}<br><span class="muted">${BUSINESS.date}, sample results</span></p></header>
    <p class="key">The level combines how likely something is with how much harm it would do. It’s our best judgment from your answers, not a measurement. <mark>Yellow</mark> means you weren’t sure, so we made a careful guess.</p>
    <ol class="risks">${RISKS.map(riskRow).join("")}</ol>
  </section>
  <div class="actions"><a class="btn" href="#/plan">See what to do about it</a><a class="btn quiet" href="#/chat">Ask about these results</a></div>
  </div>`;
};

/* Plan */
const stepRow = s => `<li class="step${state.done.has(s.id) ? " is-done" : ""}">
  <input type="checkbox" id="d-${s.id}" data-step="${s.id}" ${state.done.has(s.id) ? "checked" : ""}>
  <div class="what"><h3><label for="d-${s.id}"><span class="vh">Mark done: </span>${s.name}</label></h3>
  <p class="muted">Helps with: ${s.risk}</p>
  <details><summary>How to do it<span class="vh">: ${s.name}</span></summary><ol>${s.how.map(h => `<li>${h}</li>`).join("")}</ol><p class="muted">Related NIST ${s.nist.length > 1 ? "controls" : "control"}: ${s.nist.map(([id, t]) => `${id} ${t}`).join("; ")} (SP 800-53)</p><p><a href="#/chat/new">Ask a question about this step</a></p></details></div>
  <dl class="facts"><div><dt>Lowers risk</dt><dd>${{ High: "A lot", Medium: "Some", Low: "A little" }[s.help]}</dd></div><div><dt>Effort</dt><dd>${s.effort}</dd></div><div><dt>Who</dt><dd>${s.who}</dd></div><div><dt>Cost</dt><dd>${s.cost}</dd></div></dl></li>`;
const doneText = () => { const all = planSteps(); return `${all.filter(s => state.done.has(s.id)).length} of ${all.length} steps done`; };
const plan = kind => kind === "empty" ? `<div class="wrap narrow"><h1>Your plan</h1>${notice("plain", "Your plan starts with the check-up", "Finish the questions and we’ll list what to do first, how long it takes and who can do it.", carryOn())}</div>` : `
<div class="wrap"><h1>Your plan, starting with the quick wins</h1>
  <p class="lead">Steps for your highest risks come first, then the ones that help most for the least effort. Tick each one off as you finish it.</p>
  <p id="count" role="status"><strong>${doneText()}</strong></p>
  ${Object.keys(PLAN.team).map(w => `<section class="when"><h2>${w}</h2><ol class="sheet steps">${planSteps().filter(s => s.when === w).map(stepRow).join("")}</ol></section>`).join("")}
  <p class="note">Cost is a rough guide: free, low, medium or high next to the other steps. Get a quote before you buy anything.</p>
  <div class="actions"><a class="btn" href="#/report">Make a report to share</a></div></div>`;

const AUD = { client: ["A client or partner", "Shows only what’s fully in place. Leaves out your risks and gaps."], insurer: ["An insurer", "Adds your main risks. Your insurer will still have their own form."], me: ["Just for me", "Everything, including what you weren’t sure about."] };
/* The client version must never reveal a gap by accident: full items and finished steps only. */
const paper = () => {
  const all = planSteps(), aud = state.audience, client = aud === "client", isDone = id => state.done.has(id);
  const tr = (a, b, c) => `<tr><th scope="row">${a}</th>${b ? `<td>${b}</td>` : ""}<td>${c}</td></tr>`;
  const table = (title, heads, rows) => `<h3>${title}</h3><div class="scroll" tabindex="0" role="region" aria-label="${title}"><table><thead><tr>${heads.map(h => `<th scope="col">${h}</th>`).join("")}</tr></thead><tbody>${rows}</tbody></table></div>`;
  const ids = c => c.split(", ").map(id => `<span class="id">${id}</span>`).join(", ");
  const ctl = s => s.nist.map(([id]) => id).join(", ");
  const partial = IN_PLACE.filter(x => x.step && !isDone(x.step));
  const full = [...IN_PLACE.filter(x => !x.step).map(x => [x.t, x.c]), ...all.filter(s => isDone(s.id)).map(s => [s.inPlace, ctl(s)])];
  const inPlace = client ? full : IN_PLACE.map(x => [x.t, x.c]);
  const planned = client ? all.filter(s => !isDone(s.id)) : all;
  const showPlanned = !client || (state.planned && planned.length);
  $("#paper").innerHTML = `<header><h2>Security summary</h2><p><strong>${esc(BUSINESS.name)}</strong><br>${BUSINESS.date}</p></header>
  <p class="sample">Sample report</p>
  <p>The owner of ${BUSINESS.short} answered a ${total()}-question security check-up on ${BUSINESS.date}. ${client ? `This page lists safeguards that are fully in place${showPlanned ? ", and steps that are planned but not done yet" : ""}. It isn’t a full assessment of the business’s security.` : "This page sums up what’s in place and what’s planned."}</p>
  ${table("In place now", ["Safeguard", "Related NIST control"], inPlace.map(([t, c]) => tr(t, "", ids(c))).join(""))}
  ${client ? "" : table("Main risks", ["Risk", "Level"], RISKS.map(r => tr(r.name, "", r.level)).join(""))}
  ${aud === "me" ? `<h3>Still to find out</h3><ul>${RISKS.filter(r => r.open).map(r => `<li>${QUESTIONS[r.open[0] - 1].q}</li>`).join("")}</ul>` : ""}
  ${showPlanned ? table(client ? "Planned, not done yet" : "Planned", ["Step", "When", "Related NIST control"], planned.map(s => tr(s.name, isDone(s.id) ? "Done" : s.when, ids(ctl(s)))).join("")) : ""}
  <p class="fine">Based on the owner’s own answers. Nobody has checked them independently. This is not a certificate, an audit or proof of compliance. ${client ? "" : "Risk levels are a judgment based on those answers. "}Control names refer to NIST SP 800-53 Rev. 5. NIST has not reviewed or endorsed this report.</p>`;
  $("#clientbox").hidden = !client;
  $("#leftout").innerHTML = partial.length ? `<p><strong>Left out of this version: ${partial.length} partly done ${partial.length === 1 ? "item" : "items"}.</strong> They would show your client where the gaps are.</p><ul>${partial.map(x => `<li>${x.t}</li>`).join("")}</ul><p>Finish the matching steps in <a href="#/plan">your plan</a> and they’ll be added.</p>` : "<p>Nothing was left out as partly done.</p>";
};
const report = kind => kind === "error" ? `<div class="wrap narrow"><h1>Your report</h1>${notice("bad", "The PDF couldn’t be made", "Your plan and answers are fine. Try again in a minute.", '<a class="btn" href="#/report">Try again</a>')}</div>` : kind === "empty" ? `<div class="wrap narrow"><h1>Your report</h1>${notice("plain", "Your report starts with the check-up", "Once you finish, you can choose who it’s for and download it as a PDF.", carryOn())}</div>` : `
<div class="wrap report"><div class="controls"><h1>Share a report</h1>
  <fieldset><legend>Who is it for?</legend>${Object.entries(AUD).map(([k, [t, d]]) => `<label class="opt"><input type="radio" name="aud" value="${k}" ${state.audience === k ? "checked" : ""}><span>${t}<small>${d}</small></span></label>`).join("")}</fieldset>
  <div id="clientbox"><label class="opt"><input type="checkbox" id="planned" ${state.planned ? "checked" : ""}><span>Add my planned steps<small>This shows your client what isn’t done yet.</small></span></label>
  <div class="box info" id="leftout"></div></div>
  <button class="btn" type="button" data-act="pdf">Download PDF</button><p id="pdfmsg" role="status"></p>
  <p class="note">Read it through before you send it. It describes how your business is protected.</p></div>
  <section class="paper sheet" id="paper" aria-label="Report preview"></section></div>`;

/* Chat */
const source = s => `<li><details><summary>${s.t.replace(/{(\d+)}/, (_, n) => shown(+n))}</summary><p>${s.x}</p>${s.p ? `<p>${s.p}</p>` : ""}</details></li>`;
const turn = t => `<div class="you"><h2 class="vh">You asked</h2><p>${esc(t.q)}</p></div><div class="reply"><h2 class="vh">Answer</h2>${t.a.map(p => `<p>${p}</p>`).join("")}${t.src ? `<h3>Where this comes from</h3><ul class="src">${t.src.map(source).join("")}</ul>` : ""}</div>`;
const working = `<div class="reply" id="wait"><div role="status"><p><strong>Working on your answer</strong></p>${steps([["Looking at your check-up", "done"], ["Finding NIST guidance", "now"], ["Writing the answer", "next"]])}<p class="muted">Longer questions can take up to a minute.</p></div><button class="btn quiet" type="button" data-act="stop">Stop</button></div>`;
const chat = kind => {
  const chats = CHATS.filter(x => !(x.teamOnly && state.solo));
  const c = chats.find(x => x.id === kind) || (["new", "working", "error"].includes(kind) ? null : chats[0]);
  const past = `<h2>Past chats</h2><ul>${chats.map(x => `<li><a href="#/chat/${x.id}" ${c === x ? 'aria-current="page"' : ""}>${x.title}<small>${x.when}</small></a></li>`).join("")}</ul>`;
  let body = c ? c.turns.map(turn).join("") : "";
  if (kind === "new") body = `<div class="empty"><p>Ask in your own words. I can see your check-up answers and your plan. I can also do the math if you give me the numbers, for example to see if a tool is worth its price.</p><ul class="suggest">${["What should I do first this week?", "How do I choose a backup service?", "What do I say to my team about fake emails?"].map(q => `<li><button type="button" class="btn quiet" data-ask="${q}">${q}</button></li>`).join("")}</ul></div>`;
  if (kind === "working") body = `<div class="you"><p>Can you compare two backup services for a business like mine?</p></div>${working}`;
  if (kind === "error") body = `<div class="you"><p>Can you compare two backup services for a business like mine?</p></div><div class="reply">${notice("bad", "I couldn’t finish that answer", "The AI service didn’t respond in time. Your question is saved.", '<a class="btn" href="#/chat/working">Try again</a>')}</div>`;
  return `<div class="wrap chat"><aside class="past"><a class="btn quiet" href="#/chat/new">New chat</a><div class="wide-only">${past}</div><details class="phone-only"><summary>Past chats</summary>${past.replace("<h2>Past chats</h2>", "")}</details></aside>
  <div class="talk"><h1>${c ? c.title : kind === "new" ? "Ask a question" : "Comparing backup services"}</h1><div id="log">${body}</div>
  <form id="ask"><label for="msg">Your question</label><div class="with-btn"><textarea id="msg" rows="2"></textarea><button class="btn" type="submit">Send</button></div><p class="hint">Answers are written by AI and can be wrong. Don’t type passwords or customer details here.</p></form></div></div>`;
};

/* Settings */
const aiBox = kind => {
  const okMsg = '<p class="ok box" role="status"><strong>It works.</strong> The service answered in 2 seconds. Choose “Use this AI” to switch.</p>';
  const failMsg = '<p class="err box" role="alert"><strong>We couldn’t connect.</strong> The service said the key isn’t valid. Copy the whole key again, with no spaces at the ends. We’re still using the built-in AI.</p>';
  if (kind === "saved") return `<p class="ok box" role="status"><strong>You’re using your own AI.</strong> Model: example-model-large</p>
    <dl class="kv"><div><dt>Web address (URL)</dt><dd>https://api.example.com/v1</dd></div><div><dt>Key</dt><dd>Saved. For safety, we can’t show it again.</dd></div></dl>
    <div class="actions"><a class="btn quiet" href="#/settings/ai">Replace key or change details</a><button class="btn quiet" type="button" data-act="aidefault">Go back to the built-in AI</button></div>
    <p class="hint">Going back deletes your saved key. Your check-up and chats stay.</p>`;
  return `<form id="aiform" novalidate>
    <p>Your AI service must offer an “OpenAI-compatible” connection. Its help pages will say so and list these three things.</p>
    <div class="field"><label for="url">Web address (URL)</label><p class="hint" id="urlh">Starts with https:// and often ends in /v1</p><input id="url" type="url" aria-describedby="urlh" value="https://api.example.com/v1"></div>
    <div class="field"><label for="key">Key</label><p class="hint" id="keyh">We store it encrypted and never show it again. Prototype tip: type “bad” to see a failed test.</p><input id="key" type="password" autocomplete="off" aria-describedby="keyh" value="${kind ? "sample" : ""}"></div>
    <div class="field"><label for="model">Model name</label><input id="model" value="example-model-large" autocomplete="off"></div>
    <div id="aimsg">${kind === "ok" ? okMsg : kind === "fail" ? failMsg : ""}</div>
    <div class="actions"><button class="btn quiet" type="submit">Test connection</button><button class="btn" type="button" data-act="aiuse" ${kind === "ok" ? "" : "hidden"}>Use this AI</button></div>
    <p class="hint">With your own AI, your questions and check-up answers go to that company, and it may charge you.</p></form>`;
};
const settings = kind => `<div class="wrap narrow"><h1>Settings</h1>
  <section class="sheet pad"><h2>Your account</h2><dl class="kv"><div><dt>Name</dt><dd>${BUSINESS.owner}</dd></div><div><dt>Email</dt><dd>${BUSINESS.email}</dd></div><div><dt>Second sign-in step</dt><dd>On</dd></div></dl><p><a href="#/signin">Change password or sign-in details</a> <span class="muted">Opens the secure sign-in page</span></p><p><a href="#/welcome">Sign out</a></p></section>
  <section class="sheet pad"><h2>Your business</h2><dl class="kv"><div><dt>Name</dt><dd>${esc(BUSINESS.name)}</dd></div><div><dt>People</dt><dd>${people()}</dd></div></dl><p><a href="#/setup">Change business facts</a></p></section>
  <section class="sheet pad"><h2>Advanced</h2><details ${kind ? "open" : ""}><summary>Use your own AI</summary><p><strong>Most owners never need this.</strong> The built-in AI is already set up. This is for businesses that must use an AI service they pay for themselves.</p>${aiBox(kind)}</details></section></div>`;

/* ---------- routes ---------- */
const ROUTES = [
  ["Signed out", [["welcome", "Welcome"], ["signin/start", "Hand-off to sign-in"], ["signin", "Sign in (Keycloak)"], ["signin/error", "Sign in: wrong password"], ["signin/expired", "Sign in: timed out"], ["signin/create", "Create account (Keycloak)"], ["signin/code", "Second step (Keycloak)"]]],
  ["Check-up", [["setup", "First-time setup"], ["checkup/1", "Question 1"], ["checkup/7", "Question 7 (resume here)"], ["checkup/11", "Question 11 (pick several)"], ["checkup/7-offline", "Question: could not save"], ["checkup/saved", "Saved for later"], ["checkup/review", "Check your answers"]]],
  ["Home", [["home/new", "Home: brand new"], ["home", "Home: part way"], ["home/done", "Home: finished"]]],
  ["Results", [["results", "Risks"], ["results/working", "Risks: working"], ["results/error", "Risks: error"], ["results/empty", "Risks: nothing yet"], ["plan", "Plan"], ["plan/empty", "Plan: nothing yet"], ["report", "Report"], ["report/error", "Report: error"], ["report/empty", "Report: nothing yet"]]],
  ["Ask", [["chat", "Chat"], ["chat/new", "Chat: new"], ["chat/working", "Chat: long answer"], ["chat/error", "Chat: error"]]],
  ["Settings", [["settings", "Settings"], ["settings/ai", "Own AI: form"], ["settings/fail", "Own AI: test failed"], ["settings/ok", "Own AI: test worked"], ["settings/saved", "Own AI: in use"]]],
];
const TABS = [["home", "Home"], ["results", "Risks"], ["plan", "Plan"], ["report", "Report"], ["chat", "Ask"]];
const tabIcon = { home: "home", results: "risks", plan: "plan", report: "report", chat: "ask" };
const SCREENS = {
  welcome, setup, home, results, plan, report, chat, settings,
  signin: k => (k === "start" ? handoff() : k === "create" ? create() : k === "code" ? code() : signin(k)),
  checkup: k => { if (k === "saved") return saved(); if (k === "review") return review(); const [n, e] = (k || "1").split("-"); const want = Math.min(15, Math.max(1, +n || 1)); return checkup(asked().find(x => x >= want), e); },
};

function render(first) {
  clearTimeout(state.timer);
  const path = location.hash.replace(/^#\//, "") || "welcome", parts = path.split("/"), name = parts[0], screen = SCREENS[name] ? name : "welcome";
  /* Results, plan and report stay empty until every question has an answer. */
  const kind = parts[1] || (["results", "plan", "report"].includes(name) && firstOpen() ? "empty" : undefined);
  const out = screen === "welcome" || screen === "signin";
  $("#main").innerHTML = SCREENS[screen](kind);
  const links = cls => TABS.map(([id, t]) => `<a href="#/${id}" ${screen === id || (id === "home" && ["checkup", "setup"].includes(screen)) ? `aria-current="${screen === id ? "page" : "true"}"` : ""}>${cls ? svg(tabIcon[id]) : ""}${t}</a>`).join("");
  $("#top").hidden = screen === "signin";
  $("#top").innerHTML = `<div class="wrap">${brand(out ? "#/welcome" : "#/home")}${out ? '<a class="right" href="#/signin">Sign in</a>' : `<nav class="mainnav" aria-label="Main">${links(false)}</nav><a class="right" href="#/settings" ${screen === "settings" ? 'aria-current="page"' : ""}>Settings</a>`}</div>`;
  $("#tabs").hidden = out;
  $("#tabs").innerHTML = out ? "" : links(true);
  document.body.classList.toggle("has-tabs", !out);
  if (screen === "report" && $("#paper")) paper();
  if (path === "signin/start" && state.auto) later(() => (location.hash = "#/signin/create"), 1400);
  if (path === "results/working" && state.auto) later(() => (location.hash = "#/results"), 3500);
  state.auto = false;
  const h = $("#main h1");
  document.title = (h ? h.textContent + " | " : "") + "Cybersecurity Advisor prototype";
  if ([...$("#jump").options].some(o => o.value === path)) $("#jump").value = path;
  if (!first) { scrollTo(0, 0); if (h) { h.tabIndex = -1; h.focus({ preventScroll: true }); } }
}

/* ---------- events ---------- */
$("#jump").innerHTML = ROUTES.map(([g, l]) => `<optgroup label="${g}">${l.map(([v, t]) => `<option value="${v}">${t}</option>`).join("")}</optgroup>`).join("");
$("#proto").addEventListener("submit", e => {
  e.preventDefault();
  const v = $("#jump").value; state.auto = false; state.fromReview = false;
  if (/^(checkup\/review|results|plan|report|home\/done)$/.test(v)) fillSample();
  if (v === "home" || v.endsWith("/empty")) state.answers = QUESTIONS.map((q, i) => (i < 6 ? q.a : null));
  if (location.hash === "#/" + v) render(); else location.hash = "#/" + v;
});
$("#skip").addEventListener("click", e => { e.preventDefault(); $("#main").focus(); });
addEventListener("hashchange", () => render());

const ACTS = {
  showpw: b => { const i = $("#pw"), on = i.type === "password"; i.type = on ? "text" : "password"; b.setAttribute("aria-pressed", on); },
  savelater: () => { const f = $("#qform"), v = picked(f); if (v) state.answers[f.dataset.n - 1] = v; state.fromReview = false; location.hash = "#/checkup/saved"; },
  fromreview: () => { state.fromReview = true; },
  pdf: () => { $("#pdfmsg").textContent = "Prototype: the finished product saves a PDF here."; },
  stop: () => { $("#wait").outerHTML = '<div class="reply"><p>Stopped. You can ask again or change your question.</p></div>'; clearTimeout(state.timer); $("#msg").focus(); },
  aiuse: () => { location.hash = "#/settings/saved"; },
  aidefault: () => { const box = $("#main details[open]"); box.innerHTML = '<summary>Use your own AI</summary><p class="ok box" role="status"><strong>You’re back on the built-in AI.</strong> Your saved key has been deleted.</p>'; $("summary", box).focus(); },
};
const picked = f => { const c = $$("input:checked", f).map(i => i.value); return !c.length ? null : $("input", f).type === "checkbox" ? c : c[0]; };

document.addEventListener("click", e => {
  const a = e.target.closest("[data-act]"); if (a) ACTS[a.dataset.act](a);
  const s = e.target.closest("[data-ask]"); if (s) send(s.dataset.ask);
  const l = e.target.closest('a[href="#/results/working"], a[href="#/signin/start"]'); if (l) state.auto = true;
});
document.addEventListener("change", e => {
  const t = e.target;
  if (t.dataset.step) { state.done[t.checked ? "add" : "delete"](t.dataset.step); t.closest(".step").classList.toggle("is-done", t.checked); $("#count").innerHTML = `<strong>${doneText()}</strong>`; }
  if (t.name === "aud") { state.audience = t.value; paper(); }
  if (t.id === "planned") { state.planned = t.checked; paper(); }
  /* "Not sure" and "None of these" can't be combined with anything else. */
  const alone = i => i.value === NOT_SURE || i.value === "None of these";
  if (t.name === "a" && t.type === "checkbox" && t.checked) $$("#qform input").forEach(i => { if (i !== t && (alone(t) || alone(i))) i.checked = false; });
  if (t.id === "url" || t.id === "key" || t.id === "model") { $("#aimsg").innerHTML = ""; $("[data-act=aiuse]").hidden = true; }
});
document.addEventListener("submit", e => {
  const f = e.target; if (f.id === "proto") return; e.preventDefault();
  if (f.elements.people) state.solo = f.elements.people.value === "Just me";
  if (f.dataset.go) location.hash = f.dataset.go;
  if (f.id === "qform") {
    const n = +f.dataset.n, v = picked(f);
    if (!v) { $("#qerr").textContent = "Pick an answer to go on. “Not sure” is fine."; $("input", f).focus(); return; }
    state.answers[n - 1] = v;
    const back = state.fromReview || n === 15; state.fromReview = false;
    location.hash = back ? "#/checkup/review" : `#/checkup/${asked().find(x => x > n)}`;
  }
  if (f.id === "aiform") {
    $("#aimsg").innerHTML = '<p class="info box" role="status">Testing the connection…</p>';
    const bad = !$("#key").value || /bad/i.test($("#key").value), key = $("#key").value;
    later(() => { const t = document.createElement("div"); t.innerHTML = aiBox(bad ? "fail" : "ok");
      $("#aimsg").innerHTML = key ? $("#aimsg", t).innerHTML : '<p class="err box" role="alert">Enter your key first.</p>'; $("[data-act=aiuse]").hidden = bad; }, 1200);
  }
  if (f.id === "ask") { const v = $("#msg").value.trim(); if (v) { $("#msg").value = ""; send(v); } }
});
function send(q) {
  $(".empty")?.remove(); $("#wait")?.remove(); clearTimeout(state.timer);
  $("#log").insertAdjacentHTML("beforeend", `<div class="you"><p>${esc(q)}</p></div>${working}`);
  $("#msg").focus();
  later(() => { $("#wait").outerHTML = turn({ q: "", a: ["This prototype can’t answer new questions. In the finished product, a short answer appears here, with its sources below it."], src: [{ t: "Your check-up", x: "The answers used would be listed here." }] }).replace(/^<div class="you">.*?<\/div>/, ""); }, 4000);
}
render(true);
