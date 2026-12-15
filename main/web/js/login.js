const form = document.querySelector("#login");
const message = document.querySelector("#message");

// لو الجلسة لسه شغالة، منعرضش صفحة الدخول
fetch("/api/me").then((response) => { if (response.ok) location.replace("/"); });

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = form.querySelector("button");
  button.disabled = true;
  message.textContent = "";

  try {
    const response = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username: form.username.value, password: form.password.value }),
    });
    if (response.ok) return location.replace("/");

    const body = await response.json().catch(() => ({}));
    message.textContent = typeof body.detail === "string" ? body.detail : "حصلت مشكلة، جرّب تاني.";
  } catch {
    message.textContent = "السيرفر مش متصل.";
  }
  button.disabled = false;
});
