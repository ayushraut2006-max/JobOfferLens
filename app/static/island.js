// The menu at the top of every page: a highlight that follows the cursor, and a soft fade between pages.

const island = document.getElementById("island");
const menu = island.querySelector(".main-nav");
const links = [...menu.querySelectorAll("a")];
const currentLink = menu.querySelector("[aria-current]");
const calmMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

const highlight = document.createElement("span");
highlight.className = "nav-highlight";
menu.prepend(highlight);

function highlightLink(link) {
  highlight.style.width = `${link.offsetWidth}px`;
  highlight.style.transform = `translateX(${link.offsetLeft}px)`;
}

// Each page opens with the highlight already on its own link. It slides only when the visitor moves it.
function placeHighlight() {
  highlight.style.transition = "none";
  highlightLink(currentLink);
  // Reading the width applies the new place before sliding is switched on again.
  void highlight.offsetWidth;
  highlight.style.transition = "";
}

function measure() {
  const last = links.at(-1);
  island.style.setProperty("--menu-width", `${last.offsetLeft + last.offsetWidth}px`);
  placeHighlight();
}

measure();
// Links change size when the font arrives and on other screen sizes.
const sizes = new ResizeObserver(measure);
for (const link of links) {
  sizes.observe(link);
  link.addEventListener("pointerenter", () => highlightLink(link));
  link.addEventListener("focus", () => highlightLink(link));
}
menu.addEventListener("pointerleave", () => highlightLink(currentLink));
menu.addEventListener("focusout", () => highlightLink(currentLink));

// On phones the island can show only the result. Then a tap on it opens the menu.
island.querySelector(".brand").addEventListener("click", (event) => {
  if (menu.offsetWidth > 0) return;
  event.preventDefault();
  island.classList.add("menu-open");
});
document.addEventListener("pointerdown", (event) => {
  if (!island.contains(event.target)) island.classList.remove("menu-open");
});

function bringBack() {
  document.body.classList.remove("leaving");
  placeHighlight();
}

// The old page fades out before the next one opens. Without this script, links open at once.
let leaving = 0;
document.addEventListener("click", (event) => {
  const link = event.target.closest("a[href]");
  const newTab = event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || link?.target;
  if (!link || newTab || event.defaultPrevented || calmMotion.matches) return;
  if (link.origin !== location.origin || link.pathname === location.pathname) return;
  event.preventDefault();
  if (menu.contains(link)) highlightLink(link);
  document.body.classList.add("leaving");
  // A double click must not load the page twice.
  clearTimeout(leaving);
  leaving = setTimeout(() => {
    location.href = link.href;
    // If loading is stopped or very slow, bring this page back instead of leaving it empty.
    leaving = setTimeout(bringBack, 3000);
  }, 280);
});

// The Back button can bring back a page exactly as it was left: faded out, with the highlight on another link.
window.addEventListener("pageshow", (event) => {
  if (event.persisted) bringBack();
});
