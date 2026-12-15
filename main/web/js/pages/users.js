import { icon } from "../icons.js";
import { api, can, esc } from "../util.js";

const ROLE_TEXT = { admin: "أدمن", leader: "ليدر", user: "مستخدم" };
const roleName = (role) => ROLE_TEXT[role] || role;

function toast(text, isError = false) {
  const box = document.createElement("div");
  box.className = `toast ${isError ? "error" : ""}`;
  box.textContent = text;
  document.body.appendChild(box);
  setTimeout(() => box.remove(), 3200);
}

// ينفذ عملية، يعرض النتيجة، ويطلب إعادة رسم الصفحة (حتى لو فشلت، عشان الشاشة ترجع للحقيقة)
async function act(work, success) {
  try {
    await work();
    toast(success);
  } catch (error) {
    toast(error.message, true);
  }
  window.dispatchEvent(new Event("refresh"));
}

const send = (method, url, body) => api(url, { method, body: body && JSON.stringify(body) });

// ===== الرسم =====
function usersSection(data) {
  const roleOptions = (selected) => Object.keys(data.roles)
    .map((r) => `<option value="${esc(r)}" ${r === selected ? "selected" : ""}>${esc(roleName(r))}</option>`).join("");

  const rows = data.users.map((u) => `
    <div class="user-row">
      <div><b>${esc(u.name || u.username)}</b><small>${esc(u.username)}</small></div>
      <select class="mini" data-user="${esc(u.username)}" aria-label="الدور">${roleOptions(u.role)}</select>
      <input class="mini" data-student="${esc(u.username)}" value="${esc(u.student_id || "")}" placeholder="رقم الطالب" aria-label="رقم الطالب">
      <button class="btn small" data-reset="${esc(u.username)}">باسورد جديد</button>
      <button class="btn small danger" data-del-user="${esc(u.username)}" ${u.username === data.me ? "disabled" : ""}>مسح</button>
    </div>`).join("");

  return `
    <div class="card admin-card rise" style="--i:0">
      <h2>المستخدمين</h2>
      <div class="users-table">${rows || '<p class="admin-note">مفيش مستخدمين.</p>'}</div>
    </div>
    <form id="new-user" class="card admin-card rise" style="--i:1" autocomplete="off">
      <h2>مستخدم جديد</h2>
      <div class="new-user">
        <input class="mini" name="username" placeholder="اسم المستخدم (إنجليزي)" required>
        <input class="mini" name="name" placeholder="الاسم">
        <input class="mini" name="password" type="password" placeholder="كلمة السر (8+)" autocomplete="new-password" required>
        <select class="mini" name="role">${roleOptions("user")}</select>
        <input class="mini" name="student_id" placeholder="رقم الطالب (اختياري)">
        <button class="btn small" type="submit">إضافة</button>
      </div>
    </form>`;
}

function rolesSection(data, me) {
  const roles = Object.keys(data.roles);
  const perms = Object.entries(data.permissions);
  const mine = me.permissions;

  const head = `<div class="perm-row perm-head" style="--cols:${roles.length}"><span style="text-align:right">الصلاحية</span>
    ${roles.map((r) => `<span>${esc(roleName(r))}${data.builtin.includes(r) ? "" :
      ` <button class="logout" data-del-role="${esc(r)}" title="مسح الدور" style="padding:2px 6px">×</button>`}</span>`).join("")}</div>`;

  const body = perms.map(([key, label]) => `
    <div class="perm-row" style="--cols:${roles.length}">
      <div>${esc(label)}<small>${esc(key)}</small></div>
      ${roles.map((r) => {
        const locked = r === "admin" || !(mine.includes("*") || mine.includes(key));
        const checked = r === "admin" || data.roles[r].includes(key);
        return `<label><input type="checkbox" data-role="${esc(r)}" data-perm="${esc(key)}" ${checked ? "checked" : ""} ${locked ? "disabled" : ""}></label>`;
      }).join("")}
    </div>`).join("");

  return `
    <div class="card admin-card rise" style="--i:2">
      <h2>صلاحيات الأدوار</h2>
      <p class="admin-note">علّم أو شيل العلامة والتغيير بيتحفظ فوراً. الأدمن ثابت، ومينفعش تدّي صلاحية مش عندك.</p>
      <div class="perm-table">${head}${body}</div>
      <form id="new-role" class="role-add">
        <input class="mini" name="role" placeholder="دور جديد (مثلاً: viewer)" required>
        <button class="btn small" type="submit">إضافة دور</button>
      </form>
    </div>`;
}

export default {
  id: "users",
  title: "المستخدمين والصلاحيات",
  icon: "users",
  endpoint: "/api/admin/overview",

  render(data, me) {
    if (!data) return `<div class="empty">${icon("users")}<h2>السيرفر مش متصل</h2></div>`;
    return `<div id="admin" class="admin-grid">
      ${can(me, "users:manage") ? usersSection(data) : ""}
      ${can(me, "roles:manage") ? rolesSection(data, me) : ""}
    </div>`;
  },
};

// ===== التفاعل (event delegation: شغال حتى لما الصفحة تتعاد رسمها) =====
document.addEventListener("change", (event) => {
  const el = event.target;
  if (!el.closest("#admin")) return;

  if (el.dataset.user) {
    act(() => send("PATCH", `/api/admin/users/${encodeURIComponent(el.dataset.user)}`, { role: el.value }), "الدور اتغير");
  } else if (el.dataset.student !== undefined) {
    act(() => send("PATCH", `/api/admin/users/${encodeURIComponent(el.dataset.student)}`, { student_id: el.value }), "رقم الطالب اتحفظ");
  } else if (el.dataset.perm) {
    const role = el.dataset.role;
    const checked = [...document.querySelectorAll(`#admin input[data-role="${role}"]:checked`)].map((i) => i.dataset.perm);
    act(() => send("PUT", `/api/admin/roles/${encodeURIComponent(role)}`, { permissions: checked }), "الصلاحيات اتحفظت");
  }
});

document.addEventListener("click", (event) => {
  const el = event.target.closest("#admin button");
  if (!el) return;

  if (el.dataset.reset) {
    const password = prompt(`كلمة السر الجديدة للمستخدم ${el.dataset.reset} (8 حروف على الأقل):`);
    if (password) act(() => send("PATCH", `/api/admin/users/${encodeURIComponent(el.dataset.reset)}`, { password }), "كلمة السر اتغيرت");
  } else if (el.dataset.delUser) {
    if (confirm(`تمسح المستخدم ${el.dataset.delUser}؟`)) act(() => send("DELETE", `/api/admin/users/${encodeURIComponent(el.dataset.delUser)}`), "المستخدم اتمسح");
  } else if (el.dataset.delRole) {
    if (confirm(`تمسح الدور ${el.dataset.delRole}؟`)) act(() => send("DELETE", `/api/admin/roles/${encodeURIComponent(el.dataset.delRole)}`), "الدور اتمسح");
  }
});

document.addEventListener("submit", (event) => {
  const form = event.target;
  if (form.id === "new-user") {
    event.preventDefault();
    const body = Object.fromEntries(new FormData(form));
    act(() => send("POST", "/api/admin/users", body), "المستخدم اتضاف");
  } else if (form.id === "new-role") {
    event.preventDefault();
    const role = new FormData(form).get("role").trim().toLowerCase();
    act(() => send("PUT", `/api/admin/roles/${encodeURIComponent(role)}`, { permissions: [] }), "الدور اتضاف، علّم له صلاحياته");
  }
});
