// Shows an analysis.

import { showHelp } from "./help.js";
import { element, markMessage, showReasons } from "./reasons.js";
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

// Used when only our text model gave the warning, so there are no marked words to point at.
const RAISED_LEAD =
  "The wording is similar to known scam messages. Check the employer yourself before you reply or share anything.";

// The start of each next step that stands out. Advice that does not match is shown plain.
const KEY_WORDS =
  /^(?:Do not \w+|Never \w+|Keep a screenshot|Find the company's phone number|Look for this (?:job|vacancy)|Check again|Treat this as high risk|Ask (?:the embassy|someone you trust)|Stop|Paste the whole message)\b/;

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
  const band = { ...BANDS[result.risk_band] };
  if (result.ml.raised_band) band.lead = RAISED_LEAD;
  const title = document.getElementById("band-title");
  title.textContent = band.title;
  document.getElementById("band-lead").textContent = band.lead;
  document.getElementById("advice-title").textContent = band.advice;
  document.getElementById("brand-band").textContent = band.title;

  const types = result.scam_types.map((type) => type.replaceAll("_", " ").toLowerCase());
  const typesLine = document.getElementById("scam-types");
  typesLine.textContent = `Possible scam type: ${types.join(", ")}`;
  typesLine.hidden = types.length === 0;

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
  showReasons(markMessage(message, result.red_flags), result.red_flags);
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
