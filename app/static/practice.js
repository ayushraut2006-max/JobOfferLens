// Practice page: tap the words that look risky. The real checker decides which words count.

import { element, markMessage, showReasons } from "./reasons.js";
import { SAMPLES } from "./samples.js";

// The ordinary message is not last, so its place does not give it away.
const MESSAGES = [0, 1, 4, 2, 3].map((place) => SAMPLES[place].text);

const messageView = document.getElementById("message-view");
const practiceStatus = document.getElementById("practice-status");
// Gives a hint first. Once a hint is showing, it shows the answer.
const helpButton = document.getElementById("help-button");
const nextButton = document.getElementById("next-button");
const calmMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

// What happened in each message, so people can go back to one.
const rounds = MESSAGES.map(() => ({ flags: [], found: new Set(), missed: new Set(), hinted: false, answered: false }));
let current = 0;

const countCharacters = (text) => Array.from(text).length;

async function check(message) {
  const response = await fetch("/api/analyze", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message }),
    signal: AbortSignal.timeout(20000),
  });
  if (!response.ok) throw new Error(`The check failed with status ${response.status}`);
  return (await response.json()).red_flags;
}

// Asks once for each message. Returns false if that failed or if another message is open by now.
async function loadFlags(place) {
  const round = rounds[place];
  try {
    round.request ??= check(MESSAGES[place]);
    round.flags = await round.request;
    return place === current;
  } catch {
    // The next tap asks again.
    round.request = null;
    if (place === current) practiceStatus.textContent = "We could not check this message. Check your connection and try again.";
    return false;
  }
}

// Turns each word outside the marks into a button that remembers where it starts in the message.
function addWordButtons(content, missed) {
  let position = 0;
  for (const node of [...content.childNodes]) {
    if (node.nodeType !== Node.TEXT_NODE) {
      position += countCharacters(node.textContent);
      continue;
    }
    // A word with hyphens becomes several buttons, so lines can still break after a hyphen.
    const parts = node.textContent.match(/\s+|[^\s-]+-*|-+/g).map((part) => {
      const start = position;
      position += countCharacters(part);
      if (!/[\p{L}\p{N}]/u.test(part)) return part;
      const button = element("button", missed.has(start) ? "word missed" : "word", part);
      button.type = "button";
      button.dataset.start = start;
      return button;
    });
    node.replaceWith(...parts);
  }
}

const nextHidden = ({ flags, found }) =>
  flags.filter((flag) => !found.has(flag)).sort((a, b) => a.start - b.start)[0];

// Where the sentence with this sign starts and ends.
// shortcut: splits at every full stop, enough for our own messages, but not for "Rs. 500" or "11 a.m."
function sentenceAround(message, flag) {
  for (const sentence of message.matchAll(/\S[^.!?]*[.!?]*/g)) {
    const start = countCharacters(message.slice(0, sentence.index));
    const end = start + countCharacters(sentence[0]);
    if (flag.start < end) return { start, end };
  }
}

function underline(content, { start, end }) {
  let position = 0;
  const inside = [...content.childNodes].filter((node) => {
    const place = position;
    position += countCharacters(node.textContent);
    return place >= start && place < end;
  });
  const line = element("span", "hint");
  inside[0].before(line);
  line.append(...inside);
  return line;
}

const isDone = ({ flags, found, answered }) => answered || (found.size > 0 && found.size === flags.length);

function progress({ flags, found, hinted, answered }) {
  if (answered && flags.length === 0) return "No clear warning signs here. This does not prove that the job is real.";
  if (answered) return "These are the words our rules mark.";
  if (found.size > 0 && found.size === flags.length) return "You found every sign our rules mark here.";
  const count = found.size > 0 ? `${found.size} of ${flags.length} found. ` : "";
  if (hinted && flags.length === 0) return "There is no sentence to underline here. What does that tell you?";
  if (hinted) return `${count}One sign is in the underlined sentence. Which words?`;
  return count && `${count}Keep looking.`;
}

