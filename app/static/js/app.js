// Confirmation before submitting a form that has data-confirm="message"
(function () {
  document.addEventListener("submit", function (event) {
    var form = event.target;
    var message = form && form.getAttribute ? form.getAttribute("data-confirm") : null;
    if (message && !window.confirm(message)) {
      event.preventDefault();
    }
  });
})();

// Sidebar toggle on small screens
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