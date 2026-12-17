import { api, esc } from "../util.js";

const state = { tutorials: [], tutorial: "", essay: 2, choice: 2, busy: false, message: "", error: "" };
let onAdded = () => {};

function screen() {
  const options = state.tutorials.map((t) =>
    `<option value="${esc(t.id)}" ${state.tutorial === t.id ? "selected" : ""}>${esc(t.title)}</option>`).join("");
  return `
    <form class="card quiz-start">
      <h2>توليد أسئلة بالذكاء الاصطناعي</h2>
      ${state.error ? `<p class="quiz-error">${esc(state.error)}</p>` : ""}
      ${state.message ? `<p><b>${esc(state.message)}</b></p>` : ""}
      <label>من توتوريال</label>
      <select class="field" name="tutorial">${options}</select>
      <label>عدد المقالي</label>
      <input class="field" name="essay" type="number" min="0" max="10" value="${state.essay}">
      <label>عدد الاختيار من متعدد</label>
      <input class="field" name="choice" type="number" min="0" max="10" value="${state.choice}">
      <button class="btn" ${state.busy || !state.tutorials.length ? "disabled" : ""}>${state.busy ? "جاري التوليد…" : "ولّد الأسئلة"}</button>
    </form>`;
}

function redraw() {
  const root = document.getElementById("quizgen");
  if (root) root.innerHTML = screen();
}

export async function loadGenerator(callback) {
  onAdded = callback;
  try {
    state.tutorials = await api("/api/tutorials/manage");
  } catch (error) {
    state.error = error.message;
  }
  redraw();
}

document.addEventListener("submit", async (event) => {
  if (!event.target.closest("#quizgen")) return;
  event.preventDefault();
  if (state.busy) return;
  const data = new FormData(event.target);
  state.tutorial = data.get("tutorial");
  state.essay = Number(data.get("essay"));
  state.choice = Number(data.get("choice"));
  state.busy = true;
  state.error = "";
  state.message = "";
  redraw();
  try {
    const body = { tutorial_id: state.tutorial, essay: state.essay, choice: state.choice };
    const { added } = await api("/api/quiz/manage/generate", { method: "POST", body: JSON.stringify(body) });
    state.message = `اتضافت الأسئلة: ${added.map((q) => q.id).join("، ")}`;
    await onAdded();
  } catch (error) {
    state.error = error.message;
  }
  state.busy = false;
  redraw();
});