import { api, esc } from "../util.js";

const state = { penalty_per_attempt: 5, min_cap: 0, loaded: false, message: "", error: "" };

function screen() {
  return `
    <form class="card quiz-start">
      <h2>إعدادات المحاولات</h2>
      ${state.error ? `<p class="quiz-error">${esc(state.error)}</p>` : ""}
      ${state.message ? `<p><b>${esc(state.message)}</b></p>` : ""}
      <label>السقف بينزل كام درجة كل محاولة</label>
      <input class="field" name="penalty" type="number" min="0" max="100" value="${state.penalty_per_attempt}" required>
      <label>أقل سقف يوقف عنده</label>
      <input class="field" name="mincap" type="number" min="0" max="100" value="${state.min_cap}" required>
      <button class="btn" ${state.loaded ? "" : "disabled"}>حفظ الإعدادات</button>
    </form>
    <div class="card quiz-start">
      <h2>تصفير محاولات طالب</h2>
      <input class="field" id="reset-student" placeholder="رقم الطالب">
      <button type="button" class="btn" data-reset>صفّر المحاولات</button>
    </div>`;
}

function redraw() {
  const root = document.getElementById("quizsettings");
  if (root) root.innerHTML = screen();
}

export async function loadSettings() {
  state.message = "";
  state.error = "";
  try {
    Object.assign(state, await api("/api/quiz/manage/settings"), { loaded: true });
  } catch (error) {
    state.error = error.message;
  }
  redraw();
}

document.addEventListener("submit", async (event) => {
  if (!event.target.closest("#quizsettings")) return;
  event.preventDefault();
  const data = new FormData(event.target);
  const body = { penalty_per_attempt: Number(data.get("penalty")), min_cap: Number(data.get("mincap")) };
  state.message = "";
  state.error = "";
  try {
    const saved = await api("/api/quiz/manage/settings", { method: "PUT", body: JSON.stringify(body) });
    Object.assign(state, saved);
    state.message = "الإعدادات اتحفظت";
  } catch (error) {
    state.error = error.message;
  }
  redraw();
});

document.addEventListener("click", async (event) => {
  if (!event.target.closest("#quizsettings [data-reset]")) return;
  const student = document.getElementById("reset-student").value.trim();
  if (!student || !confirm(`تصفّر محاولات الطالب ${student}؟`)) return;
  state.message = "";
  state.error = "";
  try {
    await api(`/api/quiz/manage/reset/${encodeURIComponent(student)}`, { method: "POST" });
    state.message = `اتصفّرت محاولات الطالب ${student}`;
  } catch (error) {
    state.error = error.message;
  }
  redraw();
});