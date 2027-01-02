"use strict";
const app = document.getElementById("app");
let token = null;

const STATUS = {
  waiting: "Waiting for you", approved: "Approved", stale: "Changed since you approved it: please review again",
  "changes-requested": "You asked for changes", "not-ready": "Not ready",
};

function el(tag, attrs, ...kids) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (k === "class") n.className = v; else if (k === "onclick") n.onclick = v; else if (v !== false && v != null) n.setAttribute(k, v);
  }
  for (const c of kids.flat(Infinity)) n.append(c instanceof Node ? c : document.createTextNode(c == null ? "" : String(c)));
  return n;
}
function toast(msg) {
  const t = document.getElementById("toast"); t.textContent = msg; t.classList.add("show");
  clearTimeout(toast.t); toast.t = setTimeout(() => t.classList.remove("show"), 3200);
}
async function api(path, body) {
  if (!token) token = (await (await fetch("/api/session")).json()).token;
  const opt = body === undefined ? {} : { method: "POST", headers: { "X-Studio-Token": token, "Content-Type": "application/json" }, body: JSON.stringify(body) };
  const r = await fetch(path, opt);
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.error || "Something went wrong.");
  return data;
}
async function act(path, body, ok) {
  try { const d = await api(path, body); if (ok) toast(ok); return d; }
  catch (e) { toast(e.message); throw e; }
}

async function showList() {
  const d = await api("/api/projects");
  app.textContent = "";
  app.append(el("h1", {}, "Your videos"), el("p", { class: "sub" }, "Everything waiting on you is marked. Open a video to review it."));
  if (!d.projects.length) {
    app.append(el("div", { class: "empty" }, "No videos yet. In Claude, type /new-video to start one."));
    return;
  }
  for (const p of d.projects) {
    app.append(el("div", { class: "row" },
      el("div", {}, el("div", { class: "name" }, p.slug, p.waiting_on_you.length ? el("span", { class: "badge you" }, "Needs you") : ""), el("div", { class: "stage" }, p.stage_label)),
      el("div", { class: "actions" },
        el("a", { class: "btn primary", href: "#/p/" + p.slug }, "Open"),
        el("button", { onclick: () => act("/api/project/" + p.slug + "/open-folder", {}) }, "Open folder"))));
  }
}

function fileLine(card) {
  return el("div", { class: "files" }, "You are reviewing: ", card.files.map(f => [el("code", {}, f.path + " (" + f.sha.slice(0, 8) + ")"), " "]));
}

