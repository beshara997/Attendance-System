import { icon } from "./icons.js";
import attendance from "./pages/attendance.js";
import alerts from "./pages/alerts.js";
import { soon } from "./pages/soon.js";

// ===== سجل الصفحات =====
// كل ميزة جديدة = صفحة هنا. ترتيبها هو ترتيبها في القايمة الجانبية.
const PAGES = [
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
  soon({
    id: "quiz", title: "اختبار الفهم", iconName: "quiz",
    description: "تقييم ذكي لإجابات الطلاب.",
    items: ["الدكتور يكتب نقاط الإجابة", "تقييم بالذكاء الاصطناعي", "أكتر مفهوم ضعيف في الفصل"],
  }),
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
];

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
      data = await (await fetch(page.endpoint)).json();
      setStatus(true);
    } catch {
      setStatus(false);
    }
  }

  const key = JSON.stringify(data);
  if (!animate && key === lastJson) return; // مفيش تغيير، منرسمش تاني
  lastJson = key;

  view.dataset.anim = animate ? "on" : "off";
  view.innerHTML = page.render(data);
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

// ===== تشغيل =====
go(pageFromHash());
setInterval(() => current && render(false), REFRESH_MS);
