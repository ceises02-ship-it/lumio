// The notification bell: due reminders, deadlines and exams, on every page.
import { api } from "./api.js";

const bell = document.querySelector("#bell");
const panel = document.querySelector("#notes-panel");
const list = document.querySelector("#notes-list");
const badge = document.querySelector("#bell-count");
const pad = (n) => String(n).padStart(2, "0");
const keyOf = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const daysTo = (day) => Math.round((Date.parse(`${day}T00:00`) - Date.parse(`${keyOf(new Date())}T00:00`)) / 86400000);
const when = (n) => (n < 0 ? "is overdue" : n === 0 ? "is due today" : n === 1 ? "is due tomorrow" : `is due in ${n} days`);

function row(text, href, onDismiss) {
  const li = document.createElement("li");
  const link = document.createElement("a");
  link.textContent = text;
  link.href = href;
  li.append(link);
  if (onDismiss) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = "Dismiss";
    b.addEventListener("click", onDismiss);
    li.append(b);
  }
  return li;
}

async function check() {
  try {
    const [reminders, assignments, events] = await Promise.all(
      [api("/reminders"), api("/assignments"), api("/events")]);
    const items = [
      ...reminders.filter((r) => new Date(r.remind_at) <= new Date()).map((r) =>
        row(r.title, "/reminders", async () => { await api(`/reminders/${r.id}`, { method: "DELETE", body: r }); check(); })),
      ...assignments.filter((a) => !a.completed && daysTo(a.due_date) <= 2)
        .sort((a, b) => a.due_date.localeCompare(b.due_date))
        .map((a) => row(`${a.title} ${when(daysTo(a.due_date))}`, "/assignments")),
      ...events.filter((e) => e.type === "exam" && daysTo(e.day) >= 0 && daysTo(e.day) <= 3)
        .map((e) => row(`${e.title} ${daysTo(e.day) === 0 ? "is today" : `is in ${daysTo(e.day)} day(s)`}`, "/calendar")),
    ];
    if (!items.length) {
      const empty = document.createElement("li");
      empty.textContent = "You’re all caught up.";
      items.push(empty);
    } else {
      badge.textContent = items.length;
    }
    badge.hidden = items.length === 0 || items[0].textContent === "You’re all caught up.";
    list.replaceChildren(...items);
  } catch { /* offline: try again next minute */ }
}

function toggle(open) {
  panel.hidden = !open;
  bell.setAttribute("aria-expanded", String(open));
}
bell.addEventListener("click", () => toggle(panel.hidden));
document.addEventListener("keydown", (event) => { if (event.key === "Escape" && !panel.hidden) { toggle(false); bell.focus(); } });
document.addEventListener("click", (event) => { if (!event.target.closest(".bell-wrap")) toggle(false); });

setTimeout(check, 1500); // let the page load its own data first
setInterval(check, 60000);