function cardView(slug, card, d) {
  const box = el("div", { class: "card " + (card.status === "waiting" || card.status === "stale" ? "waiting" : "") });
  box.append(el("h2", {}, card.title, el("span", { class: "badge " + card.status }, STATUS[card.status] || card.status)));
  const reviewed = [];
  if (card.shots) {
    box.append(el("p", {}, "Check the full image and the phone preview for each shot. Look for private details, small text and incorrect numbers."));
    for (const [index, shot] of card.shots.entries()) {
      const check = el("input", {type: "checkbox"});
      reviewed.push(check);
      const row = el("section", {class: "shot"},
        el("h3", {}, "Shot " + (index + 1) + " · " + shot.kind + " · " + shot.seconds + " s"),
        el("div", {class:"frames"},
          el("a", {href:shot.image, target:"_blank", rel:"noopener"},
            el("img", {src:shot.image, alt:"Open shot " + (index+1) + " at full size"})),
          el("div", {}, el("span", {}, "Phone preview"), el("img", {src:shot.image, alt:"Shot at phone size"}))),
        el("p", {}, shot.description));
      if (shot.source) row.append(el("p", {}, "Evidence · " + shot.source));
      if (shot.working) row.append(el("p", {}, "Calculation · " + shot.working));
      if (shot.warning) row.append(el("div", {class:"warn"}, shot.warning));
      row.append(el("label", {}, check, " I checked this shot"));
      box.append(row);
    }
  } else box.append(fileLine(card));
  if (card.video) box.append(el("video", { controls: "", preload: "metadata", src: card.video }));
  if (card.status === "stale") box.append(el("div", { class: "warn" }, "A file changed after you approved this, so the approval no longer counts. Have a look and approve again."));
  if (card.status === "changes-requested" && card.last_comment) box.append(el("div", { class: "warn" }, "Your note to Claude: " + card.last_comment));
  const scriptBox = el("pre", {}, card.texts["script.md"] || "");
  for (const [name, text] of Object.entries(card.texts)) {
    const det = el("details", name === "script.md" && card.kind === "script" ? { open: "" } : (name === "qa.md" || name === "takes.md" ? { open: "" } : {}));
    det.append(el("summary", {}, name === "qa.md" ? "Quality check (qa.md)" : name === "takes.md" ? "Takes used (takes.md)" : (name === "credits.md" ? "Stock clips and music used (credits.md)" : name)), name === "script.md" ? scriptBox : el("pre", {}, text));
    box.append(det);
  }
  const comment = el("textarea", { placeholder: "Optional note, or what you'd like changed", "aria-label": "Your note" });
  box.append(comment);
  const send = (type, msg) => async () => {
    if (type === "approve" && reviewed.some(n => !n.checked)) {
      toast("Check every shot before approving the storyboard.");
      reviewed.find(n => !n.checked).focus();
      return;
    }
    try { await act("/api/project/" + slug + "/" + type, { kind: card.kind, revision: card.revision, comment: comment.value }, msg); await showProject(slug); } catch (e) { /* toast shown */ }
  };
  const actions = el("div", { class: "actions" },
    el("button", { class: "good", onclick: send("approve", "Approved. Claude can carry on.") }, "Approve"),
    el("button", { onclick: send("request", "Sent. Tell Claude to read your note.") }, "Request changes"));
  if (card.kind === "script") {
    actions.append(el("button", { onclick: () => editScript(slug, card, box, scriptBox) }, "Edit the script myself"));
  }
  box.append(actions);
  return box;
}

function editScript(slug, card, box, scriptBox) {
  const ta = el("textarea", { class: "big", "aria-label": "Script text" });
  ta.value = card.texts["script.md"] || "";
  const save = el("button", { class: "primary", onclick: async () => {
    try { await act("/api/project/" + slug + "/script", { text: ta.value }, "Saved. Please review and approve the new version."); await showProject(slug); } catch (e) { /* toast */ }
  } }, "Save my changes");
  const cancel = el("button", { onclick: () => showProject(slug) }, "Cancel");
  box.append(el("div", { class: "warn" }, "After you save, the earlier approval stops counting and you approve the new version. Claude learns your style from what you changed."), ta, el("div", { class: "actions" }, save, cancel));
  scriptBox.replaceWith(el("div", {}));
}

async function showProject(slug) {
  let d;
  try { d = await api("/api/project/" + slug); } catch (e) { app.textContent = e.message; return; }
  const tele = (await api("/api/projects")).teleprompter;
  app.textContent = "";
  app.append(el("p", {}, el("a", { href: "#/" }, "← All videos")), el("h1", {}, d.slug), el("p", { class: "sub" }, d.stage_label));
  if (!d.cards.length) app.append(el("div", { class: "empty" }, "Nothing to review yet. When Claude has a script or a cut ready, it appears here."));
  for (const c of d.cards) app.append(cardView(slug, c, d));
  if (d.stage === "quality-check") app.append(el("div", { class: "empty" }, "The preview is made, but its quality check isn't finished. The cut appears here after that. Nothing happening? Go back to Claude and say: \"check the preview of " + d.slug + "\"."));
  const cut = d.cards.find(c => c.kind === "cut");
  if (cut && cut.status === "approved") {
    app.append(el("div", { class: "card" }, el("h2", {}, "Final video"),
      el("p", {}, d.final_requested ? "Asked. Go back to Claude and say: \"render the final for " + d.slug + "\"." : "The cut is approved. Ask Claude to render the full-quality version."),
      el("div", { class: "actions" }, el("button", { class: "primary", disabled: d.final_requested ? "" : false, onclick: async () => { try { await act("/api/project/" + slug + "/render-final", {}, "Done. Now ask Claude to render it."); await showProject(slug); } catch (e) {} } }, "Render final"))));
  }
  if (d.has_script) app.append(telePanel(slug, tele));
  app.append(el("div", { class: "actions" }, el("button", { onclick: () => act("/api/project/" + slug + "/open-folder", {}) }, "Open folder")));
}

