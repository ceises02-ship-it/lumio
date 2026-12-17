// Runs before the page is drawn, so the chosen theme does not flash.
(() => {
  let theme = "system";
  try { theme = localStorage.getItem("lumio-theme") || "system"; } catch { /* use device */ }
  document.documentElement.dataset.theme = theme;
  document.addEventListener("DOMContentLoaded", () => {
    const select = document.querySelector("#theme");
    if (!select) return;
    select.value = theme;
    select.addEventListener("change", () => {
      theme = select.value;
      document.documentElement.dataset.theme = theme;
      try { localStorage.setItem("lumio-theme", theme); } catch { /* not remembered */ }
    });
  });
})();

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/sw.js").catch(() => { /* the site still works without it */ });
}
