document.addEventListener("DOMContentLoaded", () => {
  const toggle = document.getElementById("menuToggle");
  const sidebar = document.getElementById("sidebar");
  if (toggle && sidebar) {
    toggle.addEventListener("click", () => sidebar.classList.toggle("sidebar-open"));
  }

  document.querySelectorAll('input[type="file"][multiple]').forEach((input) => {
    input.addEventListener("change", () => {
      if (input.files.length > 3) {
        input.setCustomValidity("Choose no more than three documents.");
      } else {
        input.setCustomValidity("");
      }
    });
  });
});
