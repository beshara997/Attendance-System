import { api, esc } from "../util.js";

const state = { items: null, error: "" };

function screen() {
  if (state.error) return `<p class="quiz-error">${esc(state.error)}</p>`;
  if (!state.items) return `<p>جاري التحميل…</p>`;
  if (!state.items.length) return `<p>مفيش توتوريالز منشورة لسه.</p>`;
  return state.items.map((t) => `
    <details class="card quiz-q">
      <summary><b>${esc(t.title)}</b>${t.section ? ` <small>· قسم ${esc(t.section)}</small>` : ""}</summary>
      <p style="white-space: pre-wrap">${esc(t.content)}</p>
    </details>`).join("");
}

async function load() {
  try {
    state.items = await api("/api/tutorials");
  } catch (error) {
    state.error = error.message;
  }
  const root = document.getElementById("tutlist");
  if (root) root.innerHTML = screen();
}

export default {
  id: "tutorials",
  title: "التوتوريالز",
  icon: "quiz",

  render() {
    setTimeout(load, 0);
    return `<div id="tutlist">${screen()}</div>`;
  },
};