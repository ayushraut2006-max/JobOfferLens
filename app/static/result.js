// Shows an analysis. Message text is only ever added as text, never as HTML.

import { showHelp } from "./help.js";
import { startReasons } from "./reasons.js";
import { showHelpRows } from "./sheet.js";

const BANDS = {
  HIGH_RISK: {
    title: "High risk",
    lead: "Clear warning signs were found. Do not pay or share anything until you have checked independently.",
    advice: "Do not pay or share anything until you have checked independently",
  },
  SUSPICIOUS_VERIFY: {
    title: "Verify first",
    lead: "Some warning signs were found. Check the employer yourself before you reply or share anything.",
    advice: "Check the employer yourself before you reply",
  },
  NO_CLEAR_SCAM_SIGNALS: {
    title: "No clear scam signals",
    lead: "We found no clear warning signs. This does not prove that the job is real.",
    advice: "Check that the job is real before you reply",
  },
  NOT_JOB_RELATED: {
    title: "Not a job message",
    lead: "This tool only checks job messages, so we did not look for scam signs here.",
    advice: "What to do next",
  },
  UNSUPPORTED_LANGUAGE: {
    title: "English only",
    lead: "We can only check messages written in English, so this one was not checked.",
    advice: "What to do next",
  },
  TOO_SHORT: {
    title: "Too short to check",
    lead: "There is not enough text to check. Paste the full message if you have it.",
    advice: "What to do next",
  },
};

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

// Returns the message as text with <mark> around the evidence. Positions from the API count whole
// characters, as Python does, so split the same way: JavaScript would count an emoji as two.
// Each mark lists the flags it belongs to, as positions in the flags array.
export function markMessage(message, flags) {
  const characters = Array.from(message);
  const valid = flags.filter((flag) => characters.slice(flag.start, flag.end).join("") === flag.evidence);
  // Cutting at every start and end handles phrases that overlap.
  const cuts = [...new Set([0, characters.length, ...valid.flatMap((flag) => [flag.start, flag.end])])]
    .sort((a, b) => a - b);

  const output = document.createDocumentFragment();
  for (let i = 0; i < cuts.length - 1; i += 1) {
    const text = characters.slice(cuts[i], cuts[i + 1]).join("");
    const covering = valid.filter((flag) => flag.start <= cuts[i] && flag.end >= cuts[i + 1]);
    if (covering.length === 0) {
      output.append(text);
    } else {
      const strong = covering.some((flag) => flag.severity === "strong");
      const mark = element("mark", strong ? "strong" : "weak", text);
      mark.dataset.flags = covering.map((flag) => flags.indexOf(flag)).join(" ");
      output.append(mark);
    }
  }
  return output;
}

function reasonItem(flag, index) {
  const strong = flag.severity === "strong";
  const item = element("li", strong ? "reason strong" : "reason weak");
  item.dataset.flag = index;
  const title = element("h2");
  const button = element("button", "", flag.title);
  button.type = "button";
  title.append(button);
  item.append(
    element("p", "reason-kind", strong ? "Strong signal" : "Weaker signal"),
    title,
    // The line and the mark show this on screen, so it is only for screen readers.
    element("p", "visually-hidden", `Words in the message: ${flag.evidence}`),
    element("p", "", flag.explanation),
  );
  return item;
}

