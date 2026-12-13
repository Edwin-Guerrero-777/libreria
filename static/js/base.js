console.log("¡JavaScript cargado!");

document.getElementById("anio").textContent = new Date().getFullYear();

document.querySelectorAll(".navbar .nav-link").forEach((enlace) => {
  if (enlace.getAttribute("href") === window.location.pathname) {
    enlace.classList.add("active");
    enlace.setAttribute("aria-current", "page");
  }
});
