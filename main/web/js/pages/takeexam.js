import { api, can, esc } from "../util.js";

const state = {
  screen: "list", exams: [], admin: false, studentId: "",
  attempt: null, questions: [], answers: {}, deadline: 0, result: null,
  message: "", error: "",
};
let timer = null;
const root = () => document.getElementById("takeexam");

// ===== الشاشات =====
function listScreen() {
  const idField = state.admin
    ? `<input class="field" name="sid" placeholder="رقم الطالب (للأدمن)" value="${esc(state.studentId)}">` : "";
  const cards = state.exams.map((e) => `
    <div class="card quiz-q">
      <h2>${esc(e.title)}</h2>
      <small>${e.duration_minutes} دقيقة · ${e.max_attempts} محاولات</small>
      <button type="button" class="btn" data-start="${e.id}">ابدأ الامتحان</button>
    </div>`).join("");
  return `${idField}
    <h2>الامتحانات المتاحة (${state.exams.length})</h2>
    ${cards || "<p><small>مفيش امتحانات منشورة دلوقتي.</small></p>"}`;
}

function question(q, i) {
  const saved = state.answers[q.id] || "";
  const body = q.type === "essay"
    ? `<textarea class="field" name="${q.id}" rows="6" placeholder="Write what you understood...">${esc(saved)}</textarea>`
    : Object.entries(q.options).map(([key, text]) => `
        <label class="option">
          <input type="radio" name="${q.id}" value="${key}" ${saved === key ? "checked" : ""}>
          <span><b>${key})</b> ${esc(text)}</span>
        </label>`).join("");
  return `
    <div class="card quiz-q" dir="ltr">
      <h2>Q${i + 1}. ${esc(q.text)}</h2>
      ${body}
    </div>`;
}

function solveScreen() {
  return `
    <div class="card quiz-total">المحاولة رقم ${state.attempt.number} · الوقت المتبقي: <b id="timer"></b></div>
    <form class="quiz-form" data-form="submit">
      ${state.questions.map(question).join("")}
      <small>اكتب كلمة السر بتاعتك لتأكيد التسليم</small>
      <input class="field" name="password" type="password" autocomplete="current-password" required>
      <button class="btn">تسليم الإجابات</button>
    </form>`;
}

function resultScreen() {
  const r = state.result;
  const names = Object.fromEntries(state.questions.map((q, i) => [q.id, i + 1]));
  const weak = r.weak.map((w) => `<li dir="ltr">Q${names[w.question_id] || "?"}: ${esc(w.hint)}</li>`).join("");
  return `
    <div class="card quiz-total">
      <h2>الدرجة النهائية: ${r.final}%</h2>
      <p>المحاولة رقم ${r.number} · نسبتك ${r.percent}% · أقصى درجة للمحاولة دي ${r.cap}%</p>
    </div>
    ${weak ? `<div class="card"><b>راجع الأجزاء دي:</b><ul>${weak}</ul></div>`
           : "<p><b>إجابة كاملة، مفيش حاجة ناقصة 👏</b></p>"}
    <button type="button" class="btn" data-back="1">رجوع للامتحانات</button>`;
}

function screen() {
  const error = state.error ? `<p class="quiz-error">${esc(state.error)}</p>` : "";
  const message = state.message ? `<p><b>${esc(state.message)}</b></p>` : "";
  const body = { list: listScreen, solve: solveScreen, result: resultScreen }[state.screen]();
  return error + message + body;
}

function redraw() {
  if (root()) root().innerHTML = screen();
  startTimer();
}

// ===== عدّاد الوقت =====
function tick() {
  const el = document.getElementById("timer");
  if (!el || state.screen !== "solve") { clearInterval(timer); timer = null; return; }
  const left = Math.max(0, Math.floor((state.deadline - Date.now()) / 1000));
  const mm = String(Math.floor(left / 60)).padStart(2, "0");
  const ss = String(left % 60).padStart(2, "0");
  el.textContent = left === 0 ? "الوقت خلص" : `${mm}:${ss}`;
}

function startTimer() {
  if (state.screen !== "solve" || timer) return;
  tick();
  timer = setInterval(tick, 1000);
}

// ===== تحميل =====
async function load() {
  try {
    if (state.screen === "list") state.exams = await api("/api/exams/open/list");
  } catch (error) {
    state.error = error.message;
  }
  redraw();
}

// ===== الأحداث =====
document.addEventListener("input", (event) => {
  if (!event.target.closest("#takeexam")) return;
  const { name, value } = event.target;
  if (name === "sid") state.studentId = value.trim();
  else if (name !== "password") state.answers[name] = value;
});

document.addEventListener("click", async (event) => {
  const start = event.target.closest("#takeexam [data-start]");
  const back = event.target.closest("#takeexam [data-back]");
  if (back) {
    Object.assign(state, { screen: "list", error: "", message: "", answers: {}, result: null });
    await load();
    return;
  }
  if (!start) return;
  state.error = ""; state.message = "";
  try {
    const query = state.admin ? `?student_id=${encodeURIComponent(state.studentId)}` : "";
    const attempt = await api(`/api/exams/${start.dataset.start}/start${query}`, { method: "POST" });
    const data = await api(`/api/exams/attempts/${attempt.attempt_id}/questions`);
    Object.assign(state, {
      screen: "solve", attempt, answers: {}, questions: data.questions,
      deadline: new Date(data.deadline_at).getTime(),
    });
  } catch (error) {
    state.error = error.message;
  }
  redraw();
});

document.addEventListener("submit", async (event) => {
  if (!event.target.closest("#takeexam")) return;
  event.preventDefault();
  const button = event.target.querySelector("button");
  const password = new FormData(event.target).get("password");
  button.disabled = true;
  button.textContent = "جاري التقييم…";
  state.error = "";
  try {
    await api(`/api/exams/attempts/${state.attempt.attempt_id}/submit`, {
      method: "POST",
      body: JSON.stringify({ answers: state.answers, password }),
    });
    state.result = await api(`/api/exams/attempts/${state.attempt.attempt_id}/result`);
    state.screen = "result";
  } catch (error) {
    state.error = error.message;
  }
  redraw();
  document.getElementById("view").scrollTop = 0;
});

export default {
  id: "takeexam",
  title: "حل الامتحان",
  icon: "quiz",

  render(data, me) {
    state.admin = can(me, "quiz:manage");
    setTimeout(load, 0);
    return `<div id="takeexam">${screen()}</div>`;
  },
};