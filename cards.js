/* Share cards + editorial queue link on the front page (was inline in index.html). */
(function () {
  "use strict";
  fetch("cards/index.json", { cache: "no-cache" })
    .then(function (r) { return r.ok ? r.json() : null; })
    .then(function (d) {
      if (!d) return;
      var grid = document.getElementById("card-grid");
      (d.cards || []).forEach(function (c) {
        var fig = document.createElement("figure");
        fig.className = "share-card";
        var img = document.createElement("img");
        img.src = c.file; img.alt = c.headline; img.loading = "lazy";
        var cap = document.createElement("figcaption");
        var a = document.createElement("a");
        a.href = c.url; a.rel = "noopener noreferrer"; a.target = "_blank";
        a.textContent = c.source + " \u00b7 " + c.date + " \u00b7 published \u00b7 Matthew edits later";
        cap.appendChild(a); fig.appendChild(img); fig.appendChild(cap);
        grid.appendChild(fig);
      });
      if (d.editorial_queue) {
        var p = document.getElementById("editorial-link");
        var link = document.createElement("a");
        link.href = "https://github.com/kairos-coder/maine-first/blob/main/" + d.editorial_queue;
        link.textContent = "Today's editorial queue (" + d.date + ") \u2014 scaffolds, finished by hand";
        p.appendChild(link);
      }
    })
    .catch(function () {});
})();
