// Marks the risky words and links each one to its reason: draws the line between them and tracks the
// selected one. Message text is only ever added as text, never as HTML.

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

export function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

// Returns the message as text with <mark> around the evidence. Positions from the API count whole
// characters, as Python does, so split the same way: JavaScript would count an emoji as two.
// Each mark lists the flags it belongs to, as positions in the flags array. Practice marks only some of them.
export function markMessage(message, flags, shown = flags) {
  const characters = Array.from(message);
  const valid = shown.filter((flag) => characters.slice(flag.start, flag.end).join("") === flag.evidence);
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
  path.dataset.flag = reason.dataset.flag;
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
    for (const reason of allReasons()) drawLine(reason.dataset.flag);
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

// The opening animation. Choosing a reason, swiping or printing skips to its end.
let opening = [];
function finishOpening() {
  for (const animation of opening) animation.finish();
  opening = [];
}

function select(flag) {
  finishOpening();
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

// During a swipe the line is hidden. Once the cards stop, it grows out of the new phrase.
let swipeEnd = 0;
function followSwipe() {
  // Showing a new result or a new reason also counts as scrolling, but then its card is already in place.
  const card = findReason(active);
  const inPlace = card && Math.abs(cardLeft(card)) <= 2;
  if (inPlace && !columns.classList.contains("swiping")) return;
  columns.classList.add("swiping");
  finishOpening();
  selectVisibleCard();
  clearTimeout(swipeEnd);
  swipeEnd = setTimeout(endSwipe, 120);
}

function endSwipe() {
  const card = findReason(active);
  // A finger can hold the cards still halfway, so wait until the card is in place or no longer on the page.
  if (!wideScreen.matches && card?.offsetWidth > 0 && Math.abs(cardLeft(card)) > 2) {
    swipeEnd = setTimeout(endSwipe, 120);
    return;
  }
  columns.classList.remove("swiping");
  if (!calmMotion.matches && lines.children.length > 0) {
    lines.animate({ clipPath: lineReveal() }, { duration: 250 });
  }
}

// Selects the card that is closest to its resting place.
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

// Where the lines start to appear (at the marks) and where they end (at the reasons), as clip shapes.
function lineReveal() {
  const boxes = [...lines.children].map((path) => path.getBBox());
  const { clientWidth: width, clientHeight: height } = columns;
  if (!wideScreen.matches) {
    const [box] = boxes;
    return [`inset(0 0 ${height - box.y - 2}px)`, `inset(0 0 ${height - box.y - box.height - 2}px)`];
  }
  const cardLeft = messageView.parentElement.offsetLeft;
  const left = boxes.filter((box) => box.x < cardLeft);
  const right = boxes.filter((box) => box.x >= cardLeft);
  let leftMark = left[0] ? left[0].x + left[0].width : right[0].x;
  let rightMark = right[0] ? right[0].x : leftMark;
  // The lines can pass each other. Then both start halfway.
  if (leftMark > rightMark) leftMark = rightMark = (leftMark + rightMark) / 2;
  const leftEnd = left[0]?.x ?? leftMark;
  const rightEnd = right[0] ? right[0].x + right[0].width : rightMark;
  return [`inset(0 ${width - rightMark}px 0 ${leftMark}px)`, `inset(0 ${width - rightEnd}px 0 ${leftEnd}px)`];
}

// In reading order, color fills each marked phrase from left to right. Then the lines grow out of the
// message, and each reason opens the moment its line arrives, so the movement never pauses.
// Parts are uncovered, not moved, so the lines always end in the right place.
// With "latest", only the reason that was just found moves.
function playReasons(latest = null) {
  const all = latest === null;
  const marks = all ? [...messageView.querySelectorAll("mark")] : findMarks(latest);
  if (calmMotion.matches || marks.length === 0) return;
  const play = (part, frames, delay, duration, easing) =>
    opening.push(part.animate(frames, { delay, duration, easing, fill: "backwards" }));
  // Many marks follow each other faster, so nobody waits long.
  const gap = Math.min(150, 600 / marks.length);
  // A whole message first gets time to glide into place.
  const markStart = (place) => (all ? 200 : 0) + place * gap;

  marks.forEach((mark, place) => {
    const color = getComputedStyle(mark).backgroundColor;
    const fill = {
      backgroundColor: "transparent",
      backgroundImage: `linear-gradient(${color}, ${color})`,
      backgroundRepeat: "no-repeat",
    };
    play(mark, [
      { ...fill, backgroundSize: "0% 100%", borderColor: "transparent" },
      { ...fill, backgroundSize: "100% 100%" },
    ], markStart(place), 350, "ease-out");
  });

  const reasons = allReasons().filter((reason) => all || Number(reason.dataset.flag) === latest);
  const joined = oneAtATime() ? [active] : reasons.map((reason) => reason.dataset.flag);
  const lineStart = 200 + Math.max(...joined.map((flag) => markStart(marks.indexOf(findMarks(flag)[0]))));
  const lineEnd = lineStart + 250;
  if (all || lines.children.length === 1) {
    if (lines.children.length > 0) play(lines, { clipPath: lineReveal() }, lineStart, 250, "linear");
  } else {
    // The older line must not disappear, so only the new one fades in.
    const line = lines.querySelector(`[data-flag="${latest}"]`);
    if (line) play(line, { opacity: [0, 1] }, lineStart, 250, "linear");
  }

  reasons.forEach((reason, place) => {
    const fromRight = wideScreen.matches && reason.parentElement.id === "reasons-left";
    const clipPath = [fromRight ? "inset(0 0 0 100%)" : "inset(0 100% 0 0)", "inset(0)"];
    play(reason, { clipPath }, lineEnd + (oneAtATime() ? place * gap : 0), 350, "ease-out");
  });
}

// Shows the marked message with the reasons for the flags in "shown". Call it once the page is visible.
// Practice adds reasons one by one: "latest" is the position of the new flag, which is then selected.
export function showReasons(content, flags, shown = flags, latest = null) {
  messageView.replaceChildren(content);
  messageView.scrollTop = 0;

  // Strong signals go on the left and weaker ones on the right. If there is only one kind, split it in
  // half. Phones show the left list and then the right one, so this order works there too.
  // All flags decide the sides, so a reason stays where it is when Practice adds another.
  const sorted = [...flags].sort((a, b) => a.start - b.start);
  const strong = sorted.filter((flag) => flag.severity === "strong");
  const weak = sorted.filter((flag) => flag.severity !== "strong");
  const mixed = strong.length > 0 && weak.length > 0;
  const left = mixed ? strong : sorted.slice(0, Math.ceil(sorted.length / 2));
  const right = mixed ? weak : sorted.slice(Math.ceil(sorted.length / 2));
  const toItems = (side) =>
    side.filter((flag) => shown.includes(flag)).map((flag) => reasonItem(flag, flags.indexOf(flag)));
  document.getElementById("reasons-left").replaceChildren(...toItems(left));
  document.getElementById("reasons-right").replaceChildren(...toItems(right));

  flagCount = shown.length;
  clearTimeout(swipeEnd);
  columns.classList.remove("swiping");
  track.scrollLeft = 0;
  if (latest === null) {
    const first = columns.querySelector(".reason");
    select(first ? Number(first.dataset.flag) : null);
    playReasons();
  } else {
    select(latest);
    if (!wideScreen.matches) track.scrollLeft = cardLeft(findReason(latest));
    playReasons(latest);
  }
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
track.addEventListener("scroll", followSwipe, { passive: true });
// A page printed straight away must not miss anything that is still fading in.
window.addEventListener("beforeprint", () => {
  for (const animation of document.getAnimations()) animation.finish();
});
wideScreen.addEventListener("change", () => select(active));

// Scroll events do not bubble, so listen while they travel down to the lists.
columns.addEventListener("scroll", draw, { capture: true, passive: true });
new ResizeObserver(draw).observe(columns);
document.fonts.ready.then(draw);
