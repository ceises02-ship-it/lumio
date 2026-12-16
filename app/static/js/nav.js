// Mobile menu: open with the button; close with the button, Escape or an outside tap.
const button = document.querySelector(".menu");
const sidebar = document.querySelector(".sidebar");

function setOpen(open) {
  sidebar.classList.toggle("open", open);
  button.setAttribute("aria-expanded", String(open));
  button.textContent = open ? "Close" : "Menu";
}

if (button && sidebar) {
  button.addEventListener("click", () => setOpen(!sidebar.classList.contains("open")));
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && sidebar.classList.contains("open")) {
      setOpen(false);
      button.focus();
    }
  });
  document.addEventListener("click", (event) => {
    if (!sidebar.contains(event.target) && !button.contains(event.target)) setOpen(false);
  });
}
