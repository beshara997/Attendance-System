import { icon } from "../icons.js";

// حالة الصفحة: بتفضل محفوظة حتى لو روحت لصفحة تانية ورجعت
const state = { screen: "start", studentId: "", questions: [], answers: {}, results: [], tutorial: "", section: 0, error: "" };

const esc = (text) =>
  String(text).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

function startScreen() {
  return `
    <form class="card quiz-start rise" style="--i:0">
      <div class="empty">${icon("quiz")}<h2>اختبار الفهم</h2><p>أسئلة مقالي واختيار من متعدد، والتصحيح بيطلعلك الناقص في كل إجابة.</p></div>
      <input class="field" name="student" placeholder="رقم الطالب" value="${esc(state.studentId)}" required>
      <button class="btn">ابدأ الكويز</button>
    </form>`;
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
      <h2>Q${i + 1}. ${esc(q.question)}</h2>
      ${body}
    </div>`;
}

function questionsScreen() {
  return `<form class="quiz-form">
    <a class="btn" href="#/tutorials" target="_blank">التوتوريالز</a>
    ${state.questions.map(question).join("")}
    <button class="btn">إرسال الإجابات</button>
  </form>`;
}

function resultCard(r, i) {
  const ok = r.score === r.max;
  const weak = r.weak || [];
  const missing = ok ? "" : `
    <b>غلطت أو ناقص عندك في:</b>
    <ul>${weak.map((t) => `<li>${esc(t)}</li>`).join("")}</ul>
    <p>راجع القسم ${esc(r.section)}.</p>`;
  return `
    <div class="card quiz-result ${ok ? "ok" : ""}">
      <h2 dir="ltr">Q${i + 1}. ${esc(r.question)}</h2>
      <b>${ok ? "✓ إجابة كاملة" : "الدرجة"}: ${r.score} / ${r.max}</b>
      <p class="yours" dir="ltr">${esc(r.answer || "-")}</p>
      ${r.feedback ? `<p>${esc(r.feedback)}</p>` : ""}
      ${missing}
    </div>`;
}

function resultsScreen() {
  const score = state.results.reduce((sum, r) => sum + r.score, 0);
  const max = state.results.reduce((sum, r) => sum + r.max, 0);
  return `<div class="quiz-results">
    <div class="card quiz-total">نتيجتك: ${score} / ${max}
      ${state.attempt?.final !== undefined ? `<p>المحاولة رقم ${state.attempt.number} · الدرجة النهائية: ${state.attempt.final}% (أقصى درجة للمحاولة دي ${state.attempt.cap}%)</p>` : ""}
    </div>
    ${state.results.map(resultCard).join("")}
    <div class="quiz-actions">
      <button type="button" class="btn" data-action="edit">عدّل إجاباتي</button>
      <a class="btn" href="#/tutorials" target="_blank">التوتوريالز</a>
    </div>
  </div>`;
}

function tutorialScreen() {
  return `<div class="quiz-results">
    <div class="quiz-actions">
      <button type="button" class="btn" data-action="back">رجوع لأخطائي</button>
      <button type="button" class="btn" data-action="edit">عدّل إجاباتي</button>
    </div>
    <div class="tutorial" dir="ltr">${state.tutorial}</div>
  </div>`;
}

function screen() {
  const screens = { start: startScreen, questions: questionsScreen, results: resultsScreen, tutorial: tutorialScreen };
  const error = state.error ? `<p class="quiz-error">${esc(state.error)}</p>` : "";
  return error + screens[state.screen]();
}

function redraw() {
  const root = document.getElementById("quiz");
  if (root) root.innerHTML = screen();
}

async function getJson(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) throw new Error();
  return response.json();
}

async function start() {
  state.questions = await getJson("/api/quiz/questions");
  const { attempt } = await getJson(`/api/quiz/last?student_id=${encodeURIComponent(state.studentId)}`);
  // لو الطالب امتحن قبل كده، نفتحله صفحة أخطائه
  state.answers = attempt ? { ...attempt.answers } : {};
  state.results = attempt ? attempt.results : [];
  state.attempt = attempt;
  state.screen = attempt ? "results" : "questions";
}

async function send() {
  const { attempt } = await getJson("/api/quiz/submit", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ student_id: state.studentId, answers: state.answers }),
  });
  state.results = attempt.results;
  state.attempt = attempt;
  state.screen = "results";
}

async function study(section) {
  const response = await fetch("/api/quiz/tutorial");
  if (!response.ok) throw new Error();
  state.tutorial = await response.text();
  state.section = section;
  state.screen = "tutorial";
}

function show() {
  redraw();
  const view = document.getElementById("view");
  view.scrollTop = 0;
  if (state.screen === "tutorial") {
    const part = document.querySelector(`#quiz section[data-id="${state.section}"]`);
    if (part) {
      part.classList.add("focus");
      part.scrollIntoView({ block: "start" });
    }
  }
}

// زراير صفحة الأخطاء والتوتوريال
document.addEventListener("click", async (event) => {
  const button = event.target.closest("#quiz [data-action]");
  if (!button) return;
  const { action, section } = button.dataset;
  state.error = "";
  try {
    if (action === "study") await study(section);
    else state.screen = action === "edit" ? "questions" : "results";
  } catch {
    state.error = "حصلت مشكلة في الاتصال بالسيرفر، جرّب تاني.";
  }
  show();
});

// كل ما الطالب يكتب أو يختار، نحفظ في state
document.addEventListener("input", (event) => {
  if (!event.target.closest("#quiz")) return;
  const { name, value } = event.target;
  if (name === "student") state.studentId = value.trim();
  else state.answers[name] = value;
});

// زرار ابدأ وزرار الإرسال
document.addEventListener("submit", async (event) => {
  if (!event.target.closest("#quiz")) return;
  event.preventDefault();
  const button = event.target.querySelector("button");
  const label = button.textContent;
  button.disabled = true;
  if (state.screen === "questions") button.textContent = "جاري التقييم…";
  state.error = "";
  try {
    await (state.screen === "start" ? start() : send());
    show();
  } catch {
    button.disabled = false;
    button.textContent = label;
    state.error = "حصلت مشكلة في التقييم أو الاتصال، جرّب تاني.";
    redraw();
    document.getElementById("view").scrollTop = 0;
  }
});

export default {
  id: "quiz",
  title: "اختبار الفهم",
  icon: "quiz",

  render() {
    return `<div id="quiz">${screen()}</div>`;
  },
};
