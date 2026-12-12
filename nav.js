/* Maine First shared nav component — single source for every page.
   Usage: <div data-mf-nav data-root="" data-active="warroom"></div>
          <script src="nav.js?v=nav5" defer></script>
   data-root: "" at site root, "../" one level down.
   data-active: editorials|wire|warroom|politicians|local (optional) */
(function () {
  "use strict";
  var GROUPS = [
    ["Read", [["editorials", "Editorials", "index.html#graphics", "graphics"],
              ["wire", "The Wire", "index.html#wire", "wire"]]],
    ["Watch", [["warroom", "Legislative War Room", "warroom.html"],
               ["politicians", "Politicians", "politicians/index.html"],
               ["bills", "Bills", "bills/index.html"],["towns", "Towns", "towns/index.html"],["local", "Local", "local.html"],["sports", "Sports", "sports.html"]]],
    ["Follow", [["fb", "FB Page", "https://www.facebook.com/search/pages?q=Maine%20First"]]],
    ["Estate", [["gaia", "Gaia", "https://kairos-coder.github.io/gaia/"],
                ["divination", "Divination", "https://kairos-coder.github.io/divination/"],
                ["ealdforn", "Ealdforn", "https://kairos-coder.github.io/ealdforn/"]]]
  ];
  function render(host) {
    var root = host.getAttribute("data-root") || "";
    var active = host.getAttribute("data-active") || "";
    var groups = GROUPS.map(function (g) {
      var links = g[1].map(function (l) {
        var href = /^https?:/.test(l[2]) ? l[2] : root + l[2];
        var attrs = ' href="' + href + '"';
        if (l[0] === active) attrs += ' aria-current="page"';
        if (l[3]) attrs += ' data-spy="' + l[3] + '"';
        if (/^https?:/.test(l[2])) attrs += ' rel="noopener"';
        return "<a" + attrs + ">" + l[1] + "</a>";
      }).join("");
      var cls = "mf-group" + (g[0] === "Estate" ? " mf-group-estate" : "");
      return '<div class="' + cls + '" role="group" aria-label="' + g[0] + '">' +
        '<span class="mf-group-label">' + g[0] + "</span>" + links + "</div>";
    }).join("");
    host.innerHTML =
      '<nav class="mf-nav" data-open="false" aria-label="Maine First">' +
      '<div class="mf-nav-inner">' +
      '<a class="mf-brand" href="' + root + 'index.html">' +
      '<span class="mf-sigil" aria-hidden="true">&#127794;</span>MAINE&nbsp;<em>FIRST</em></a>' +
      '<span class="mf-hits" title="Public page hits \u2014 local visits are not counted">' +
      '<span class="mf-hits-dot" aria-hidden="true"></span>' +
      '<span data-mf-hits>\u2014</span>&nbsp;HITS</span>' +
      '<button class="mf-toggle" type="button" aria-expanded="false" aria-controls="mf-groups">Menu</button>' +
      '<div class="mf-groups" id="mf-groups">' + groups + "</div>" +
      "</div></nav>";
    return host.querySelector(".mf-nav");
  }

  /* Hit counter (2026-12-12): counts PUBLIC page hits only.
     Local hosts (localhost, LAN, tailnet, file://) read the number
     without incrementing it, so station/phone testing never inflates it.
     Matthew can opt his own browser out on the public site once with
     ?nocount=1 (undo with ?count=1); stored in localStorage only.
     Backend: Abacus counter API (free, no account, CORS) \u2014 namespace
     kairos-coder-maine-first, key hits. Counts are public/ornamental:
     anyone who knows the namespace could increment it. */
  function isLocalHost(h) {
    return !h || h === "localhost" || /\.local$/.test(h) || h === "::1" ||
      /^127\./.test(h) || /^10\./.test(h) || /^192\.168\./.test(h) ||
      /^172\.(1[6-9]|2\d|3[01])\./.test(h) ||
      /^100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\./.test(h);
  }
  function countHits() {
    var els = document.querySelectorAll("[data-mf-hits]");
    if (!els.length || !window.fetch) return;
    var optOut = false;
    try {
      var q = new URLSearchParams(location.search);
      if (q.has("nocount")) localStorage.setItem("mf-nocount", "1");
      if (q.has("count")) localStorage.removeItem("mf-nocount");
      optOut = localStorage.getItem("mf-nocount") === "1";
    } catch (e) { /* private mode etc: count normally */ }
    var action = (isLocalHost(location.hostname) || optOut) ? "get" : "hit";
    fetch("https://abacus.jasoncameron.dev/" + action +
          "/kairos-coder-maine-first/hits")
      .then(function (r) {
        if (r.status === 404) return { value: 0 }; /* not created yet */
        if (!r.ok) throw new Error(r.status);
        return r.json();
      })
      .then(function (d) {
        var n = Number(d && d.value);
        if (!isFinite(n)) return;
        els.forEach(function (el) { el.textContent = n.toLocaleString("en-US"); });
      })
      .catch(function () { /* counter down: leave the dash, nav still works */ });
  }
  document.querySelectorAll("[data-mf-nav]").forEach(function (host) {
    var nav = render(host);
    var toggle = nav.querySelector(".mf-toggle");
    function setOpen(open) {
      nav.dataset.open = open ? "true" : "false";
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    }
    toggle.addEventListener("click", function () { setOpen(nav.dataset.open !== "true"); });
    nav.addEventListener("click", function (e) { if (e.target.closest("a")) setOpen(false); });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && nav.dataset.open === "true") { setOpen(false); toggle.focus(); }
    });
    document.addEventListener("click", function (e) {
      if (nav.dataset.open === "true" && !nav.contains(e.target)) setOpen(false);
    });
    /* Scrollspy where the front-page sections exist */
    var links = {};
    nav.querySelectorAll("[data-spy]").forEach(function (a) { links[a.dataset.spy] = a; });
    var sections = Object.keys(links).map(function (id) { return document.getElementById(id); }).filter(Boolean);
    if (sections.length && "IntersectionObserver" in window) {
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) {
          if (en.isIntersecting) {
            Object.values(links).forEach(function (a) { a.removeAttribute("aria-current"); });
            links[en.target.id].setAttribute("aria-current", "true");
          }
        });
      }, { rootMargin: "-35% 0px -55% 0px" });
      sections.forEach(function (s) { io.observe(s); });
    }
  });
  countHits();
})();
