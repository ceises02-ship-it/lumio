// Shows due reminders on every page while Lumio is open.
import { api } from "./api.js";

const notice = document.querySelector("#notice");
async function check() {
  try {
    const due = (await api("/reminders")).filter((r) => new Date(r.remind_at) <= new Date());
    notice.hidden = !due.length;
    notice.textContent = `🔔 ${due.map((r) => r.title).join(", ")}`;
  } catch { /* offline: try again next minute */ }
}
setTimeout(check, 3000); // let the page load its own data first
setInterval(check, 60000);
