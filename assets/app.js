(function () {
  "use strict";

  // Before / After comparison sliders
  var frames = document.querySelectorAll(".ba-frame");
  Array.prototype.forEach.call(frames, function (frame) {
    var range = frame.querySelector(".ba-range");
    if (!range) return;
    function apply() {
      frame.style.setProperty("--pos", range.value + "%");
    }
    range.addEventListener("input", apply);
    range.addEventListener("change", apply);
    apply();
  });

  // Close other FAQ items when one opens (keeps the list tidy on mobile)
  var faqs = document.querySelectorAll(".faq details");
  Array.prototype.forEach.call(faqs, function (d) {
    d.addEventListener("toggle", function () {
      if (!d.open) return;
      Array.prototype.forEach.call(faqs, function (other) {
        if (other !== d) other.open = false;
      });
    });
  });
})();
