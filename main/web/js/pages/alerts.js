import { icon } from "../icons.js";
import { api, can, esc } from "../util.js";

function identity(alert, me) {
  if (alert.info) {
    return `<div class="id-info"><b>${esc(alert.info.name)}</b><span dir="ltr">${esc(alert.info.phone)}</span></div>`;
  }
  if (can(me, "alerts:identify")) {
    return `<button class="btn" data-identify="${esc(alert.id)}">تعرّف على الشخص</button>`;
  }
  return `<small>لسه متعرفش</small>`;
}

function card(alert, me, i) {
  const [main, ...rest] = alert.images;
  const thumbs = rest.map((src) => `<img src="${esc(src)}" alt="">`).join("");
  return `
    <div class="card alert-card rise" style="--i:${i}">
      <div class="alert-main">
        ${main ? `<img src="${esc(main)}" alt="">` : ""}
        <span class="badge">شخص غريب</span>
      </div>
      ${thumbs ? `<div class="thumbs">${thumbs}</div>` : ""}
      <div class="alert-body">
        <div><b>${esc(alert.id)}</b><br><small>${esc(alert.time)}</small></div>
        ${identity(alert, me)}
      </div>
    </div>`;
}

export default {
  id: "alerts",
  title: "التنبيهات",
  icon: "alerts",
  endpoint: "/api/alerts",

  render(data, me) {
    if (!data) return `<div class="empty">${icon("alerts")}<h2>السيرفر مش متصل</h2></div>`;
    if (!data.length) {
      return `<div class="empty rise">${icon("alerts")}<h2>مفيش أشخاص غرباء</h2>
              <p>لما الكاميرا تلقط وش مش معروف هيظهر هنا.</p></div>`;
    }
    return `<div class="grid alerts-grid">${data.map((a, i) => card(a, me, i)).join("")}</div>`;
  },
};

// ===== نافذة التعريف: بتتعمل مرة واحدة برا الصفحة، عشان التحديث التلقائي ميمسحش اللي بيتكتب =====
const dialog = document.createElement("dialog");
dialog.className = "identify";
dialog.innerHTML = `
  <form method="dialog" id="identify-form" autocomplete="off">
    <h2>تعريف الشخص <span id="identify-label"></span></h2>
    <label>الاسم<input class="field" name="name" required maxlength="80"></label>
    <label>رقم التليفون<input class="field" name="phone" type="tel" dir="ltr" placeholder="01012345678" required></label>
    <p id="identify-error" class="form-error" role="alert"></p>
    <div class="actions">
      <button class="btn danger" type="button" id="identify-cancel">إلغاء</button>
      <button class="btn" type="submit">حفظ</button>
    </div>
  </form>`;
document.body.appendChild(dialog);

const form = dialog.querySelector("#identify-form");
const error = dialog.querySelector("#identify-error");
let currentLabel = "";

document.addEventListener("click", (event) => {
  const button = event.target.closest("[data-identify]");
  if (!button) return;
  currentLabel = button.dataset.identify;
  dialog.querySelector("#identify-label").textContent = currentLabel;
  error.textContent = "";
  form.reset();
  dialog.showModal();
});

dialog.querySelector("#identify-cancel").addEventListener("click", () => dialog.close());

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    await api(`/api/alerts/${encodeURIComponent(currentLabel)}/identify`, {
      method: "POST",
      body: JSON.stringify({ name: form.name.value, phone: form.phone.value }),
    });
    dialog.close();
    window.dispatchEvent(new Event("refresh"));
  } catch (problem) {
    error.textContent = problem.message;
  }
});
