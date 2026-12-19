import { icon } from "./icons.js";
import attendance from "./pages/attendance.js";
import alerts from "./pages/alerts.js";
import quiz from "./pages/quiz.js";
import quizadmin from "./pages/quizadmin.js";
import exams from "./pages/exams.js";
import takeexam from "./pages/takeexam.js";
import tutorialsadmin from "./pages/tutorialsadmin.js";
import tutorials from "./pages/tutorials.js";
import users from "./pages/users.js";
import mine from "./pages/me.js";
import { soon } from "./pages/soon.js";
import { api, can, esc } from "./util.js";

// بيرجع بياناتي وصلاحياتي. لو مش مسجل دخول، api() بيودّيك صفحة الدخول.
const me = await api("/api/me");

// ===== سجل الصفحات =====
// كل ميزة جديدة = صفحة هنا. ترتيبها هو ترتيبها في القايمة الجانبية.
const ALL_PAGES = [
  attendance,
  alerts,
  soon({
    id: "enroll", title: "التسجيل", iconName: "enroll",
    description: "تسجيل طالب جديد بتقنية Face ID.",
    items: ["فورم بيانات الطالب", "دايرة بتخضر مع كل زاوية بتتصور", "حفظ الصور في فولدر الطالب"],
  }),
  soon({
    id: "posts", title: "المشاركات", iconName: "posts",
    description: "إرسال اختبارات ورسايل للطلاب.",
    items: ["اختيار الكل أو طالب معين", "رابط فريد لكل طالب", "متابعة مين جاوب"],
  }),
  quiz,
    quizadmin,
    exams,
    takeexam,
    tutorialsadmin,
    tutorials,
  soon({
    id: "behavior", title: "الانتباه", iconName: "behavior",
    description: "مؤشرات انتباه بالكاميرا (YOLO).",
    items: ["كشف الموبايل", "ربط كل طالب بهويته", "منحنى الانتباه خلال المحاضرة"],
  }),
  soon({
    id: "reports", title: "التقارير", iconName: "reports",
    description: "تقرير بعد كل محاضرة.",
    items: ["ملخص الحضور والانتباه والفهم", "توصيات للدكتور"],
  }),
  users,
  mine,
];

// كل صفحة بتظهر لمين. "*" = الأدمن بس. (السيرفر هو اللي بيفرض الصلاحية فعلاً، ده بس للقايمة)
const NEEDS = {
  attendance: "attendance:read",
  alerts: "alerts:read",
  quiz: "quiz:take",
    quizadmin: "quiz:manage",
    exams: "quiz:manage",
    takeexam: "quiz:take",
    tutorialsadmin: "quiz:manage",
    tutorials: "quiz:take",
  users: ["users:manage", "roles:manage"],
  me: "self:read",
};
const PAGES = ALL_PAGES.filter((p) => can(me, NEEDS[p.id] ?? "*"));
const ROLE_TEXT = { admin: "أدمن", leader: "ليدر", user: "مستخدم" };

const REFRESH_MS = 2000;
const $ = (selector) => document.querySelector(selector);
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

const nav = $("#nav");
const view = $("#view");
const indicator = $("#nav-indicator");

let current = null;
let lastJson = "";

// ===== القايمة الجانبية =====
nav.insertAdjacentHTML(
  "beforeend",
  PAGES.map((p) => `<a class="nav-item ${p.soon ? "soon" : ""}" href="#/${p.id}" data-id="${p.id}">${icon(p.icon)}<span>${p.title}</span></a>`).join("")
);

function moveIndicator(id) {
  const item = nav.querySelector(`[data-id="${id}"]`);
  nav.querySelectorAll(".nav-item").forEach((el) => el.classList.toggle("active", el === item));
  indicator.style.height = `${item.offsetHeight}px`;
  indicator.style.transform = `translateY(${item.offsetTop}px)`;
}

// ===== عرض الصفحة =====
async function render(animate) {
  const page = current;
  let data = null;

  if (page.endpoint) {
    try {
      const response = await fetch(page.endpoint);
      setStatus(true);
      if (response.status === 401) return location.replace("/login.html");
      if (response.status === 403) {
        view.innerHTML = `<div class="empty">${icon("alerts")}<h2>مفيش عندك صلاحية للصفحة دي</h2></div>`;
        return;
      }
      data = await response.json();
    } catch {
      setStatus(false);
    }
  }

  const key = JSON.stringify(data);
  if (!animate && key === lastJson) return; // مفيش تغيير، منرسمش تاني
  lastJson = key;

  view.dataset.anim = animate ? "on" : "off";
  view.innerHTML = page.render(data, me);
}

// ===== التنقل بين الصفحات =====
async function go(id) {
  const page = PAGES.find((p) => p.id === id) || PAGES[0];
  if (page === current) return;

  if (current) {
    view.classList.add("leave");
    await sleep(170);
  }

  current = page;
  lastJson = "";
  $("#page-title").textContent = page.title;
  moveIndicator(page.id);
  await render(true);
  view.scrollTop = 0;
  view.classList.remove("leave");
}

const pageFromHash = () => location.hash.replace("#/", "");
window.addEventListener("hashchange", () => go(pageFromHash()));
window.addEventListener("resize", () => current && moveIndicator(current.id));

// ===== حالة الاتصال والساعة =====
function setStatus(online) {
  $("#status-dot").className = `dot ${online ? "on" : "off"}`;
  $("#status-text").textContent = online ? "متصل" : "السيرفر مش متصل";
}

setInterval(() => {
  $("#clock").textContent = new Date().toLocaleTimeString("ar-EG", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}, 1000);

// ===== المستخدم الحالي وتسجيل الخروج =====
$("#who").innerHTML = `<b>${esc(me.name)}</b><small>${esc(ROLE_TEXT[me.role] || me.role)}</small>`;
$("#logout").innerHTML = `${icon("logout")}<span>تسجيل الخروج</span>`;
$("#logout").addEventListener("click", async () => {
  await fetch("/api/auth/logout", { method: "POST" });
  location.replace("/login.html");
});

// الصفحات اللي بتغير بيانات بتطلب إعادة رسم فورية
window.addEventListener("refresh", () => {
  lastJson = "";
  if (current) render(false);
});

// ===== تشغيل =====
if (PAGES.length) {
  go(pageFromHash());
  setInterval(() => current && render(false), REFRESH_MS);
} else {
  $("#page-title").textContent = "";
  view.innerHTML = `<div class="empty">${icon("alerts")}<h2>حسابك مفيهوش صلاحيات لسه</h2><p>كلم الأدمن.</p></div>`;
}
