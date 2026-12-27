import { clearResult, renderResult } from "./result.js";

const MAX_LENGTH = 10000;

// Written for this project. They are not real messages or real companies.
const SAMPLES = [
  {
    name: "Upfront fee",
    text: "There is no registration fee for this work-from-home job. However, a refundable kit deposit of Rs 1,500 must be paid to confirm your seat. Contact HR on WhatsApp for details.",
  },
  {
    name: "Paid tasks",
    text: "Earn from home by completing simple tasks. Recharge your wallet with Rs 1,000 to unlock the VIP task and withdraw your commission.",
  },
  {
    name: "OTP request",
    text: "This is the HR manager. To set up your salary account before joining, please share the OTP sent to your phone in the next 10 minutes.",
  },
  {
    name: "Chat-only recruiter",
    text: "We have an opening for a backend developer. No interview is needed. Message our recruiter on Telegram today to receive your offer letter.",
  },
  {
    name: "Ordinary interview",
    text: "Thank you for applying for the data analyst role. Your interview is on Tuesday at 11 AM at our office. Please bring a copy of your resume.",
  },
];

const messageBox = document.getElementById("message");
const messageCount = document.getElementById("message-count");
const pasteButton = document.getElementById("paste-button");
const analyzeButton = document.getElementById("analyze-button");
const formStatus = document.getElementById("form-status");
const infoDialog = document.getElementById("info-dialog");

const calmMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
const FADE_IN = "#start-view h1, .intro, .samples, .preview, .band, .reason-pager, .jump-links, .after-result";

let checking = false;

function updateCount() {
  // Count whole characters, as Python does, so an emoji counts once here too.
  const length = Array.from(messageBox.value).length;
  const tooLong = length > MAX_LENGTH;
  messageCount.textContent = `${length.toLocaleString("en-US")} / 10,000`;
  // Shown below the card, so the card never changes size.
  formStatus.textContent = tooLong ? "This message is too long. Please shorten it to 10,000 characters." : "";
  messageCount.classList.toggle("too-long", tooLong);
  messageBox.setAttribute("aria-invalid", String(tooLong));
}

// The cursor stays where it is, so tell screen reader users what happened.
function setMessage(text, announcement = "") {
  if (checking) return;
  messageBox.value = text;
  updateCount();
  document.getElementById("box-status").textContent = announcement;
}

// The message card glides from its old place to its new one, and everything around it fades in.
// Not the browser's view transitions: they crashed WebKit, Safari's engine, at laptop sizes.
function changeView(update) {
  const cardTop = () => document.querySelector("main:not([hidden]) :is(.message-box, .result-card)").getBoundingClientRect().top;
  const before = cardTop();
  update();
  if (calmMotion.matches) return;

  const timing = { duration: 300, easing: "ease-out" };
  // At most 60 pixels, because the old card may be far off screen on a phone.
  const distance = Math.max(-60, Math.min(60, before - cardTop()));
  // Moves the reasons with the card, so the lines between them stay joined.
  for (const group of document.querySelectorAll(".columns, .result-columns")) {
    group.animate({ transform: [`translateY(${distance}px)`, "none"] }, timing);
  }
  for (const part of document.querySelectorAll(FADE_IN)) part.animate({ opacity: [0, 1] }, timing);
}

for (const sample of SAMPLES) {
  const name = document.createElement("strong");
  name.textContent = sample.name;
  const start = document.createElement("span");
  start.textContent = sample.text;
  start.setAttribute("aria-hidden", "true");

  const button = document.createElement("button");
  button.type = "button";
  button.append(name, start);
  button.addEventListener("click", () => setMessage(sample.text, `${sample.name} added to the message box.`));

  const item = document.createElement("li");
  item.append(button);
  document.getElementById("sample-list").append(item);
}

// Browsers only allow clipboard reading on https or on this computer.
if (navigator.clipboard?.readText) {
  pasteButton.hidden = false;
  pasteButton.addEventListener("click", async () => {
    try {
      setMessage(await navigator.clipboard.readText(), "Pasted into the message box.");
    } catch {
      messageBox.focus();
      formStatus.textContent = "Your browser blocked pasting. Paste into the box yourself instead.";
    }
  });
}

function setChecking(value) {
  checking = value;
  // The text must not change while it is being checked, or the marks would not match it.
  messageBox.readOnly = value;
  analyzeButton.disabled = value;
  analyzeButton.textContent = value ? "Checking..." : "Analyze message";
}

async function analyze(event) {
  event.preventDefault();
  if (checking) return;
  const message = messageBox.value;
  if (!message.trim()) {
    formStatus.textContent = "Please paste a message first.";
    messageBox.focus();
    return;
  }

  setChecking(true);
  formStatus.textContent = "";
  try {
    const response = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
      signal: AbortSignal.timeout(20000),
    });
    const body = await response.json();
    if (response.ok) {
      changeView(() => renderResult(message, body));
    } else {
      formStatus.textContent = body.error ?? "Something went wrong. Please try again.";
    }
  } catch {
    formStatus.textContent = "We could not check the message. Check your connection and try again.";
  } finally {
    setChecking(false);
  }
}

messageBox.addEventListener("input", updateCount);
document.getElementById("screener-form").addEventListener("submit", analyze);
for (const button of document.querySelectorAll("[data-action]")) {
  button.addEventListener("click", () => changeView(() => {
    clearResult();
    if (button.dataset.action === "another") setMessage("");
    messageBox.focus();
  }));
}
document.getElementById("info-button").addEventListener("click", () => infoDialog.showModal());

// The browser may restore earlier text after a reload.
updateCount();
