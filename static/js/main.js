/* ==========================================================
   JS base: tema oscuro/claro, sidebar, modales y flash.
   ========================================================== */

// ---- Tema oscuro / claro (persistente) ----
(function () {
  const saved = localStorage.getItem("tema") || "light";
  document.documentElement.setAttribute("data-theme", saved);
})();

function toggleTema() {
  const html = document.documentElement;
  const nuevo = html.getAttribute("data-theme") === "dark" ? "light" : "dark";
  html.setAttribute("data-theme", nuevo);
  localStorage.setItem("tema", nuevo);
  const t = document.getElementById("tema-label");
  if (t) t.textContent = nuevo === "dark" ? "Claro" : "Oscuro";
}

// ---- Sidebar movil ----
function toggleSidebar() {
  document.querySelector(".sidebar")?.classList.toggle("open");
}

// ---- Modales genericos ----
function abrirModal(id) {
  document.getElementById(id)?.classList.add("open");
}
function cerrarModal(id) {
  document.getElementById(id)?.classList.remove("open");
}
// Cerrar al hacer clic en el fondo
document.addEventListener("click", (e) => {
  if (e.target.classList.contains("modal-bg")) {
    e.target.classList.remove("open");
  }
});

/**
 * Abre un modal de formulario y rellena los campos a partir de un objeto data.
 * Si data es null, limpia el formulario (modo "nuevo").
 */
function editarRegistro(modalId, data) {
  const modal = document.getElementById(modalId);
  if (!modal) return;
  const form = modal.querySelector("form");
  if (form) {
    form.reset();
    if (data) {
      Object.keys(data).forEach((k) => {
        const el = form.elements[k];
        if (!el) return;
        if (el.type === "checkbox") el.checked = !!data[k];
        else el.value = data[k] == null ? "" : data[k];
      });
    } else {
      const idField = form.elements["id"];
      if (idField) idField.value = "";
    }
  }
  abrirModal(modalId);
}

// ---- Auto-ocultar mensajes flash ----
setTimeout(() => {
  document.querySelectorAll(".flash").forEach((f) => {
    f.style.transition = "opacity .4s";
    f.style.opacity = "0";
    setTimeout(() => f.remove(), 400);
  });
}, 3500);

// ---- Confirmacion de borrado ----
function confirmarBorrado(msg) {
  return confirm(msg || "¿Seguro que deseas eliminar este registro?");
}

// ---- Notificaciones (toast) ----
window.showToast = function (msg, tipo) {
  let zone = document.querySelector(".flash-zone");
  if (!zone) {
    zone = document.createElement("div");
    zone.className = "flash-zone";
    document.body.appendChild(zone);
  }
  const el = document.createElement("div");
  el.className = "flash " + (tipo === "error" ? "error" : "success");
  el.textContent = msg;
  zone.appendChild(el);
  setTimeout(() => {
    el.style.transition = "opacity .4s";
    el.style.opacity = "0";
    setTimeout(() => el.remove(), 400);
  }, 3000);
};
