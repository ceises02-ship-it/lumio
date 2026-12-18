import { api } from "./api.js";

const $ = (selector) => document.querySelector(selector);
const dayKey = (value) => new Date(value).toDateString();
// One way of writing time, used everywhere on this page.
const nice = (minutes) => {
  const m = Math.floor(minutes);
  return m < 60 ? `${m} min` : `${Math.floor(m / 60)} h ${m % 60} min`;
};
const daysAgo = (n) => { const d = new Date(); d.setDate(d.getDate() - n); return d; };

async function load() {
  const [sessions, assignments, goal] = await Promise.all(
    [api("/sessions"), api("/assignments"), api("/goal")]);
  const perDay = {};
  for (const s of sessions) {
    perDay[dayKey(s.ended_at)] = (perDay[dayKey(s.ended_at)] || 0) + s.focused_seconds / 60;
  }
  $("#total").textContent = nice(sessions.reduce((sum, s) => sum + s.focused_seconds, 0) / 60);
  $("#count").textContent = sessions.length;
  $("#done").textContent = assignments.filter((a) => a.completed).length;

  // Today not being studied yet does not break the streak.
  let streak = 0;
  for (let n = perDay[dayKey(daysAgo(0))] ? 0 : 1; perDay[dayKey(daysAgo(n))]; n++) streak++;
  $("#streak").textContent = `${streak} ${streak === 1 ? "day" : "days"}`;

  const week = [6, 5, 4, 3, 2, 1, 0].map((n) => ({
    label: daysAgo(n).toLocaleDateString("en-GB", { weekday: "short" }),
    minutes: perDay[dayKey(daysAgo(n))] || 0 }));
  week[6].label = "Today";
  const most = Math.max(60, ...week.map((d) => d.minutes));
  $("#bars").replaceChildren(...week.map((d) => {
    const column = document.createElement("div");
    const bar = document.createElement("i");
    bar.style.height = `${(d.minutes / most) * 8}rem`;
    column.append(d.minutes ? nice(d.minutes) : "–", bar, d.label);
    return column;
  }));

  const minutes = week.reduce((sum, d) => sum + d.minutes, 0);
  if (goal.target_minutes) {
    $("#goal-form").elements.hours.value = goal.target_minutes / 60;
    const share = Math.min(100, (minutes / goal.target_minutes) * 100);
    $("#goal-ring").style.background = `conic-gradient(#8FD0A6 0 ${share}%, var(--tile-lavender) ${share}% 100%)`;
    $("#goal-pct").textContent = `${Math.round(share)}%`;
    const toGo = goal.target_minutes - Math.floor(minutes);
    $("#goal-text").textContent = toGo > 0
      ? `You studied ${nice(minutes)} in the last 7 days. ${nice(toGo)} to go to reach ${nice(goal.target_minutes)}.`
      : `🎉 Goal reached! You studied ${nice(minutes)} in the last 7 days.`;
  }
}

$("#goal-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    const hours = Number(event.target.elements.hours.value);
    await api("/goal", { method: "PUT", body: { target_minutes: Math.round(hours * 60) } });
    await load();
    $("#status").textContent = "Saved";
  } catch (error) {
    $("#status").textContent = `Could not save: ${error.message}`;
  }
});
load().catch((error) => { $("#status").textContent = error.message; });
