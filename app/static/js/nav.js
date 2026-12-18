// The three-line button: a slide-out menu on phones, show or hide the sidebar on larger screens.
const button = document.querySelector(".menu");
const sidebar = document.querySelector(".sidebar");
const shell = document.querySelector(".shell");
const phone = window.matchMedia("(max-width: 48rem)");

function setOpen(open) {
  if (phone.matches) sidebar.classList.toggle("open", open);
  else shell.classList.toggle("collapsed", !open);
  button.setAttribute("aria-expanded", String(open));
}
const isOpen = () => (phone.matches ? sidebar.classList.contains("open") : !shell.classList.contains("collapsed"));

if (button && sidebar) {
  try { if (!phone.matches && localStorage.getItem("lumio-nav") === "closed") setOpen(false); } catch { /* ignore */ }
  if (phone.matches) button.setAttribute("aria-expanded", "false");
  button.addEventListener("click", () => {
    setOpen(!isOpen());
    try { if (!phone.matches) localStorage.setItem("lumio-nav", isOpen() ? "open" : "closed"); } catch { /* ignore */ }
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && phone.matches && isOpen()) { setOpen(false); button.focus(); }
  });
  document.addEventListener("click", (event) => {
    if (phone.matches && isOpen() && !sidebar.contains(event.target) && !button.contains(event.target)) setOpen(false);
  });
}
