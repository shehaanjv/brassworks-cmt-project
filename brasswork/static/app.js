// All applicant text is inserted with textContent, never innerHTML.
const $ = (s) => document.querySelector(s);
const el = (tag, props = {}, ...kids) => { const e = document.createElement(tag); for (const [k, v] of Object.entries(props)) { if (k === "class") e.className = v; else if (k === "on") for (const [ev, f] of Object.entries(v)) e.addEventListener(ev, f); else e[k] = v; } for (const k of kids) e.append(k); return e; };
const LABEL = { book_induction: "Book induction", ask_more_info: "Ask for more info", decline: "Declined" };
let apps = [], selected = null;
$("#staff").value = localStorage.getItem("staff") || "";
$("#staff").addEventListener("input", (e) => localStorage.setItem("staff", e.target.value));

async function loadList() {
  apps = await (await fetch("/api/applications")).json();
  const areas = [...new Set(apps.flatMap((a) => a.areas))].sort();
  const sel = $("#fArea"), keep = sel.value; sel.length = 1;
  areas.forEach((a) => sel.append(el("option", { value: a, textContent: a }))); sel.value = keep;
  renderList();
}
function renderList() {
  const q = $("#q").value.toLowerCase(), fa = $("#fArea").value, fd = $("#fDec").value, ff = $("#fFlag").value;
  let rows = apps.filter((a) =>
    (!q || (a.name + a.application_id + a.tags.join(" ")).toLowerCase().includes(q)) &&
    (!fa || a.areas.includes(fa)) && (!fd || (fd === "none" ? !a.decision : a.decision === fd)) &&
    (!ff || (ff === "review" ? a.needs_review : ff === "fail" ? a.rule_fails > 0 : a.rule_unclear > 0)));
  if ($("#fSort").value === "flag") rows.sort((x, y) => (y.needs_review - x.needs_review) || (y.rule_fails - x.rule_fails));
  else rows.sort((x, y) => x.submitted_at.localeCompare(y.submitted_at));
  $("#count").textContent = rows.length + " / " + apps.length;
  const box = $("#rows"); box.replaceChildren();
  rows.forEach((a) => {
    const r = el("div", { class: "row" + (a.application_id === selected ? " sel" : ""), on: { click: () => openApp(a.application_id) } },
      el("div", {}, el("b", { textContent: a.name }), " ", el("small", { textContent: a.application_id })),
      el("div", {}, ...a.areas.map((x) => el("span", { class: "pill", textContent: x })),
        ...a.tags.map((x) => el("span", { class: "pill", textContent: x })),
        ...(a.needs_review ? [el("span", { class: "pill flag", textContent: "needs close read" })] : []),
        ...(a.rule_fails ? [el("span", { class: "pill flag", textContent: a.rule_fails + " rule fail" })] : []),
        ...(a.decision ? [el("span", { class: "pill dec", textContent: LABEL[a.decision] })] : [])));
    box.append(r);
  });
}
const dl = (pairs) => { const d = el("dl"); pairs.forEach(([k, v]) => { d.append(el("dt", { textContent: k }), el("dd", { textContent: v == null || v === "" ? "—" : String(v) })); }); return d; };
async function openApp(id) {
  selected = id; renderList();
  const r = await (await fetch("/api/applications/" + encodeURIComponent(id))).json();
  const a = r.application, ap = a.applicant, d = r.draft, box = $("#detail"); box.replaceChildren();
  box.append(el("div", { class: "card" }, el("h2", { textContent: "Application" }), dl([
    ["ID / channel", a.application_id + " / " + a.channel], ["Submitted", a.submitted_at], ["Name", ap.name], ["Email", ap.email], ["Phone", ap.phone],
    ["Date of birth", ap.date_of_birth + (ap.stated_age != null ? " (stated age " + ap.stated_age + ")" : "")],
    ["Guardian", a.guardian ? a.guardian.name + " (" + a.guardian.relationship + ")" : "none"], ["Requested areas", a.requested_areas.join(", ")],
    ["Time zone", a.availability.timezone || "missing"], ["Availability", a.availability.windows.map((w) => w.day + " " + w.from + "–" + w.to).join("; ") + (a.availability.notes ? " | notes: " + a.availability.notes : "")],
    ["Inductions", a.inductions.map((i) => i.induction + " on " + i.completed_on).join("; ")],
    ["Emergency contact", a.emergency_contact ? a.emergency_contact.name + " (" + a.emergency_contact.relationship + ")" : "none"]]),
    el("h2", { textContent: "Experience (original text)", style: "margin-top:10px" }), el("div", { class: "fulltext", textContent: a.experience || "(empty)" }),
    el("h2", { textContent: "Project idea (original text)", style: "margin-top:10px" }), el("div", { class: "fulltext", textContent: a.project_idea || "(empty)" })));
  const t = el("table", {}, el("tr", {}, ...["Area", "Check", "Result", "Detail"].map((h) => el("th", { textContent: h }))));
  r.checks.forEach((c) => t.append(el("tr", {}, el("td", { textContent: c.area_id }), el("td", { textContent: c.check }), el("td", { class: c.result, textContent: c.result.toUpperCase() }), el("td", { textContent: c.detail }))));
  box.append(el("div", { class: "card" }, el("h2", { textContent: "Rule results (computed by code, not by the model)" }), t));
  if (d) {
    const c = el("div", { class: "card ai" }, el("div", { class: "banner", textContent: "AI DRAFT — not a decision. Drafted by: " + d.drafted_by + (d.model ? " (" + d.model + ")" : "") }),
      el("p", { textContent: d.summary }), dl([["Tags", d.tags.join(", ")], ["Suggested areas", d.suggested_areas.map((s) => s.area_id + ": " + s.reason).join(" | ")]]));
    if (d.needs_review) c.append(el("p", { class: "unclear", textContent: "Needs a close read: " + d.review_reasons.join("; ") }));
    d.evidence.forEach((e) => c.append(el("blockquote", { textContent: e.quote }), el("small", { textContent: "from " + e.field })));
    if (d.questions_for_staff.length) c.append(el("h2", { textContent: "Questions for staff" }), el("ul", {}, ...d.questions_for_staff.map((q) => el("li", { textContent: q }))));
    box.append(c);
  }
  const reason = el("textarea", { rows: 2, placeholder: "Reason (required to decline; optional note otherwise)", style: "width:100%" }), msg = el("div", { class: "err" });
  const send = async (decision) => {
    const res = await fetch("/api/applications/" + encodeURIComponent(id) + "/decision", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ decision, reason: reason.value, staff: $("#staff").value }) });
    const j = await res.json(); if (!res.ok) { msg.textContent = j.error; return; }
    await loadList(); openApp(id);
  };
  const dc = el("div", { class: "card" }, el("h2", { textContent: "Your decision (kept separate from the draft)" }),
    el("p", { textContent: r.current ? "Current: " + LABEL[r.current.decision] + " by " + r.current.staff + " at " + r.current.decided_at + (r.current.reason ? " — " + r.current.reason : "") : "No decision yet." }),
    reason, el("div", { style: "margin:8px 0;display:flex;gap:8px;flex-wrap:wrap" },
      el("button", { class: "primary", textContent: "Book induction", on: { click: () => send("book_induction") } }),
      el("button", { textContent: "Ask for more information", on: { click: () => send("ask_more_info") } }),
      el("button", { textContent: "Decline", on: { click: () => send("decline") } })), msg);
  if (r.history.length) dc.append(el("h2", { textContent: "History" }), el("ul", {}, ...r.history.map((h) => el("li", { textContent: h.decided_at + " — " + LABEL[h.decision] + " by " + h.staff + (h.reason ? ": " + h.reason : "") }))));
  box.append(dc);
}
["#q", "#fArea", "#fDec", "#fFlag", "#fSort"].forEach((s) => $(s).addEventListener("input", renderList));
loadList();