function telePanel(slug, tele) {
  const box = el("div", { class: "card" }, el("h2", {}, "Teleprompter on your phone"));
  const mine = tele.running && tele.slug === slug;
  box.append(el("p", {}, "Shows your approved script in large text. Your phone must be on the same Wi-Fi as this Mac. The QR code works once, for one phone, and stops when you stop it."));
  const out = el("div", {});
  const start = el("button", { class: "primary", onclick: async () => {
    try {
      const r = await act("/api/project/" + slug + "/teleprompter", {});
      out.textContent = "";
      const q = el("div", { class: "qr" }); q.innerHTML = r.qr;
      q.append(el("div", {}, el("p", {}, "Point your phone's camera at the code."), el("p", { class: "files" }, "Your Mac may ask whether to allow incoming connections. Choose Allow.")));
      out.append(q);
      stop.disabled = false;
    } catch (e) { /* toast */ }
  } }, mine ? "New QR code" : "Show QR code");
  const stop = el("button", { disabled: mine ? false : "", onclick: async () => { await act("/api/teleprompter/stop", {}, "Teleprompter stopped."); await showProject(slug); } }, "Stop teleprompter");
  const mac = el("button", { onclick: () => window.open("/teleprompter/" + slug + "/", "_blank") }, "Open on this Mac");
  box.append(el("div", { class: "actions" }, start, stop, mac), out);
  box.append(el("p", { class: "files" }, "\"Open on this Mac\" is for a second screen or tablet. On a screen recording it would show up, so keep it on another display."));
  box.append(el("p", { class: "files" }, "Phone shows nothing? Check that it is on the same Wi-Fi as this Mac (not a guest network or VPN) and that you chose Allow when your Mac asked about incoming connections. To keep the phone screen on, set Auto-Lock to Never."));
  if (mine) box.append(el("p", { class: "files" }, tele.claimed ? "A phone is connected." : "Waiting for a phone to scan the code."));
  return box;
}

async function showKeys() {
  const d = await api("/api/keys");
  app.textContent = "";
  app.append(el("p", {}, el("a", { href: "#/" }, "← All videos")), el("h1", {}, "Keys for optional services"),
    el("p", { class: "sub" }, "These are off until you add a key. Keys are saved in your Mac's Keychain, not in any file, and never shown again. Paste one here, not in the chat."));
  for (const k of d.keys) {
    const box = el("div", { class: "card" }, el("h2", {}, k.label, el("span", { class: "badge " + (k.saved ? "approved" : "not-ready") }, k.saved ? "Key saved" : "Off")));
    box.append(el("p", {}, k.does), el("p", { class: "files" }, "Cost: " + k.cost), el("p", { class: "files" }, "What leaves your Mac: " + k.privacy));
    box.append(el("p", { class: "files" }, "Get a key at ", el("code", {}, k.get_key)));
    const input = el("input", { type: "password", autocomplete: "off", spellcheck: "false", placeholder: k.saved ? "Paste a new key to replace the saved one" : "Paste your key", "aria-label": k.label + " key" });
    const save = el("button", { class: "primary", onclick: async () => {
      const v = input.value; input.value = "";
      try { await act("/api/keys/" + k.key, { value: v }, "Saved in your Keychain."); await showKeys(); } catch (e) { /* toast */ }
    } }, "Save key");
    const actions = el("div", { class: "actions" }, input, save);
    if (k.saved) actions.append(el("button", { onclick: async () => { await act("/api/keys/" + k.key + "/remove", {}, "Key removed."); await showKeys(); } }, "Remove key"));
    box.append(actions);
    app.append(box);
  }
}

function route() {
  if (location.hash === "#/keys") { showKeys().catch(e => { app.textContent = "Couldn't load: " + e.message; }); return; }
  const m = location.hash.match(/^#\/p\/([a-z0-9-]+)$/);
  (m ? showProject(m[1]) : showList()).catch(e => { app.textContent = "Couldn't load: " + e.message; });
}
window.addEventListener("hashchange", route);
route();
