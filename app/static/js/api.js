// The one place the frontend talks to the backend.
const token = document.querySelector('meta[name="csrf-token"]').content;

// Identical reads made close together (the bell and the page) share one request.
const recent = new Map();
const KEEP_MS = 10000;

export async function api(path, { method = "GET", body } = {}) {
  const read = method === "GET";
  const saved = recent.get(path);
  if (read && saved && Date.now() - saved.time < KEEP_MS) return saved.promise;
  if (!read) recent.clear(); // any change makes saved reads out of date

  const promise = fetch(`/api${path}`, {
    method,
    headers: { "Content-Type": "application/json", "X-CSRFToken": token },
    body: body ? JSON.stringify(body) : undefined,
  }).then(async (response) => {
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error || `Request failed (${response.status})`);
    return data;
  });

  if (read) {
    recent.set(path, { time: Date.now(), promise });
    promise.catch(() => recent.delete(path));
  }
  return promise;
}