// The start of each next step that stands out. Advice that does not match is shown plain.
const KEY_WORDS =
  /^(?:Do not \w+|Never \w+|Keep a screenshot|Find the company's phone number|Look for this (?:job|vacancy)|Check again|Ask (?:the embassy|someone you trust)|Stop|Paste the whole message)\b/;

function listItem(line) {
  const item = element("li");
  const keyWords = line.match(KEY_WORDS)?.[0] ?? "";
  if (keyWords) item.append(element("strong", "", keyWords));
  item.append(line.slice(keyWords.length));
  return item;
}

// Shown as plain text on purpose: a link from a message must never be clickable here.
function fillLinks(links) {
  const items = links.map((link) => {
    const item = element("li");
    item.append(element("span", "link-text", link.text), element("span", "link-site", "Real website: "));
    item.lastChild.append(element("strong", "", link.site));
    return item;
  });
  document.getElementById("link-list").replaceChildren(...items);
  document.getElementById("links-block").hidden = links.length === 0;
}

function fillList(id, lines) {
  document.getElementById(id).replaceChildren(...lines.map(listItem));
  document.getElementById(`${id}-section`).hidden = lines.length === 0;
}

// The bar at the bottom of the first screen on laptops.
const JUMP_LINKS = {
  "paid-section": "Already paid or shared something?",
  "next-steps-section": "What to do next",
  "checklist-section": "Check it yourself",
  "replies-section": "Not sure what to reply?",
};

function buildJumpLinks() {
  const links = Object.entries(JUMP_LINKS).map(([id, title]) => {
    const section = document.getElementById(id);
    const heading = section.querySelector("h2");
    heading.tabIndex = -1;
    const link = element("a", "", title);
    link.hidden = section.hidden;
    link.href = `#${section.id}`;
    link.addEventListener("click", (event) => {
      // Scroll without changing the address, so the Back button does not step through sections.
      event.preventDefault();
      section.scrollIntoView();
      heading.focus({ preventScroll: true });
    });
    return link;
  });
  document.getElementById("jump-links").replaceChildren(...links);
}

// Once the large title has scrolled under the header, the header shows the result instead.
new IntersectionObserver(
  ([title]) => {
    const passed = !title.isIntersecting && title.boundingClientRect.top < 100;
    document.body.classList.toggle("title-passed", passed && "band" in document.body.dataset);
  },
  { rootMargin: "-64px 0px 0px 0px" },
).observe(document.getElementById("band-title"));

export function renderResult(message, result) {
  const band = BANDS[result.risk_band];
  const title = document.getElementById("band-title");
  title.textContent = band.title;
  document.getElementById("band-lead").textContent = band.lead;
  document.getElementById("advice-title").textContent = band.advice;
  document.getElementById("brand-band").textContent = band.title;

  const types = result.scam_types.map((type) => type.replaceAll("_", " ").toLowerCase());
  const typesLine = document.getElementById("scam-types");
  typesLine.textContent = `Possible scam type: ${types.join(", ")}`;
  typesLine.hidden = types.length === 0;

  const messageView = document.getElementById("message-view");
  messageView.replaceChildren(markMessage(message, result.red_flags));

  // Strong signals go on the left and weaker ones on the right. If there is only one kind, split it in
  // half. Phones show the left list and then the right one, so this order works there too.
  const flags = [...result.red_flags].sort((a, b) => a.start - b.start);
  const strong = flags.filter((flag) => flag.severity === "strong");
  const weak = flags.filter((flag) => flag.severity !== "strong");
  const mixed = strong.length > 0 && weak.length > 0;
  const left = mixed ? strong : flags.slice(0, Math.ceil(flags.length / 2));
  const right = mixed ? weak : flags.slice(Math.ceil(flags.length / 2));
  const toItem = (flag) => reasonItem(flag, result.red_flags.indexOf(flag));
  document.getElementById("reasons-left").replaceChildren(...left.map(toItem));
  document.getElementById("reasons-right").replaceChildren(...right.map(toItem));

  const mlNote = document.getElementById("ml-note");
  mlNote.hidden = !result.ml.raised_band;

  fillList("next-steps", result.next_steps);
  fillLinks(result.links);
  fillList("uncertainty", result.uncertainty);
  showHelp(band, result);
  buildJumpLinks();
  showHelpRows();

  document.body.dataset.band = result.risk_band;
  document.getElementById("start-view").hidden = true;
  document.getElementById("result-view").hidden = false;
  messageView.scrollTop = 0;
  startReasons(result.red_flags.length);
  window.scrollTo({ top: 0, behavior: "instant" });
  // Tells screen reader users the result, and starts keyboard users at the top of it.
  title.focus({ preventScroll: true });
}

export function clearResult() {
  delete document.body.dataset.band;
  document.body.classList.remove("title-passed");
  document.getElementById("result-view").hidden = true;
  document.getElementById("message-view").replaceChildren();
  document.getElementById("start-view").hidden = false;
  window.scrollTo({ top: 0, behavior: "instant" });
}
