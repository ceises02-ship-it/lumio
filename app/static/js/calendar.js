import { api } from "./api.js";

const $ = (selector) => document.querySelector(selector);
const form = $("#event-form");
const pad = (n) => String(n).padStart(2, "0");
const iso = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const names = { exam: "Exam", class: "Class", study: "Study", other: "Other", due: "Due" };
let events = [], deadlines = [], editing = null;
let selected = iso(new Date());
let month = new Date(new Date().getFullYear(), new Date().getMonth(), 1);

function make(tag, content = "", className = "") {
  const element = document.createElement(tag);
  element.textContent = content;
  element.className = className;
  return element;
}

function button(label, action) {
  const b = make("button", label, "button");
  b.type = "button";
  b.addEventListener("click", action);
  return b;
}

const itemsOn = (day) => [
  ...events.filter((e) => e.day === day),
  ...deadlines.filter((a) => a.due_date === day && !a.completed)
    .map((a) => ({ title: a.title, type: "due", deadline: true })),
];

function render() {
  $("#month").textContent = month.toLocaleDateString("en-GB", { month: "long", year: "numeric" });
  const offset = (month.getDay() + 6) % 7; // weeks start on Monday
  const count = new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate();
  const cells = Array.from({ length: offset }, () => make("span"));
  for (let n = 1; n <= count; n++) {
    const day = iso(new Date(month.getFullYear(), month.getMonth(), n));
    const items = itemsOn(day);
    const cell = make("button", "", "day");
    cell.type = "button";
    cell.setAttribute("aria-label", `${day}, ${items.length} item(s)`);
    cell.setAttribute("aria-pressed", String(day === selected));
    cell.append(make("b", n), ...items.slice(0, 2).map((i) => make("span", names[i.type], `tag ${i.type}`)));
    if (items.length > 2) cell.append(make("span", `+${items.length - 2}`));
    cell.addEventListener("click", () => {
      selected = day;
      form.elements.day.value = day;
      render();
    });
    cells.push(cell);
  }
  $("#days").replaceChildren(...cells);

  $("#day-title").textContent = new Date(`${selected}T00:00`).toLocaleDateString("en-GB",
    { weekday: "long", day: "numeric", month: "long", year: "numeric" });
  $("#list").replaceChildren(...itemsOn(selected).map((i) => {
    const li = make("li");
    const time = [i.start_time, i.end_time].filter(Boolean).join(" to ");
    li.append(make("strong", i.title), make("p", `${names[i.type]} ${time}`));
    if (!i.deadline) li.append(button("Edit", () => edit(i)),
      button("Delete", () => confirm(`Delete "${i.title}"?`) &&
        save(() => api(`/events/${i.id}`, { method: "DELETE", body: i }))));
    const actions = make("div", "", "actions");
    actions.append(...li.querySelectorAll("button"));
    if (actions.children.length) li.append(actions);
    return li;
  }));
  if (!itemsOn(selected).length) $("#list").append(make("li", "Nothing on this day."));
}

function edit(item) {
  editing = item;
  for (const key of ["title", "type", "subject_id", "day", "start_time", "end_time"]) {
    form.elements[key].value = item[key] ?? "";
  }
  $("#form-title").textContent = "Edit event";
  $("#editor").open = true;
  form.scrollIntoView();
}

async function load() {
  let subjects;
  [subjects, events, deadlines] = await Promise.all(
    [api("/subjects"), api("/events"), api("/assignments")]);
  form.elements.subject_id.replaceChildren(new Option("No subject", ""),
    ...subjects.map((s) => new Option(s.name, s.id)));
  render();
}

async function save(request) {
  $("#status").textContent = "Saving…";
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

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(form));
  const ok = await save(() => editing
    ? api(`/events/${editing.id}`, { method: "PUT", body: { ...editing, ...data } })
    : api("/events", { method: "POST", body: data }));
  if (ok) {
    selected = data.day;
    month = new Date(`${data.day.slice(0, 7)}-01T00:00`);
    form.reset();
    render();
  }
});
form.addEventListener("reset", () => {
  editing = null;
  $("#editor").open = false;
  $("#form-title").textContent = "New event";
});
function move(step) {
  month = new Date(month.getFullYear(), month.getMonth() + step, 1);
  render();
}
$("#prev").addEventListener("click", () => move(-1));
$("#next").addEventListener("click", () => move(1));
$("#weekdays").append(..."Mon Tue Wed Thu Fri Sat Sun".split(" ").map((d) => make("span", d)));
load().catch((error) => { $("#status").textContent = error.message; });
