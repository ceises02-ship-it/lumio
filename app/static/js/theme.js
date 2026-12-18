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

// Offline support runs only on the live site. On this laptop it would show old files while developing.
if ("serviceWorker" in navigator) {
  if (["localhost", "127.0.0.1"].includes(location.hostname)) {
    navigator.serviceWorker.getRegistrations().then((list) => list.forEach((r) => r.unregister()));
    caches.keys().then((keys) => keys.forEach((k) => caches.delete(k)));
  } else {
    navigator.serviceWorker.register("/sw.js").catch(() => { /* the site still works without it */ });
  }
}
