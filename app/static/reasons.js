// Links each marked phrase to its reason: draws the line between them and tracks the selected one.

const SVG = "http://www.w3.org/2000/svg";
const wideScreen = window.matchMedia("(min-width: 62rem)");
const columns = document.getElementById("result-columns");
const messageView = document.getElementById("message-view");
const lines = document.getElementById("reason-lines");

let flagCount = 0;
let active = null;

const findReason = (flag) => columns.querySelector(`.reason[data-flag="${flag}"]`);
// A phrase can be split into several marks when it overlaps another one.
const findMarks = (flag) => [...messageView.querySelectorAll(`mark[data-flags~="${flag}"]`)];

// With three or more signs the lines would tangle, so only the selected one is shown.
const oneAtATime = () => flagCount > 2;

function isInside(y, box) {
  return y >= box.top - 1 && y <= box.bottom + 1;
}

function drawLine(flag) {
  const reason = findReason(flag);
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

  const path = document.createElementNS(SVG, "path");
  path.setAttribute("d", `M${startX} ${startY}H${middleX}V${endY}H${endX}`);
  path.setAttribute("class", reason.classList.contains("strong") ? "strong" : "weak");
  lines.append(path);
}

function draw() {
  lines.replaceChildren();
  if (!wideScreen.matches || flagCount === 0) return;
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
  for (const reason of columns.querySelectorAll(".reason")) {
    const selected = Number(reason.dataset.flag) === flag;
    reason.classList.toggle("active", selected);
    reason.querySelector("button").setAttribute("aria-pressed", String(selected));
  }
  draw();
}

// Call after the message and the reasons are on the page.
export function startReasons(count) {
  flagCount = count;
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
    findReason(flag).scrollIntoView({ block: "nearest" });
    select(flag);
  }
});

// Scroll events do not bubble, so listen while they travel down to the lists.
columns.addEventListener("scroll", draw, { capture: true, passive: true });
new ResizeObserver(draw).observe(columns);
document.fonts.ready.then(draw);
