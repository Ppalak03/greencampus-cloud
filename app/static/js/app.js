(function () {
  var sidebar = document.getElementById("gc-sidebar");
  var backdrop = document.getElementById("gc-backdrop");
  var button = document.getElementById("gc-sidebar-toggle");
  if (!sidebar || !backdrop || !button) return;

  function setOpen(open) {
    sidebar.classList.toggle("open", open);
    backdrop.classList.toggle("show", open);
    button.setAttribute("aria-expanded", open ? "true" : "false");
  }

  button.addEventListener("click", function () {
    setOpen(!sidebar.classList.contains("open"));
  });
  backdrop.addEventListener("click", function () { setOpen(false); });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") setOpen(false);
  });
})();