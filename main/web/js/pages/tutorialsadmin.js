import { api, esc } from "../util.js";

const state = { items: [], message: "", error: "", editing: null };

function card(t) {
  return `
    <div class="card quiz-q">
      <h2>${esc(t.title)}</h2>
      <small>${t.published ? "منشور" : "مخفي"}${t.section ? ` · قسم ${esc(t.section)}` : ""}</small>
      <p style="white-space: pre-wrap">${esc(t.content)}</p>
      <button type="button" class="btn" data-tedit="${esc(t.id)}">تعديل</button>
      <button type="button" class="btn" data-tdel="${esc(t.id)}">مسح</button>
    </div>`;
}

function form() {
  const e = state.editing;
  return `
    <form class="card quiz-start">
      <h2>${e ? "تعديل التوتوريال" : "توتوريال جديد"}</h2>
      <input class="field" name="title" placeholder="العنوان" value="${e ? esc(e.title) : ""}" required>
      <input class="field" name="section" type="number" min="1" placeholder="رقم قسم الأسئلة المرتبط (اختياري)" value="${e && e.section ? esc(e.section) : ""}">
      <textarea class="field" name="content" rows="10" placeholder="نص التوتوريال" required>${e ? esc(e.content) : ""}</textarea>
      <label><input type="checkbox" name="published" ${e && e.published ? "checked" : ""}> منشور للطلبة</label>
      <button class="btn">${e ? "حفظ التعديل" : "إضافة"}</button>
      ${e ? `<button type="button" class="btn" data-tcancel="1">إلغاء التعديل</button>` : ""}
    </form>`;
}

function screen() {
  const error = state.error ? `<p class="quiz-error">${esc(state.error)}</p>` : "";
  const message = state.message ? `<p><b>${esc(state.message)}</b></p>` : "";
  return `${error}${message}${form()}
    <h2>التوتوريالز (${state.items.length})</h2>
    ${state.items.map(card).join("")}`;
}

function redraw() {
  const root = document.getElementById("tutadmin");
  if (root) root.innerHTML = screen();
}

async function load() {
  try {
    state.items = await api("/api/tutorials/manage");
  } catch (error) {
    state.error = error.message;
  }
  redraw();
}

document.addEventListener("submit", async (event) => {
  if (!event.target.closest("#tutadmin")) return;
  event.preventDefault();
  const data = new FormData(event.target);
  const body = {
    title: data.get("title"),
    content: data.get("content"),
    section: data.get("section") ? Number(data.get("section")) : null,
    published: data.get("published") === "on",
  };
  const editing = state.editing;
  const url = editing ? `/api/tutorials/manage/${encodeURIComponent(editing.id)}` : "/api/tutorials/manage";
  state.error = "";
  state.message = "";
  try {
    await api(url, { method: editing ? "PUT" : "POST", body: JSON.stringify(body) });
    state.message = editing ? "اتحفظ التعديل" : "اتضاف التوتوريال";
    state.editing = null;
  } catch (error) {
    state.error = error.message;
  }
  await load();
});

document.addEventListener("click", async (event) => {
  if (!event.target.closest("#tutadmin")) return;
  const edit = event.target.closest("[data-tedit]");
  if (edit) {
    state.editing = state.items.find((t) => t.id === edit.dataset.tedit) || null;
    state.message = "";
    state.error = "";
    redraw();
    return;
  }
  if (event.target.closest("[data-tcancel]")) {
    state.editing = null;
    redraw();
    return;
  }
  const del = event.target.closest("[data-tdel]");
  if (!del || !confirm("متأكد إنك عايز تمسح التوتوريال ده؟")) return;
  state.error = "";
  state.message = "";
  try {
    await api(`/api/tutorials/manage/${encodeURIComponent(del.dataset.tdel)}`, { method: "DELETE" });
    state.message = "اتمسح التوتوريال";
    if (state.editing && state.editing.id === del.dataset.tdel) state.editing = null;
  } catch (error) {
    state.error = error.message;
  }
  await load();
});

export default {
  id: "tutorialsadmin",
  title: "نشر التوتوريالز",
  icon: "posts",

  render() {
    setTimeout(load, 0);
    return `<div id="tutadmin">${screen()}</div>`;
  },
};