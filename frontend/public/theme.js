// Runs before the app, so a dark-theme page never flashes light. A plain file (not inline)
// because the site's Content-Security-Policy allows scripts from 'self' only.
(function () {
  var theme;
  try {
    theme = localStorage.getItem("skillbridge.theme");
  } catch (e) {
    theme = null;
  }
  if (theme !== "light" && theme !== "dark") {
    theme = window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }
  document.documentElement.dataset.theme = theme;
  var meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.content = theme === "dark" ? "#161513" : "#FAF9F6";
})();
