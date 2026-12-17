import { icon } from "../icons.js";
import { api, esc } from "../util.js";

const state = { questions: [], type: "essay", message: "", error: "" };

function questionCard(q) {
  const body = q.type === "essay"
    ? `<ul dir="ltr">${q.points.map((p) => `<li>${esc(p.text)} <b>(${p.marks})</b></li>`).join("")}</ul>`
    : `<ul dir="ltr">${Object.entries(q.options).map(([k, t]) => `<li>${q.answer === k ? "✓ " : ""}<b>${k})</b> ${esc(t)}</li>`).join("")}</ul>`;
  return `
    <div class="card quiz-q">
      <h2 dir="ltr">${esc(q.id)} · ${esc(q.question)}</h2>
      <small>قسم ${esc(q.section)} · ${q.type === "essay" ? "مقالي" : "اختيار من متعدد"}</small>
      ${body}
      <button type="button" class="btn" data-del="${esc(q.id)}">مسح السؤال</button>
    </div>`;
}

function form() {
  const show = (type) => (state.type === type ? "" : "hidden");
  return `
    <form class="card quiz-start">
      <h2>إضافة سؤال جديد</h2>
      <select class="field" name="type">
        <option value="essay" ${state.type === "essay" ? "selected" : ""}>مقالي</option>
        <option value="choice" ${state.type === "choice" ? "selected" : ""}>اختيار من متعدد</option>
      </select>
      <input class="field" name="section" type="number" min="1" value="1" placeholder="رقم القسم" required>
      <textarea class="field" name="question" rows="3" dir="ltr" placeholder="نص السؤال" required></textarea>
      <div data-block="essay" ${show("essay")}>
        <textarea class="field" name="points" rows="5" dir="ltr" placeholder="كل نقطة في سطر:&#10;نص النقطة | الدرجة&#10;مثال: Passwords are hashed | 5"></textarea>
      </div>
      <div data-block="choice" ${show("choice")}>
        ${["A", "B", "C", "D"].map((k) => `<input class="field" name="opt${k}" dir="ltr" placeholder="الاختيار ${k}">`).join("")}
        <select class="field" name="answer">
          ${["A", "B", "C", "D"].map((k) => `<option value="${k}">الإجابة الصح: ${k}</option>`).join("")}
        </select>
      </div>
      <button class="btn">إضافة السؤال</button>
    </form>`;
}

function screen() {
  const error = state.error ? `<p class="quiz-error">${esc(state.error)}</p>` : "";
  const message = state.message ? `<p><b>${esc(state.message)}</b></p>` : "";
  return `${error}${message}${form()}
    <h2>الأسئلة الموجودة (${state.questions.length})</h2>
    ${state.questions.map(questionCard).join("")}`;
}

function redraw() {
  const root = document.getElementById("quizadmin");
  if (root) root.innerHTML = screen();
}

async function load() {
  try {
    state.questions = await api("/api/quiz/manage/questions");
  } catch (error) {
    state.error = error.message;
  }
  redraw();
}

function parsePoints(text) {
  return text.split("\n").map((line) => line.trim()).filter(Boolean).map((line) => {
    const cut = line.lastIndexOf("|");
    const marks = cut > -1 ? Number(line.slice(cut + 1)) : NaN;
    return Number.isInteger(marks) && marks > 0
      ? { text: line.slice(0, cut).trim(), marks }
      : { text: line, marks: 1 };
  });
}

// إظهار حقول المقالي أو الاختيار حسب النوع، من غير ما نمسح اللي اتكتب
document.addEventListener("change", (event) => {
  if (!event.target.closest("#quizadmin") || event.target.name !== "type") return;
  state.type = event.target.value;
  document.querySelectorAll("#quizadmin [data-block]").forEach((block) => {
    block.hidden = block.dataset.block !== state.type;
  });
});

document.addEventListener("submit", async (event) => {
  if (!event.target.closest("#quizadmin")) return;
  event.preventDefault();
  const data = new FormData(event.target);
  const body = { type: state.type, section: Number(data.get("section")), question: data.get("question") };
  if (state.type === "essay") {
    body.points = parsePoints(data.get("points") || "");
  } else {
    body.options = {};
    for (const k of ["A", "B", "C", "D"]) {
      const text = (data.get(`opt${k}`) || "").trim();
      if (text) body.options[k] = text;
    }
    body.answer = data.get("answer");
  }
  state.error = "";
  state.message = "";
  try {
    const { question } = await api("/api/quiz/manage/questions", { method: "POST", body: JSON.stringify(body) });
    state.message = `اتضاف السؤال ${question.id}`;
  } catch (error) {
    state.error = error.message;
  }
  await load();
});

document.addEventListener("click", async (event) => {
  const button = event.target.closest("#quizadmin [data-del]");
  if (!button || !confirm("متأكد إنك عايز تمسح السؤال ده؟")) return;
  state.error = "";
  state.message = "";
  try {
    await api(`/api/quiz/manage/questions/${encodeURIComponent(button.dataset.del)}`, { method: "DELETE" });
    state.message = `اتمسح السؤال ${button.dataset.del}`;
  } catch (error) {
    state.error = error.message;
  }
  await load();
});

export default {
  id: "quizadmin",
  title: "إدارة الأسئلة",
  icon: "quiz",

  render() {
    setTimeout(load, 0);
    return `<div id="quizadmin">${screen()}</div>`;
  },
};