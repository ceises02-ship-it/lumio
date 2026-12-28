import { api } from "./api.js";

const $ = (selector) => document.querySelector(selector);
const form = $("#note-form");
let notes = [], subjects = [], editing = null;

function make(tag, content, className = "") {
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

function render() {
  const term = $("#search").value.toLowerCase();
  const rows = notes.filter((n) => `${n.title} ${n.body}`.toLowerCase().includes(term));
  $("#list").replaceChildren(...rows.map((n) => {
    const li = make("li", "");
    const subject = subjects.find((s) => s.id === n.subject_id)?.name ?? "General";
    li.append(make("strong", n.title), make("p", `${subject} · ${n.month}`),
      make("p", n.body, "note-body"),
      button("Edit", () => {
        editing = n;
        for (const key of ["title", "subject_id", "month", "body"]) form.elements[key].value = n[key] ?? "";
        $("#editor").open = true;
        $("#editor").scrollIntoView();
      }),
      button("Delete", () => confirm(`Delete "${n.title}"?`) &&
        save(() => api(`/notes/${n.id}`, { method: "DELETE", body: n }))));
    const actions = make("div", "", "actions");
    actions.append(...li.querySelectorAll("button"));
    li.append(actions);
    return li;
  }));
  if (!rows.length) $("#list").append(make("li", "No notes to show."));
}

async function load() {
  [subjects, notes] = await Promise.all([api("/subjects"), api("/notes")]);
  const chosen = form.elements.subject_id.value;
  form.elements.subject_id.replaceChildren(new Option("General", ""),
    ...subjects.map((s) => new Option(s.name, s.id)));
  form.elements.subject_id.value = chosen;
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

function thisMonth() {
  const now = new Date();
  form.elements.month.value = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}`;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(form));
  const ok = await save(() => editing
    ? api(`/notes/${editing.id}`, { method: "PUT", body: { ...editing, ...data } })
    : api("/notes", { method: "POST", body: data }));
  if (ok) form.reset();
});
form.addEventListener("reset", () => {
  editing = null;
  $("#editor").open = false;
  setTimeout(thisMonth); // after the browser has cleared the fields
});
$("#search").addEventListener("input", render);
thisMonth();
load().catch((error) => { $("#status").textContent = error.message; });
