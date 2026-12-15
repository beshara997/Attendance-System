// دوال صغيرة مشتركة بين الصفحات.
export const esc = (value) =>
  String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

const never = () => new Promise(() => {});

// fetch بيرجع JSON، ولو الجلسة خلصت بيودّي لصفحة الدخول، ولو فيه خطأ بيرمي رسالة السيرفر.
export async function api(url, options = {}) {
  const response = await fetch(url, {
    ...options,
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
  });
  if (response.status === 401) {
    location.replace("/login.html");
    await never();
  }
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(typeof body.detail === "string" ? body.detail : "حصلت مشكلة، جرّب تاني.");
  return body;
}

export const can = (me, needed) =>
  [].concat(needed).some((p) => me.permissions.includes("*") || me.permissions.includes(p));
