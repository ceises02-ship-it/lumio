import { api } from "./api.js";

const $ = (selector) => document.querySelector(selector);
const pad = (n) => String(n).padStart(2, "0");
const now = new Date();
const today = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
const nice = (day) => new Date(`${day}T00:00`).toLocaleDateString("en-GB", { day: "numeric", month: "short" });

const hour = now.getHours();
const part = hour < 12 ? "morning" : hour < 18 ? "afternoon" : "evening";
$("#greeting").textContent = `Good ${part}, ${$("#greeting").dataset.name} 👋`;

function fill(list, rows, empty) {
  list.replaceChildren(...(rows.length ? rows : [empty]).map((content) => {
    const li = document.createElement("li");
    li.textContent = content;
    return li;
  }));
}

async function load() {
  const [assignments, events, sessions] = await Promise.all(
    [api("/assignments"), api("/events"), api("/sessions")]);
  const open = assignments.filter((a) => !a.completed);
  $("#upcoming").textContent = open.filter((a) => a.due_date >= today).length;
  $("#done").textContent = `${assignments.length - open.length}/${assignments.length}`;

  const exam = events.find((e) => e.type === "exam" && e.day >= today);
  $("#exam").textContent = exam ? nice(exam.day) : "None";
  if (exam) {
    const days = Math.round((Date.parse(exam.day) - Date.parse(today)) / 86400000);
    $("#countdown").textContent = `${exam.title} · ${days === 0 ? "today" : `in ${days} day(s)`}`;
  }

  const weekAgo = Date.now() - 7 * 86400000;
  const minutes = Math.floor(sessions.filter((s) => Date.parse(s.ended_at) >= weekAgo)
    .reduce((sum, s) => sum + s.focused_seconds, 0) / 60);
  $("#time").textContent = `${Math.floor(minutes / 60)}h ${minutes % 60}m`;

  fill($("#deadlines"), open.slice(0, 5).map((a) =>
    `${a.title} · ${a.due_date < today ? "overdue since" : "due"} ${nice(a.due_date)}`),
    "No open assignments. Nicely done.");
  fill($("#today"), events.filter((e) => e.day === today).map((e) =>
    `${e.start_time || "All day"} · ${e.title}`), "Nothing scheduled today.");
}

load().catch((error) => { $("#status").textContent = `Could not load: ${error.message}`; });
