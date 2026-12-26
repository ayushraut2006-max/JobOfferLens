// Phones: each help section opens as a sheet from the bottom of the screen.
// The section itself moves into the sheet and back, so there is only ever one copy of it.

const wideScreen = window.matchMedia("(min-width: 62rem)");
const rows = [...document.querySelectorAll("#help-rows button")];
const sheet = document.getElementById("sheet");
const sheetBody = document.getElementById("sheet-body");
// Keeps the section's place on the page while it is in the sheet.
const placeholder = document.createComment("open in sheet");

function openSheet(section) {
  sheet.setAttribute("aria-label", section.querySelector("h2").textContent);
  section.replaceWith(placeholder);
  sheetBody.append(section);
  sheet.showModal();
  sheet.scrollTop = 0;
}

function returnSection() {
  if (sheetBody.firstElementChild) placeholder.replaceWith(sheetBody.firstElementChild);
}

export function closeSheet() {
  sheet.close();
  // The close event comes later, and printing needs the section back now.
  returnSection();
}

// Call when the sections of a new result are ready.
export function showHelpRows() {
  for (const row of rows) row.hidden = document.getElementById(row.dataset.section).hidden;
}

for (const row of rows) {
  row.addEventListener("click", () => openSheet(document.getElementById(row.dataset.section)));
}
sheet.addEventListener("close", returnSection);
sheet.addEventListener("click", (event) => {
  // A click on the sheet element itself is a click on the dark area around its content.
  if (event.target === sheet) closeSheet();
});
document.getElementById("sheet-close").addEventListener("click", closeSheet);
wideScreen.addEventListener("change", closeSheet);