function updateControls() {
  const round = rounds[current];
  const last = current === MESSAGES.length - 1;
  practiceStatus.textContent = progress(round);
  helpButton.hidden = isDone(round);
  helpButton.textContent = round.hinted ? "Show the answer" : "Show a hint";
  nextButton.hidden = last;
  document.getElementById("own-message").hidden = !last;
}

function show(latest = null) {
  const round = rounds[current];
  const { flags, found, missed, hinted, answered } = round;
  const shown = answered ? flags : flags.filter((flag) => found.has(flag));
  const content = markMessage(MESSAGES[current], flags, shown);
  if (!isDone(round)) {
    addWordButtons(content, missed);
    if (hinted && flags.length > 0) underline(content, sentenceAround(MESSAGES[current], nextHidden(round)));
  }
  showReasons(content, flags, shown, latest);
  updateControls();
}

function showHint() {
  const round = rounds[current];
  round.hinted = true;
  updateControls();
  if (round.flags.length === 0) return;
  const line = underline(messageView, sentenceAround(MESSAGES[current], nextHidden(round)));
  // The underline cannot be heard, so read the sentence out.
  practiceStatus.append(element("span", "visually-hidden", ` ${line.textContent}`));
  if (!calmMotion.matches) line.animate({ backgroundSize: ["0% 3px", "100% 3px"] }, { duration: 800, easing: "ease-in-out" });
}

function open(place) {
  current = place;
  document.getElementById("step-text").textContent = `Message ${place + 1} of ${MESSAGES.length}`;
  [...document.getElementById("steps").children].forEach((button, index) => {
    if (index === place) button.setAttribute("aria-current", "step");
    else button.removeAttribute("aria-current");
  });
  show();
  // Load the answer early, so the first tap gets a reply at once.
  loadFlags(place);
}

function goTo(place) {
  open(place);
  window.scrollTo({ top: 0, behavior: "instant" });
  messageView.focus({ preventScroll: true });
  // The card stays where it is, and the new message fades in, as on the Screener.
  if (!calmMotion.matches) messageView.animate({ opacity: [0, 1] }, { duration: 700, easing: "ease-out" });
}

async function tryWord(button) {
  if (!(await loadFlags(current)) || !button.isConnected) return;
  const round = rounds[current];
  const { flags, found, missed } = round;
  const start = Number(button.dataset.start);
  const end = start + countCharacters(button.textContent);
  const hits = flags.filter((flag) => flag.start < end && flag.end > start);
  if (hits.length === 0) {
    missed.add(start);
    button.classList.add("missed");
    const word = button.textContent.replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, "");
    practiceStatus.textContent = `Our rules do not mark "${word}". ${round.hinted ? "Try again, or show the answer." : "Keep looking, or ask for a hint."}`;
    return;
  }

  // A hint stays until its own sign is found.
  if (hits.includes(nextHidden(round))) round.hinted = false;
  for (const flag of hits) found.add(flag);
  const latest = flags.indexOf(hits[0]);
  show(latest);
  // The tapped button is gone, so keep the keyboard's place in the message.
  const mark = messageView.querySelector(`mark[data-flags~="${latest}"]`);
  mark.tabIndex = -1;
  mark.focus({ preventScroll: true });
  const reason = document.querySelector(`.reason[data-flag="${latest}"]`);
  reason.scrollIntoView({ block: "nearest" });
}

MESSAGES.forEach((message, place) => {
  const button = element("button", "", String(place + 1));
  button.type = "button";
  button.setAttribute("aria-label", `Message ${place + 1}`);
  button.addEventListener("click", () => goTo(place));
  document.getElementById("steps").append(button);
});

messageView.addEventListener("click", (event) => {
  const word = event.target.closest(".word");
  if (word) tryWord(word);
});
helpButton.addEventListener("click", async (event) => {
  // A double click must not run past the hint to the answer.
  if (event.detail > 1 || !(await loadFlags(current))) return;
  if (!rounds[current].hinted) {
    showHint();
    return;
  }
  rounds[current].answered = true;
  show();
  messageView.focus({ preventScroll: true });
});
nextButton.addEventListener("click", () => goTo(current + 1));

open(0);
