import { api, esc } from "../util.js";

const STATUS = { draft: "مسودة", published: "منشور", closed: "مقفول" };
const state = { exams: [], attempts: 2, message: "", error: "", open: null, questions: [], type: "essay", editing: null };

const root = () => document.getElementById("exams");

// ===== قايمة الامتحانات =====
function capsFields(n) {
  return Array.from({ length: n }, (_, i) => `
    <small>سقف المحاولة ${i + 1} (من 100)</small>
    <input class="field" name="cap${i + 1}" type="number" min="0" max="100" value="${Math.max(100 - i * 10, 0)}" required>`).join("");
}

function actionsFor(e) {
  if (e.status === "draft") return `<button type="button" class="btn" data-publish="${e.id}">نشر</button>`;
  if (e.status === "published") return `<button type="button" class="btn" data-close="${e.id}">قفل الامتحان</button>`;
  return "";
}

function examCard(e) {
  return `
    <div class="card quiz-q">
      <h2>${esc(e.title)}</h2>
      <small>${STATUS[e.status]} · ${e.duration_minutes} دقيقة · ${e.max_attempts} محاولات</small>
      <button type="button" class="btn" data-open="${e.id}">فتح</button>
      ${actionsFor(e)}
    </div>`;
}

function examForm() {
  return `
    <form class="card quiz-start" data-form="exam">
      <h2>امتحان جديد</h2>
      <input class="field" name="title" placeholder="عنوان الامتحان" required>
      <input class="field" name="duration" type="number" min="1" placeholder="المدة بالدقايق" required>
      <small>عدد المحاولات</small>
      <input class="field" name="attempts" type="number" min="1" max="10" value="${state.attempts}" required>
      <div id="caps">${capsFields(state.attempts)}</div>
      <textarea class="field" name="topics" rows="3" placeholder="الموضوعات اللي الامتحان بيختبرها (كل موضوع في سطر)" required></textarea>
      <button class="btn">إنشاء كمسودة</button>
    </form>`;
}

// ===== تفاصيل الامتحان والأسئلة =====
function pointsText(q) {
  return (q.points || []).map((p) => `${p.text} | ${p.hint || ""} | ${p.marks}`).join("\n");
}

function questionCard(q, i) {
  const draft = state.open.status === "draft";
  const topic = state.open.topics.find((t) => t.id === q.topic_id);
  const body = q.type === "essay"
    ? `<ul dir="ltr">${q.points.map((p) => `<li>${esc(p.text)} <b>(${p.marks})</b> <small>${p.hint ? "· " + esc(p.hint) : ""}</small></li>`).join("")}</ul>`
    : `<ul dir="ltr">${Object.entries(q.options).map(([k, t]) => `<li>${q.answer === k ? "✓ " : ""}<b>${k})</b> ${esc(t)}</li>`).join("")}</ul>`;
  const actions = draft
    ? `<button type="button" class="btn" data-edit="${q.id}">تعديل</button>
       <button type="button" class="btn" data-del="${q.id}">مسح السؤال</button>`
    : "";
  return `
    <div class="card quiz-q">
      <h2 dir="ltr">Q${i + 1} · ${esc(q.text)}</h2>
      <small>الموضوع: ${esc(topic ? topic.name : "")} · ${q.type === "essay" ? "مقالي" : "اختيار من متعدد"}</small>
      ${body}
      ${actions}
    </div>`;
}

