import { icon } from "../icons.js";
import { esc } from "../util.js";

const STATUS_TEXT = { present: "حضر", absent: "ما حضرش", none: "—" };
const ROLE_TEXT = { admin: "أدمن", leader: "ليدر", user: "مستخدم" };

// صفحة "بياناتي": المستخدم بيشوف بياناته هو بس، والسيرفر هو اللي بيحدد الصف بتاعه.
export default {
  id: "me",
  title: "بياناتي",
  icon: "enroll",
  endpoint: "/api/me/attendance",

  render(data, me) {
    if (!data) return `<div class="empty">${icon("enroll")}<h2>السيرفر مش متصل</h2></div>`;

    const student = data.student;
    const days = student
      ? Object.entries(student.history).map(([day, status]) =>
          `<div><span class="chip ${status}">${STATUS_TEXT[status]}</span>${esc(day.slice(5))}</div>`).join("")
      : "";

    return `
      <div class="card me-card rise" style="--i:0">
        <dl>
          <dt>الاسم</dt><dd>${esc(me.name)}</dd>
          <dt>اسم المستخدم</dt><dd>${esc(me.username)}</dd>
          <dt>الدور</dt><dd>${esc(ROLE_TEXT[me.role] || me.role)}</dd>
          <dt>رقم الطالب</dt><dd>${esc(me.student_id || "غير مربوط")}</dd>
          ${student ? `<dt>حضور النهارده</dt><dd><span class="chip ${student.status}">${STATUS_TEXT[student.status]}</span> ${esc(student.time)}</dd>` : ""}
        </dl>
        ${student ? `<div><small class="admin-note">آخر الأيام</small><div class="me-days">${days}</div></div>`
                  : `<p class="admin-note">حسابك لسه مش مربوط برقم طالب. كلم الأدمن عشان يربطه وتشوف حضورك هنا.</p>`}
      </div>`;
  },
};
