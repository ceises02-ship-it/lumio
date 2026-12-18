import { api } from "./api.js";

const $ = (selector) => document.querySelector(selector);
const pad = (n) => String(n).padStart(2, "0");
const keyOf = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const now = new Date();
const today = keyOf(now);
const nice = (day) => new Date(`${day}T00:00`).toLocaleDateString("en-GB", { day: "numeric", month: "short" });
const daysTo = (day) => Math.round((Date.parse(`${day}T00:00`) - Date.parse(`${today}T00:00`)) / 86400000);

const part = now.getHours() < 12 ? "morning" : now.getHours() < 18 ? "afternoon" : "evening";
$("#greeting").textContent = `Good ${part}, ${$("#greeting").dataset.name}! 👋`;

function fill(list, items, empty) {
  list.replaceChildren(...(items.length ? items : [{ text: empty }]).map((item) => {
    const li = document.createElement("li");
    const text = document.createElement("span");
    text.textContent = item.text;
    li.append(text);
    if (item.badge) {
      const badge = document.createElement("em");
      badge.textContent = item.badge;
      badge.className = item.late ? "badge late" : "badge";
      li.append(badge);
    }
    return li;
  }));
}

function due(day) {
  const n = daysTo(day);
  return n < 0 ? "Overdue" : n === 0 ? "Due today" : n === 1 ? "Due tomorrow" : `Due in ${n} days`;
}

function calendar(marks) {
  $("#cal-title").textContent = now.toLocaleDateString("en-GB", { month: "long", year: "numeric" });
  const offset = (new Date(now.getFullYear(), now.getMonth(), 1).getDay() + 6) % 7;
  const count = new Date(now.getFullYear(), now.getMonth() + 1, 0).getDate();
  const cells = "Mon Tue Wed Thu Fri Sat Sun".split(" ").map((d) => Object.assign(document.createElement("b"), { textContent: d }));
  for (let i = 0; i < offset; i++) cells.push(document.createElement("span"));
  for (let n = 1; n <= count; n++) {
    const key = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(n)}`;
    const cell = document.createElement("span");
    cell.textContent = n;
    cell.className = [key === today && "today", ...(marks[key] || [])].filter(Boolean).join(" ");
    if (marks[key]) cell.title = [...marks[key]].join(", ");
    cells.push(cell);
  }
  $("#mini").replaceChildren(...cells);
}

async function load() {
  const [assignments, events, sessions] = await Promise.all(
    [api("/assignments"), api("/events"), api("/sessions")]);
  const open = assignments.filter((a) => !a.completed);
  const upcoming = open.filter((a) => a.due_date >= today);
  const overdue = open.length - upcoming.length;
  const finished = assignments.length - open.length;
  $("#upcoming").textContent = upcoming.length;
  $("#done").textContent = `${finished}/${assignments.length}`;
  $("#done-bar").value = assignments.length ? finished / assignments.length : 0;

  const exam = events.find((e) => e.type === "exam" && `${e.day}T${e.start_time || "09:00"}` >= `${today}T${pad(now.getHours())}:${pad(now.getMinutes())}`);
  if (exam) {
    $("#exam").textContent = nice(exam.day);
    $("#exam-small").textContent = exam.title;
    $("#exam-name").textContent = `${exam.title} · ${nice(exam.day)} ${exam.start_time}`;
    const ms = Math.max(0, new Date(`${exam.day}T${exam.start_time || "09:00"}`) - now);
    $("#cd").textContent = Math.floor(ms / 86400000);
    $("#ch").textContent = Math.floor(ms / 3600000) % 24;
    $("#cm").textContent = Math.floor(ms / 60000) % 60;
    $("#count").hidden = false;
  } else {
    $("#exam").textContent = "None";
  }

  const minutes = Math.floor(sessions.filter((s) => Date.parse(s.ended_at) >= Date.now() - 7 * 86400000)
    .reduce((sum, s) => sum + s.focused_seconds, 0) / 60);
  $("#time").textContent = `${Math.floor(minutes / 60)}h ${minutes % 60}m`;

  fill($("#deadlines"), open.slice(0, 5).map((a) => ({ text: a.title, badge: due(a.due_date), late: a.due_date < today })),
    "No open assignments. Nicely done.");
  fill($("#today"), events.filter((e) => e.day === today).map((e) =>
    ({ text: `${e.start_time ? `${e.start_time}${e.end_time ? `–${e.end_time}` : ""}  ` : ""}${e.title}` })),
    "Nothing scheduled today.");

  const marks = {};
  const mark = (key, kind) => { (marks[key] ||= new Set()).add(kind); };
  sessions.forEach((s) => mark(keyOf(new Date(s.ended_at)), "study"));
  events.filter((e) => e.type === "exam").forEach((e) => mark(e.day, "exam"));
  open.forEach((a) => mark(a.due_date, "due"));
  calendar(marks);

  const total = assignments.length || 1;
  const done = (finished / total) * 100;
  const late = (overdue / total) * 100;
  $("#donut").style.background = assignments.length
    ? `conic-gradient(#8FD0A6 0 ${done}%, #E9A0A8 ${done}% ${done + late}%, #B7A8F2 ${done + late}% 100%)`
    : "var(--line)";
  $("#pct").textContent = `${Math.round(done)}%`;
  $("#lg-done").textContent = `${Math.round(done)}%`;
  $("#lg-late").textContent = `${Math.round(late)}%`;
  $("#lg-todo").textContent = assignments.length ? `${100 - Math.round(done) - Math.round(late)}%` : "0%";
}

load().catch((error) => { $("#status").textContent = `Could not load: ${error.message}`; });
