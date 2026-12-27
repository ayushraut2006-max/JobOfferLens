// Help under a result. Everything here stays in the browser: nothing is stored or sent.

import { makeUntappable } from "./addresses.js";
import { closeSheet } from "./sheet.js";

// Only for messages about jobs. It stays for messages we could not read, because the user may still
// have paid someone.
const helpSections = ["paid-section", "checklist-section", "replies-section", "share-section", "apply-section"].map((id) =>
  document.getElementById(id));

const checklist = document.getElementById("checklist");
const checks = [...checklist.querySelectorAll("input")];

// Polite, and never an accusation: the sender may be genuine.
const REPLIES = {
  proof: "Thank you for the offer. Please send the offer letter from your official company email, and the link to this job on your careers page. I do not pay any fee or deposit for a job.",
  refuse: "Thank you for contacting me. I do not pay any fee, deposit or recharge to get a job, and I do not share OTPs or bank logins. If the job is open without a payment, please write to me from your official company email.",
  decline: "Thank you for contacting me. I am not interested in this job. Please do not send me more messages about it.",
};
const replyChoices = document.getElementById("reply-choices");
const replyText = document.getElementById("reply-text");

function chooseReply(name) {
  replyText.textContent = REPLIES[name];
  for (const button of replyChoices.children) {
    button.setAttribute("aria-pressed", String(button.dataset.reply === name));
  }
  sayCopied(replyChoices, "");
}

function sayCopied(near, text) {
  near.closest(".help-section").querySelector(".copy-status").textContent = text;
}

async function copy(button, text) {
  try {
    // Missing on plain http pages, which also ends up in the catch.
    await navigator.clipboard.writeText(text);
    sayCopied(button, "Copied.");
  } catch {
    sayCopied(button, "Your browser blocked copying. Select the text and copy it yourself.");
  }
}

// "Yes" must not sound like good news: scammers copy real application messages.
const APPLY_ADVICE = {
  yes: "Scammers also write to people who really applied. Reply only through the website or email address you applied to.",
  no: "Be extra careful. Ask how they got your details, and do not send any more.",
  unsure: "Search your email for the company's name first. Do not rely on what this message says.",
};
const applyChoices = document.getElementById("apply-choices");

// Changes only this advice, never the result.
function answerApplied(answer) {
  document.getElementById("apply-advice").textContent = APPLY_ADVICE[answer] ?? "";
  for (const button of applyChoices.children) {
    button.setAttribute("aria-pressed", String(button.dataset.answer === answer));
  }
}

let summary = "";

// Plain text for a chat or an email. It quotes the marked words, not the whole message.
function buildSummary(band, result) {
  const list = (title, lines) => (lines.length ? ["", title, ...lines.map((line) => `- ${line}`)] : []);
  return [
    `JobOfferLens result: ${band.title}`,
    band.lead,
    ...list("Warning signs:", result.red_flags.map((flag) => `${flag.title}: "${makeUntappable(flag.evidence)}"`)),
    ...list("Links in the message, not opened:", result.links.map((link) => makeUntappable(`${link.text} (real website: ${link.site})`))),
    ...list("What to do next:", result.next_steps),
    ...list("What we could not verify:", result.uncertainty),
    "",
    "This looks at wording only. It is not proof of fraud and not an accusation.",
  ].join("\n");
}

function updateChecklist() {
  const done = checks.filter((check) => check.checked).length;
  for (const id of ["checklist-count", "checklist-note"]) {
    document.getElementById(id).textContent = `${done} of ${checks.length} done`;
  }
}

export function showHelp(band, result) {
  for (const section of helpSections) section.hidden = result.risk_band === "NOT_JOB_RELATED";
  // Another message may be from another employer, so start the checks again.
  for (const check of checks) check.checked = false;
  updateChecklist();
  chooseReply("proof");
  answerApplied(null);
  summary = buildSummary(band, result);
  sayCopied(document.getElementById("copy-summary"), "");
}

checklist.addEventListener("change", updateChecklist);
replyChoices.addEventListener("click", (event) => {
  const button = event.target.closest("button");
  if (button) chooseReply(button.dataset.reply);
});
document.getElementById("copy-reply").addEventListener("click", (event) =>
  copy(event.currentTarget, replyText.textContent));
document.getElementById("copy-summary").addEventListener("click", (event) => copy(event.currentTarget, summary));
document.getElementById("save-pdf").addEventListener("click", () => {
  closeSheet();
  window.print();
});
applyChoices.addEventListener("click", (event) => {
  const button = event.target.closest("button");
  if (button) answerApplied(button.dataset.answer);
});
