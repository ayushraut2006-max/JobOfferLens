// Links each marked phrase to its reason: draws the line between them and tracks the selected one.

const SVG = "http://www.w3.org/2000/svg";
const wideScreen = window.matchMedia("(min-width: 62rem)");
const columns = document.getElementById("result-columns");
const messageView = document.getElementById("message-view");
const lines = document.getElementById("reason-lines");
const track = document.getElementById("reason-track");
const pager = document.getElementById("reason-pager");
const pagerCount = document.getElementById("reason-count");
const previousButton = document.getElementById("previous-reason");
const nextButton = document.getElementById("next-reason");
const calmMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

let flagCount = 0;
let active = null;

const allReasons = () => [...columns.querySelectorAll(".reason")];
const findReason = (flag) => columns.querySelector(`.reason[data-flag="${flag}"]`);
// A phrase can be split into several marks when it overlaps another one.
const findMarks = (flag) => [...messageView.querySelectorAll(`mark[data-flags~="${flag}"]`)];

// Phones show one reason at a time. On laptops, three or more lines would tangle, so do the same.
const oneAtATime = () => flagCount > (wideScreen.matches ? 2 : 1);

function isInside(y, box) {
  return y >= box.top - 1 && y <= box.bottom + 1;
}

function addPath(shape, reason) {
  const path = document.createElementNS(SVG, "path");
  path.setAttribute("d", shape);
  path.setAttribute("class", reason.classList.contains("strong") ? "strong" : "weak");
  lines.append(path);
}

function drawLine(flag) {
  const reason = findReason(flag);
  if (!wideScreen.matches) {
    drawPhoneLine(flag, reason);
    return;
  }
  const boxes = findMarks(flag).flatMap((mark) => [...mark.getClientRects()]);
  if (!reason || boxes.length === 0) return;

  const area = columns.getBoundingClientRect();
  const card = messageView.parentElement.getBoundingClientRect();
  const from = reason.getBoundingClientRect();
  const onLeft = from.left < card.left;
  const mark = onLeft ? boxes[0] : boxes.at(-1);
  // No line to something that is scrolled out of sight.
  if (!isInside(mark.bottom, messageView.getBoundingClientRect())) return;
  if (!isInside(from.top, reason.parentElement.getBoundingClientRect())) return;

  const startX = (onLeft ? from.right : from.left) - area.left;
  const startY = from.top + 2.5 - area.top;
  const middleX = (onLeft ? from.right + card.left : from.left + card.right) / 2 - area.left;
  const endX = (onLeft ? mark.left : mark.right) - area.left;
  const endY = mark.bottom - 1.5 - area.top;

  addPath(`M${startX} ${startY}H${middleX}V${endY}H${endX}`, reason);
}

// On phones the reason is below the message, so the line runs down the left margin.
function drawPhoneLine(flag, reason) {
  const mark = findMarks(flag).flatMap((part) => [...part.getClientRects()]).at(-1);
  if (!reason || !mark || !isInside(mark.bottom, messageView.getBoundingClientRect())) return;
  const area = columns.getBoundingClientRect();
  const markX = mark.left - area.left;
  const markY = mark.bottom - 1.5 - area.top;
  const reasonY = reason.getBoundingClientRect().top + 2.5 - area.top;
  // The cards slide under the line, so it always ends where the selected card comes to rest.
  addPath(`M${markX} ${markY}H11V${reasonY}H24`, reason);
}

function draw() {
  lines.replaceChildren();
  if (flagCount === 0) return;
  if (oneAtATime()) {
    drawLine(active);
  } else {
    for (let flag = 0; flag < flagCount; flag += 1) drawLine(flag);
  }
}

function scrollMessageTo(flag) {
  const mark = findMarks(flag)[0];
  if (!mark) return;
  const box = mark.getBoundingClientRect();
  const view = messageView.getBoundingClientRect();
  if (box.top < view.top || box.bottom > view.bottom) {
    messageView.scrollTop += box.top - view.top - view.height / 3;
  }
}

function select(flag) {
  active = flag;
  columns.classList.toggle("one-at-a-time", oneAtATime());
  for (const mark of messageView.querySelectorAll("mark")) {
    mark.classList.toggle("active", mark.dataset.flags.split(" ").includes(String(flag)));
  }
  const reasons = allReasons();
  for (const reason of reasons) {
    const selected = Number(reason.dataset.flag) === flag;
    reason.classList.toggle("active", selected);
    reason.querySelector("button").setAttribute("aria-pressed", String(selected));
  }

  const position = reasons.findIndex((reason) => Number(reason.dataset.flag) === flag);
  pager.hidden = flagCount === 0;
  pagerCount.textContent = flagCount === 0 ? "" : `Warning sign ${position + 1} of ${flagCount}`;
  previousButton.hidden = flagCount < 2;
  nextButton.hidden = flagCount < 2;
  // Not the disabled attribute: that would drop keyboard focus when the last card is reached.
  previousButton.setAttribute("aria-disabled", String(position === 0));
  nextButton.setAttribute("aria-disabled", String(position === flagCount - 1));
  draw();
}

const cardLeft = (reason) => reason.getBoundingClientRect().left - track.getBoundingClientRect().left - 24;

function slideTo(reason) {
  track.scrollBy({ left: cardLeft(reason), behavior: calmMotion.matches ? "auto" : "smooth" });
}

function step(change) {
  const reasons = allReasons();
  const position = reasons.findIndex((reason) => Number(reason.dataset.flag) === active);
  const target = reasons[position + change];
  if (target) slideTo(target);
}

// After a swipe, select the card that is closest to its resting place.
function selectVisibleCard() {
  const reasons = allReasons();
  if (wideScreen.matches || reasons.length === 0) return;
  const nearest = reasons.reduce((best, reason) =>
    Math.abs(cardLeft(reason)) < Math.abs(cardLeft(best)) ? reason : best);
  const flag = Number(nearest.dataset.flag);
  if (flag !== active) {
    scrollMessageTo(flag);
    select(flag);
  }
}

// Call after the message and the reasons are on the page.
export function startReasons(count) {
  flagCount = count;
  track.scrollLeft = 0;
  const first = columns.querySelector(".reason");
  select(first ? Number(first.dataset.flag) : null);
}

columns.addEventListener("click", (event) => {
  const button = event.target.closest(".reason button");
  if (button) {
    const flag = Number(button.closest(".reason").dataset.flag);
    scrollMessageTo(flag);
    select(flag);
    return;
  }
  const mark = event.target.closest("mark");
  if (mark) {
    const flag = Number(mark.dataset.flags.split(" ")[0]);
    if (wideScreen.matches) {
      findReason(flag).scrollIntoView({ block: "nearest" });
      select(flag);
    } else {
      slideTo(findReason(flag));
    }
  }
});

previousButton.addEventListener("click", () => step(-1));
nextButton.addEventListener("click", () => step(1));
track.addEventListener("scroll", selectVisibleCard, { passive: true });
wideScreen.addEventListener("change", () => select(active));

// Scroll events do not bubble, so listen while they travel down to the lists.
columns.addEventListener("scroll", draw, { capture: true, passive: true });
new ResizeObserver(draw).observe(columns);
document.fonts.ready.then(draw);
