// "Reading comfort" preferences, kept in this browser only.
(function () {
  var KEY = "ld-prefs";
  var prefs = {};
  try { prefs = JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { prefs = {}; }

  function apply() {
    ["large", "spaced", "tint"].forEach(function (name) {
      if (prefs[name]) document.documentElement.setAttribute("data-" + name, "on");
      else document.documentElement.removeAttribute("data-" + name);
    });
  }
  apply();

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("[data-pref]").forEach(function (box) {
      box.checked = !!prefs[box.dataset.pref];
      box.addEventListener("change", function () {
        prefs[box.dataset.pref] = box.checked;
        try { localStorage.setItem(KEY, JSON.stringify(prefs)); } catch (e) {}
        apply();
      });
    });
    // Confirm before destructive actions (CSP forbids inline handlers).
    document.querySelectorAll("[data-confirm]").forEach(function (btn) {
      btn.addEventListener("click", function (ev) {
        if (!window.confirm(btn.dataset.confirm)) ev.preventDefault();
      });
    });
  });
})();
