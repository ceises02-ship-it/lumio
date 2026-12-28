import { api } from "./api.js";

const $ = (selector) => document.querySelector(selector);
const form = $("#assignment-form");
let items = [], subjects = [], editing = null;

// textContent only: user text is never treated as HTML.
function make(tag, content) {
  const element = document.createElement(tag);
  element.textContent = content;
  return element;
}

function button(label, action) {
  const b = make("button", label);
  b.type = "button";
  b.className = "button";
  b.addEventListener("click", action);
  return b;
}

function render() {
  const term = $("#search").value.toLowerCase();
  const show = $("#filter").value;
  const rows = items.filter((a) => a.title.toLowerCase().includes(term) &&
    (show === "all" || a.completed === (show === "done")));
  $("#list").replaceChildren(...rows.map((a) => {
    const li = document.createElement("li");
    li.className = `prio-${a.priority}`;
    const subject = subjects.find((s) => s.id === a.subject_id)?.name ?? "No subject";
    li.append(make("strong", a.title),
      make("p", `${subject} · due ${a.due_date} · ${a.priority} priority`),
      make("p", a.description),
      button(a.completed ? "Reopen" : "Complete",
        () => save(() => api(`/assignments/${a.id}`, { method: "PUT", body: { ...a, completed: !a.completed } }))),
      button("Edit", () => edit(a)),
      button("Delete", () => confirm(`Delete "${a.title}"?`) &&
        save(() => api(`/assignments/${a.id}`, { method: "DELETE", body: a }))));
    const actions = make("div", "", "actions");
    actions.append(...li.querySelectorAll("button"));
    li.append(actions);
    return li;
  }));
  if (!rows.length) $("#list").append(make("li", "No assignments to show."));
}

function edit(a) {
  editing = a;
  for (const key of ["title", "description", "subject_id", "due_date", "priority"]) {
    form.elements[key].value = a[key] ?? "";
  }
  $("#form-title").textContent = "Edit assignment";
  $("#editor").open = true;
  form.scrollIntoView();
}

async function load() {
  [subjects, items] = await Promise.all([api("/subjects"), api("/assignments")]);
  const chosen = form.elements.subject_id.value;
  form.elements.subject_id.replaceChildren(new Option("No subject", ""),
    ...subjects.map((s) => new Option(s.name, s.id)));
  form.elements.subject_id.value = chosen;
  renderSubjects();
  render();
}

function renderSubjects() {
  $("#subjects").replaceChildren(...subjects.map((s) => {
    const li = make("li", "");
    li.append(make("span", s.name),
      button("Rename", () => {
        const name = prompt("New name for this subject", s.name);
        if (name && name.trim()) save(() => api(`/subjects/${s.id}`, { method: "PUT", body: { ...s, name } }));
      }),
      button("Delete", () => confirm(`Delete "${s.name}"? Its assignments, events and notes are kept.`) &&
        save(() => api(`/subjects/${s.id}`, { method: "DELETE", body: s }))));
    return li;
  }));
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
    ? api(`/assignments/${editing.id}`, { method: "PUT", body: { ...editing, ...data } })
    : api("/assignments", { method: "POST", body: data }));
  if (ok) form.reset();
});
form.addEventListener("reset", () => {
  editing = null;
  $("#editor").open = false;
  $("#form-title").textContent = "New assignment";
});
$("#subject-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const target = event.target;
  const data = Object.fromEntries(new FormData(target));
  if (await save(() => api("/subjects", { method: "POST", body: data }))) target.reset();
});
$("#search").addEventListener("input", render);
$("#filter").addEventListener("change", render);
load().catch((error) => { $("#status").textContent = error.message; });
