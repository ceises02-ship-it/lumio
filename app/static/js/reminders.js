import { api } from "./api.js";

const $ = (selector) => document.querySelector(selector);
const row = (content) => {
  const li = document.createElement("li");
  li.textContent = content;
  return li;
};
const localDay = (d) => d.toLocaleDateString("en-CA"); // YYYY-MM-DD

async function load() {
  const [reminders, assignments, events] = await Promise.all(
    [api("/reminders"), api("/assignments"), api("/events")]);
  $("#list").replaceChildren(...reminders.map((r) => {
    const li = row(`${r.title} · ${new Date(r.remind_at).toLocaleString("en-GB")} `);
    const done = document.createElement("button");
    done.className = "button";
    done.textContent = "Dismiss";
    done.addEventListener("click", () => save(() => api(`/reminders/${r.id}`, { method: "DELETE", body: r })));
    li.append(done);
    return li;
  }));
  if (!reminders.length) $("#list").append(row("No reminders yet."));

  const limit = new Date();
  limit.setDate(limit.getDate() + 3);
  const inRange = (day) => day >= localDay(new Date()) && day <= localDay(limit);
  const soon = [
    ...assignments.filter((a) => !a.completed && inRange(a.due_date)).map((a) => `📝 ${a.title} due ${a.due_date}`),
    ...events.filter((e) => inRange(e.day)).map((e) => `📅 ${e.title} on ${e.day} ${e.start_time}`)];
  $("#soon").replaceChildren(...(soon.length ? soon : ["Nothing in the next 3 days."]).map(row));
}

async function save(request) {
  try {
    await request();
    await load();
    $("#status").textContent = "Saved";
    return true;
  } catch (error) {
    $("#status").textContent = `Could not save: ${error.message}`;
    return false;
  }
}

$("#reminder-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target;
  const data = Object.fromEntries(new FormData(form));
  if (await save(() => api("/reminders", { method: "POST", body: data }))) {
    form.reset();
    form.closest("details").open = false;
  }
});
load().catch((error) => { $("#status").textContent = error.message; });
