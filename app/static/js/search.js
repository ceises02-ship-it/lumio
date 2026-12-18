import { api } from "./api.js";

const input = document.querySelector("#search");
const results = document.querySelector("#results");
let timer;

function close() { results.hidden = true; }

async function run() {
  const q = input.value.trim();
  if (q.length < 2) return close();
  try {
    const found = await api(`/search?q=${encodeURIComponent(q)}`);
    results.replaceChildren(...(found.length ? found : [{ title: "No matches" }]).map((item) => {
      const li = document.createElement("li");
      if (item.url) {
        const link = document.createElement("a");
        link.href = item.url;
        link.textContent = `${item.kind}: ${item.title}`;
        li.append(link);
      } else {
        li.textContent = item.title;
      }
      return li;
    }));
    results.hidden = false;
  } catch { close(); }
}

input.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(run, 250); });
input.addEventListener("keydown", (event) => { if (event.key === "Escape") close(); });
document.addEventListener("click", (event) => {
  if (!event.target.closest(".search")) close();
});
