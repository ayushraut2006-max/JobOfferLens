// Shows an analysis. Message text is only ever added as text, never as HTML.

import { showHelp } from "./help.js";
import { startReasons } from "./reasons.js";
import { showHelpRows } from "./sheet.js";

const BANDS = {
  HIGH_RISK: {
    title: "High risk",
    lead: "Strong warning signs were found. Do not pay or share anything until you have checked independently.",
  },
  SUSPICIOUS_VERIFY: {
    title: "Verify first",
    lead: "Some warning signs were found. Check the employer yourself before you reply or share anything.",
  },
  NO_CLEAR_SCAM_SIGNALS: {
    title: "No clear scam signals",
    lead: "We found no clear warning signs. This does not prove that the job is real.",
  },
  NOT_JOB_RELATED: {
    title: "Not a job message",
    lead: "This tool only checks job messages, so we did not look for scam signs here.",
  },
  UNSUPPORTED_LANGUAGE: {
    title: "English only",
    lead: "We can only check messages written in English, so this one was not checked.",
  },
  TOO_SHORT: {
    title: "Too short to check",
    lead: "There is not enough text to check. Paste the full message if you have it.",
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
    element("p", "reason-quote", `\u201c${flag.evidence}\u201d`),
    element("p", "", flag.explanation),
  );
  return item;
}

function fillList(id, lines) {
  document.getElementById(id).replaceChildren(...lines.map((line) => element("li", "", line)));
  document.getElementById(`${id}-section`).hidden = lines.length === 0;
}

// Lists whichever sections this result has, so new sections get a link without changes here.
function buildJumpLinks() {
  const links = [...document.querySelectorAll("#after-result > section:not([hidden])")].map((section) => {
    const heading = section.querySelector("h2");
    heading.tabIndex = -1;
    const link = element("a", "", heading.textContent);
    link.href = `#${section.id}`;
    link.addEventListener("click", (event) => {
      // Scroll without changing the address, so the Back button does not step through sections.
      event.preventDefault();
      section.scrollIntoView();
      heading.focus({ preventScroll: true });
    });
    return link;
  });
  const nav = document.getElementById("jump-links");
  nav.replaceChildren(...links);
  nav.hidden = links.length === 0;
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
  title.style.setProperty("--characters", band.title.length);
  document.getElementById("band-lead").textContent = band.lead;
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
