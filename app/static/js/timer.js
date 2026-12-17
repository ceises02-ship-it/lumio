import { api } from "./api.js";

const $ = (selector) => document.querySelector(selector);
const setup = $("#setup");
const key = `lumio-timer-${$(".timer").dataset.user}`;
let subjects = [], sending = false;

// State lives in this browser, so a refresh does not lose a running timer.
const read = (name, fallback) => {
  try { return JSON.parse(localStorage.getItem(name)) ?? fallback; } catch { return fallback; }
};
const write = (name, value) => {
  try { localStorage.setItem(name, JSON.stringify(value)); }
  catch { $("#status").textContent = "This browser cannot store the timer."; }
};
let state = read(key, null);
if (state && !(state.total > 0)) state = null; // discard a broken saved timer

const limit = (input) => Math.min(Math.max(Math.round(Number(input.value)) || 1, 1), Number(input.max));
function chosenMinutes() {
  const f = setup.elements;
  return f.duration.value === "custom" ? limit(f.custom) : Number(f.duration.value);
}

function create(phase, seconds) {
  return { phase, total: seconds, left: seconds, endsAt: null, id: crypto.randomUUID(),
    startedAt: null, subject_id: setup.elements.subject_id.value };
}
const current = () => state ?? create("focus", chosenMinutes() * 60);
// Time left comes from the clock, not from counting ticks.
const left = (s) => s.endsAt ? Math.max(0, Math.ceil((s.endsAt - Date.now()) / 1000)) : s.left;

function store(next) {
  state = next;
  write(key, state);
  show();
}

function queue(s, seconds, endedMs) {
  if (s.phase !== "focus" || seconds < 1) return;
  const pending = read(`${key}-pending`, []).filter((p) => p.id !== s.id);
  pending.push({ id: s.id, subject_id: s.subject_id, focused_seconds: seconds,
    started_at: new Date(s.startedAt).toISOString(), ended_at: new Date(endedMs).toISOString() });
  write(`${key}-pending`, pending);
  send();
}

// Unsent sessions stay in the queue until the server confirms them.
async function send() {
  if (sending) return;
  sending = true;
  try {
    for (const item of read(`${key}-pending`, [])) {
      await api("/sessions", { method: "POST", body: item });
      write(`${key}-pending`, read(`${key}-pending`, []).filter((p) => p.id !== item.id));
      $("#status").textContent = "Session saved";
    }
    await history();
  } catch (error) {
    $("#status").textContent = `Not saved yet, will retry: ${error.message}`;
  }
  sending = false;
}

function complete() {
  const done = state;
  queue(done, done.total, done.endsAt);
  if (done.phase === "break") return store(null);
  const rest = create("break", limit(setup.elements.rest) * 60);
  if (setup.elements.auto.checked) rest.endsAt = done.endsAt + rest.total * 1000;
  store(rest);
}

function show() {
  setup.elements.custom.disabled = setup.elements.duration.value !== "custom";
  const s = current();
  const seconds = left(s);
  const text = `${String(Math.floor(seconds / 60)).padStart(2, "0")}:${String(seconds % 60).padStart(2, "0")}`;
  $("#phase").textContent = s.phase === "focus" ? "Focus" : "Break";
  $("#clock").textContent = text;
  const grown = 1 - seconds / s.total;
  $("#bar").value = grown;
  // SVG elements have no .hidden property, so toggle the attribute.
  $("#plant").toggleAttribute("hidden", s.phase !== "focus");
  $("#cup").toggleAttribute("hidden", s.phase === "focus");
  $("#stem").style.strokeDashoffset = 0.9 * (1 - grown);
  for (const leaf of document.querySelectorAll(".leaf")) {
    leaf.style.opacity = grown >= Number(leaf.dataset.at) ? 1 : 0;
  }
  // The coffee is drunk during the break.
  $("#coffee").setAttribute("y", 78 + 60 * grown);
  $("#coffee").setAttribute("height", 60 * (1 - grown));
  $("#toggle").textContent = s.endsAt ? "Pause" : s.left < s.total ? "Resume" : "Start";
  $("#finish").hidden = !(state && s.phase === "focus");
  document.title = s.endsAt ? `${text} · Lumio` : "Study Timer · Lumio";
}

$("#toggle").addEventListener("click", () => {
  const s = current();
  if (s.endsAt) return store({ ...s, left: left(s), endsAt: null });
  store({ ...s, startedAt: s.startedAt ?? Date.now(), endsAt: Date.now() + s.left * 1000 });
});
$("#finish").addEventListener("click", () => {
  queue(state, state.total - left(state), Date.now());
  store(null);
});
$("#reset").addEventListener("click", () => store(null));
setup.addEventListener("input", show);
setup.addEventListener("submit", (event) => event.preventDefault());

async function history() {
  const sessions = await api("/sessions");
  const minutes = Math.floor(sessions.reduce((sum, s) => sum + s.focused_seconds, 0) / 60);
  $("#total").textContent = `Total study time: ${Math.floor(minutes / 60)}h ${minutes % 60}m`;
  $("#list").replaceChildren(...sessions.slice(0, 10).map((s) => {
    const li = document.createElement("li");
    const subject = subjects.find((x) => x.id === s.subject_id)?.name ?? "No subject";
    li.textContent = `${new Date(s.ended_at).toLocaleString("en-GB")} · ${subject} · ${Math.round(s.focused_seconds / 60)} min`;
    return li;
  }));
}

setInterval(() => {
  state = read(key, state); // picks up changes made in another tab
  if (state?.endsAt && left(state) === 0) complete();
  else show();
}, 500);
window.addEventListener("online", send);

async function start() {
  subjects = await api("/subjects");
  setup.elements.subject_id.replaceChildren(new Option("No subject", ""),
    ...subjects.map((s) => new Option(s.name, s.id)));
  await send();
}
show();
start().catch((error) => { $("#status").textContent = error.message; });
