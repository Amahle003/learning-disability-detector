// Live "x of y answered" counter for the questionnaire.
document.addEventListener("DOMContentLoaded", function () {
  var form = document.getElementById("assessment-form");
  if (!form) return;
  var total = parseInt(form.dataset.total, 10);
  var bar = document.getElementById("progress");
  var text = document.getElementById("progress-text");

  function update() {
    var names = {};
    form.querySelectorAll("input[type=radio]:checked").forEach(function (r) { names[r.name] = true; });
    var done = Object.keys(names).length;
    bar.value = done;
    text.textContent = done + " of " + total + " answered";
  }
  form.addEventListener("change", update);
  update();
});
