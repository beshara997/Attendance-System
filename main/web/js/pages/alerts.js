import { icon } from "../icons.js";

function card(alert, i) {
  const [main, ...rest] = alert.images;
  const thumbs = rest.map((src) => `<img src="${src}" alt="">`).join("");
  return `
    <div class="card alert-card rise" style="--i:${i}">
      <div class="alert-main">
        ${main ? `<img src="${main}" alt="">` : ""}
        <span class="badge">شخص غريب</span>
      </div>
      ${thumbs ? `<div class="thumbs">${thumbs}</div>` : ""}
      <div class="alert-body">
        <div><b>${alert.id}</b><br><small>${alert.time}</small></div>
        <button class="btn" disabled title="هنفعّلها مع التسجيل">تعرّف على الشخص</button>
      </div>
    </div>`;
}

export default {
  id: "alerts",
  title: "التنبيهات",
  icon: "alerts",
  endpoint: "/api/alerts",

  render(data) {
    if (!data) return `<div class="empty">${icon("alerts")}<h2>السيرفر مش متصل</h2></div>`;
    if (!data.length) {
      return `<div class="empty rise">${icon("alerts")}<h2>مفيش أشخاص غرباء</h2>
              <p>لما الكاميرا تلقط وش مش معروف هيظهر هنا.</p></div>`;
    }
    return `<div class="grid alerts-grid">${data.map(card).join("")}</div>`;
  },
};