function questionForm() {
  const e = state.editing;
  const show = (type) => (state.type === type ? "" : "hidden");
  const opt = (k) => esc((e && e.options && e.options[k]) || "");
  const topics = state.open.topics
    .map((t) => `<option value="${t.id}" ${e && e.topic_id === t.id ? "selected" : ""}>${esc(t.name)}</option>`).join("");
  return `
    <form class="card quiz-start" data-form="question">
      <h2>${e ? "تعديل السؤال" : "إضافة سؤال جديد"}</h2>
      <select class="field" name="type">
        <option value="essay" ${state.type === "essay" ? "selected" : ""}>مقالي</option>
        <option value="choice" ${state.type === "choice" ? "selected" : ""}>اختيار من متعدد</option>
      </select>
      <small>موضوع السؤال (إجباري)</small>
      <select class="field" name="topic" required>${topics}</select>
      <textarea class="field" name="text" rows="3" dir="ltr" placeholder="نص السؤال" required>${e ? esc(e.text) : ""}</textarea>
      <div data-block="essay" ${show("essay")}>
        <textarea class="field" name="points" rows="5" dir="ltr" placeholder="كل نقطة في سطر:&#10;نص النقطة | العنوان | الدرجة">${e ? esc(pointsText(e)) : ""}</textarea>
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

function detailScreen() {
  const x = state.open;
  const draft = x.status === "draft";
  return `
    <button type="button" class="btn" data-back="1">رجوع للامتحانات</button>
    <div class="card quiz-q">
      <h2>${esc(x.title)}</h2>
      <small>${STATUS[x.status]} · ${x.duration_minutes} دقيقة · السقف: ${x.caps.map((c) => c.cap).join(" ← ")}</small>
      <small>الموضوعات: ${x.topics.map((t) => esc(t.name)).join("، ")}</small>
      ${actionsFor(x)}
    </div>
    ${draft ? questionForm() : "<p><small>الامتحان اتنشر، مفيش تعديل على الأسئلة.</small></p>"}
    <h2>الأسئلة (${state.questions.length})</h2>
    ${state.questions.map(questionCard).join("")}`;
}

function screen() {
  const error = state.error ? `<p class="quiz-error">${esc(state.error)}</p>` : "";
  const message = state.message ? `<p><b>${esc(state.message)}</b></p>` : "";
  if (state.open) return `${error}${message}${detailScreen()}`;
  return `${error}${message}${examForm()}
    <h2>الامتحانات (${state.exams.length})</h2>
    ${state.exams.map(examCard).join("")}`;
}

function redraw() {
  if (root()) root().innerHTML = screen();
}

// ===== تحميل البيانات =====
async function load() {
  try {
    state.exams = await api("/api/exams");
    if (state.open) await openExam(state.open.id, false);
  } catch (error) {
    state.error = error.message;
  }
  redraw();
}

async function openExam(id, draw = true) {
  state.open = await api(`/api/exams/${id}`);
  state.questions = await api(`/api/exams/${id}/questions`);
  if (draw) redraw();
}

function parsePoints(text) {
  return text.split("\n").map((line) => line.trim()).filter(Boolean).map((line) => {
    const parts = line.split("|").map((part) => part.trim());
    const marks = Number(parts[parts.length - 1]);
    const hasMarks = parts.length > 1 && Number.isInteger(marks) && marks > 0;
    if (hasMarks) parts.pop();
    return { text: parts[0], hint: parts[1] || "", marks: hasMarks ? marks : 1 };
  });
}

// ===== الأحداث =====
document.addEventListener("input", (event) => {
  if (!event.target.closest("#exams") || event.target.name !== "attempts") return;
  const n = Math.min(Math.max(Number(event.target.value) || 1, 1), 10);
  state.attempts = n;
  document.querySelector("#exams #caps").innerHTML = capsFields(n);
});

document.addEventListener("change", (event) => {
  if (!event.target.closest("#exams") || event.target.name !== "type") return;
  state.type = event.target.value;
  document.querySelectorAll("#exams [data-block]").forEach((block) => {
    block.hidden = block.dataset.block !== state.type;
  });
});

document.addEventListener("submit", async (event) => {
  if (!event.target.closest("#exams")) return;
  event.preventDefault();
  const data = new FormData(event.target);
  state.error = "";
  state.message = "";
  try {
    if (event.target.dataset.form === "exam") {
      const attempts = Number(data.get("attempts"));
      await api("/api/exams", {
        method: "POST",
        body: JSON.stringify({
          title: data.get("title"),
          duration_minutes: Number(data.get("duration")),
          max_attempts: attempts,
          caps: Array.from({ length: attempts }, (_, i) => Number(data.get(`cap${i + 1}`))),
          topics: String(data.get("topics")).split("\n").map((t) => t.trim()).filter(Boolean),
        }),
      });
      state.message = "اتعمل الامتحان كمسودة";
    } else {
      const body = { type: state.type, topic_id: Number(data.get("topic")), text: data.get("text") };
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
      const url = `/api/exams/${state.open.id}/questions${editing ? "/" + editing.id : ""}`;
      await api(url, { method: editing ? "PUT" : "POST", body: JSON.stringify(body) });
      state.message = editing ? "اتحفظ التعديل" : "اتضاف السؤال";
      state.editing = null;
    }
  } catch (error) {
    state.error = error.message;
  }
  await load();
});

document.addEventListener("click", async (event) => {
  const hit = (selector) => event.target.closest(`#exams ${selector}`);

  if (hit("[data-open]")) {
    state.error = ""; state.message = ""; state.editing = null; state.type = "essay";
    try { await openExam(hit("[data-open]").dataset.open); } catch (error) { state.error = error.message; redraw(); }
    return;
  }
  if (hit("[data-back]")) {
    state.open = null; state.editing = null; state.message = ""; state.error = "";
    await load();
    return;
  }
  if (hit("[data-edit]")) {
    const q = state.questions.find((item) => String(item.id) === hit("[data-edit]").dataset.edit);
    if (!q) return;
    state.editing = q; state.type = q.type; state.message = ""; state.error = "";
    redraw();
    return;
  }
  if (hit("[data-cancel]")) {
    state.editing = null; state.type = "essay";
    redraw();
    return;
  }

  const publish = hit("[data-publish]");
  const close = hit("[data-close]");
  const del = hit("[data-del]");
  if (!publish && !close && !del) return;
  if (publish && !confirm("بعد النشر مفيش تعديل ولا مسح للأسئلة. متأكد؟")) return;
  if (close && !confirm("بعد القفل الطلاب مش هيقدروا يمتحنوا. متأكد؟")) return;
  if (del && !confirm("متأكد إنك عايز تمسح السؤال ده؟")) return;
  state.error = ""; state.message = "";
  try {
    if (del) {
      await api(`/api/exams/${state.open.id}/questions/${del.dataset.del}`, { method: "DELETE" });
      state.message = "اتمسح السؤال";
    } else {
      const id = publish ? publish.dataset.publish : close.dataset.close;
      await api(`/api/exams/${id}/${publish ? "publish" : "close"}`, { method: "POST" });
      state.message = publish ? "الامتحان اتنشر" : "الامتحان اتقفل";
    }
  } catch (error) {
    state.error = error.message;
  }
  await load();
});

export default {
  id: "exams",
  title: "الامتحانات",
  icon: "quiz",

  render() {
    setTimeout(load, 0);
    return `<div id="exams">${screen()}</div>`;
  },
};