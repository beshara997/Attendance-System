import { api, esc } from "../util.js";
import { loadGenerator } from "./quizgen.js";
import { loadSettings } from "./quizsettings.js";

const state = { questions: [], type: "essay", message: "", error: "", editing: null };

function questionCard(q, i) {
  const body = q.type === "essay"
    ? `<ul dir="ltr">${q.points.map((p) => `<li>${esc(p.text)} <b>(${p.marks})</b> <small>${p.topic ? "· " + esc(p.topic) : ""}</small></li>`).join("")}</ul>`
    : `<ul dir="ltr">${Object.entries(q.options).map(([k, t]) => `<li>${q.answer === k ? "✓ " : ""}<b>${k})</b> ${esc(t)}</li>`).join("")}</ul>`;
  return `
    <div class="card quiz-q">
      <h2 dir="ltr">Q${i + 1} (${esc(q.id)}) · ${esc(q.question)}</h2>
      <small>قسم ${esc(q.section)} · ${q.type === "essay" ? "مقالي" : "اختيار من متعدد"}</small>
      ${body}
      <button type="button" class="btn" data-edit="${esc(q.id)}">تعديل</button>
      <button type="button" class="btn" data-del="${esc(q.id)}">مسح السؤال</button>
    </div>`;
}

function pointsText(q) {
  return (q.points || []).map((p) => `${p.text} | ${p.topic || ""} | ${p.marks}`).join("\n");
}

function form() {
  const e = state.editing;
  const show = (type) => (state.type === type ? "" : "hidden");
  const opt = (k) => esc((e && e.options && e.options[k]) || "");
  return `
    <form class="card quiz-start">
      <h2>${e ? "تعديل السؤال " + esc(e.id) : "إضافة سؤال جديد"}</h2>
      <select class="field" name="type">
        <option value="essay" ${state.type === "essay" ? "selected" : ""}>مقالي</option>
        <option value="choice" ${state.type === "choice" ? "selected" : ""}>اختيار من متعدد</option>
      </select>
      <input class="field" name="section" type="number" min="1" value="${e ? esc(e.section) : 1}" placeholder="رقم القسم" required>
      <textarea class="field" name="question" rows="3" dir="ltr" placeholder="نص السؤال" required>${e ? esc(e.question) : ""}</textarea>
      <div data-block="essay" ${show("essay")}>
        <textarea class="field" name="points" rows="5" dir="ltr" placeholder="كل نقطة في سطر:&#10;نص النقطة | العنوان | الدرجة&#10;مثال: Passwords are hashed | طريقة التخزين | 5">${e ? esc(pointsText(e)) : ""}</textarea>
      </div>
      <div data-block="choice" ${show("choice")}>
        ${["A", "B", "C", "D"].map((k) => `<input class="field" name="opt${k}" dir="ltr" placeholder="الاختيار ${k}" value="${opt(k)}">`).join("")}
        <select class="field" name="answer">
          ${["A", "B", "C", "D"].map((k) => `<option value="${k}" ${e && e.answer === k ? "selected" : ""}>الإجابة الصح: ${k}</option>`).join("")}
        </select>
      </div>
      <button class="btn">${e ? "حفظ التعديل" : "إضافة السؤال"}</button>
      ${e ? `<button type="button" class="btn" data-cancel="1">إلغاء التعديل</button>` : ""}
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
    const parts = line.split("|").map((part) => part.trim());
    const marks = Number(parts[parts.length - 1]);
    const hasMarks = parts.length > 1 && Number.isInteger(marks) && marks > 0;
    if (hasMarks) parts.pop();
    return { text: parts[0], topic: parts[1] || "", marks: hasMarks ? marks : 1 };
  });
}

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
  const editing = state.editing;
  const url = editing ? `/api/quiz/manage/questions/${encodeURIComponent(editing.id)}` : "/api/quiz/manage/questions";
  state.error = "";
  state.message = "";
  try {
    const { question } = await api(url, { method: editing ? "PUT" : "POST", body: JSON.stringify(body) });
    state.message = editing ? `اتحفظ تعديل السؤال ${question.id}` : `اتضاف السؤال ${question.id}`;
    state.editing = null;
  } catch (error) {
    state.error = error.message;
  }
  await load();
});

document.addEventListener("click", async (event) => {
  const edit = event.target.closest("#quizadmin [data-edit]");
  if (edit) {
    const q = state.questions.find((item) => item.id === edit.dataset.edit);
    if (!q) return;
    state.editing = q;
    state.type = q.type;
    state.message = "";
    state.error = "";
    redraw();
    document.getElementById("quizadmin").scrollIntoView();
    return;
  }
  if (event.target.closest("#quizadmin [data-cancel]")) {
    state.editing = null;
    state.type = "essay";
    redraw();
    return;
  }
  const button = event.target.closest("#quizadmin [data-del]");
  if (!button || !confirm("متأكد إنك عايز تمسح السؤال ده؟")) return;
  state.error = "";
  state.message = "";
  try {
    await api(`/api/quiz/manage/questions/${encodeURIComponent(button.dataset.del)}`, { method: "DELETE" });
    state.message = `اتمسح السؤال ${button.dataset.del}`;
    if (state.editing && state.editing.id === button.dataset.del) state.editing = null;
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
    setTimeout(() => { load(); loadGenerator(load); loadSettings(); }, 0);
    return `<div id="quizsettings"></div><div id="quizgen"></div><div id="quizadmin">${screen()}</div>`;
  },
};