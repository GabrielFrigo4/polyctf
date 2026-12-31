(function () {
  "use strict";

  document.addEventListener("DOMContentLoaded", function () {
    var host = window.location.hostname || "";
    var isLocal = host === "127.0.0.1" || host === "localhost" || window.location.protocol === "file:";
    if (isLocal) {
      var localBar = document.getElementById("local-play-bar");
      if (localBar) {
        localBar.hidden = false;
      }
    }

    var verBadge = document.getElementById("site-version");
    if (!verBadge || !window.fetch || window.location.protocol === "file:") return;

    var sources = [
      "/VERSION",
      "../VERSION",
      "https://raw.githubusercontent.com/GabrielFrigo4/polyctf/main/VERSION"
    ];

    function tryNext(idx) {
      if (idx >= sources.length) return;
      fetch(sources[idx], { cache: "no-store" })
        .then(function (r) {
          if (!r.ok) throw new Error("status");
          return r.text();
        })
        .then(function (txt) {
          var v = (txt || "").trim();
          if (v && v.length < 32 && v.indexOf("<") === -1) {
            verBadge.textContent = "v" + v;
            verBadge.hidden = false;
          } else {
            tryNext(idx + 1);
          }
        })
        .catch(function () {
          tryNext(idx + 1);
        });
    }

    tryNext(0);
  });
})();
