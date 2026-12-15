/* নতুন হোম: "আজ দাম কমেছে"-র বাজার ট্যাব, খোঁজার ঘরের উদাহরণ পালা করে। */
(function () {
  var tabs = document.querySelectorAll(".nh-tabs [role=tab]");
  [].forEach.call(tabs, function (b) {
    b.addEventListener("click", function () {
      var t = b.getAttribute("data-t");
      [].forEach.call(tabs, function (x) { x.setAttribute("aria-selected", x === b ? "true" : "false"); });
      [].forEach.call(document.querySelectorAll(".nh-drops"), function (p) { p.hidden = p.getAttribute("data-p") !== t; });
    });
  });
  var q = document.getElementById("nh-q");
  if (q && q.getAttribute("data-rot") && !(window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches)) {
    var list = q.getAttribute("data-rot").split("|"), i = 0;
    setInterval(function () {
      if (document.activeElement === q || q.value) return;
      i = (i + 1) % list.length;
      q.setAttribute("placeholder", "যেমন: " + list[i]);
    }, 2600);
  }
})();
