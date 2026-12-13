import { icon } from "../icons.js";

const RING_LENGTH = 326.7; // محيط الدايرة (2 × π × 52)

const hue = (id) => (parseInt(id, 10) * 67 + 190) % 360;

const STATUS_TEXT = { present: "حضر", absent: "ما حضرش", none: "—" };

function row(student, i) {
  const dots = Object.values(student.history).map((s) => `<i class="${s}"></i>`).join("");
  return `
    <div class="row rise" style="--i:${i + 3}">
      <div class="avatar" style="--h:${hue(student.id)}">${student.name.charAt(0).toUpperCase()}</div>
      <div class="who"><b>${student.name}</b><small>ID ${student.id}</small></div>
      <span class="chip ${student.status}">${STATUS_TEXT[student.status]}</span>
      <span class="time">${student.time || "—"}</span>
      <div class="history" title="آخر الأيام">${dots}</div>
    </div>`;
}

export default {
  id: "attendance",
  title: "الحضور",
  icon: "attendance",
  endpoint: "/api/attendance",

  render(data) {
    if (!data) return `<div class="empty">${icon("attendance")}<h2>السيرفر مش متصل</h2></div>`;
    if (!data.total) {
      return `<div class="empty">${icon("attendance")}<h2>مفيش طلاب لسه</h2>
              <p>شغّل برنامج الكاميرا مرة عشان يتعمل جدول الحضور.</p></div>`;
    }

    const absent = data.students.filter((s) => s.status === "absent").length;
    const percent = Math.round((data.present / data.total) * 100);
    const offset = (RING_LENGTH * (1 - data.present / data.total)).toFixed(1);
    const last = data.students.map((s) => s.time).filter(Boolean).sort().pop() || "—";

    return `
      <div class="grid hero">
        <div class="card ring-wrap rise" style="--i:0">
          <svg class="ring" viewBox="0 0 120 120" style="--off:${offset}">
            <defs><linearGradient id="g1" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0" stop-color="#22d3ee"/><stop offset="1" stop-color="#8b5cf6"/>
            </linearGradient></defs>
            <circle class="ring-bg" cx="60" cy="60" r="52"/>
            <circle class="ring-fg" cx="60" cy="60" r="52"/>
          </svg>
          <div class="ring-label"><b>${percent}%</b><small>نسبة الحضور</small></div>
        </div>

        <div class="grid stats">
          <div class="card stat ok rise" style="--i:1"><small>حضروا</small><b>${data.present}</b></div>
          <div class="card stat bad rise" style="--i:2"><small>غابوا</small><b>${absent}</b></div>
          <div class="card stat acc rise" style="--i:3"><small>آخر تسجيل</small><b>${last}</b></div>
        </div>
      </div>

      <div class="card rise" style="--i:4">
        <div class="table-title"><h2>الطلاب</h2><span>${data.today}</span></div>
        ${data.students.map(row).join("")}
      </div>`;
  },
};
