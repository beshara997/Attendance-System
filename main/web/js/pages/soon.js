import { icon } from "../icons.js";

// صفحة "قريباً" جاهزة. لما الميزة تتبني، بنستبدلها بصفحة حقيقية.
export function soon({ id, title, iconName, description, items }) {
  return {
    id,
    title,
    icon: iconName,
    soon: true,
    render() {
      return `
        <div class="card soon-card rise" style="--i:0">
          <div class="empty">
            ${icon(iconName)}
            <h2>${title}</h2>
            <span class="badge">قيد التطوير</span>
            <p>${description}</p>
          </div>
          <ul>${items.map((t) => `<li>${t}</li>`).join("")}</ul>
        </div>`;
    },
  };
}
