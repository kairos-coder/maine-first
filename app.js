(function () {
  "use strict";

  var REFRESH_MS = 10 * 60 * 1000;
  var stamp = document.getElementById("stamp");
  var splashEl = document.getElementById("splash");
  var tickerTrack = document.getElementById("ticker-track");
  var cols = [1, 2, 3].map(function (n) { return document.getElementById("col-" + n); });

  function safeUrl(u) {
    try {
      var x = new URL(u);
      return x.protocol === "https:" || x.protocol === "http:" ? x.href : null;
    } catch (e) {
      return null;
    }
  }

  function ago(iso) {
    if (!iso) return "";
    var mins = Math.round((Date.now() - new Date(iso).getTime()) / 60000);
    if (isNaN(mins) || mins < 0) return "";
    if (mins < 60) return Math.max(mins, 1) + "m ago";
    var hrs = Math.round(mins / 60);
    if (hrs < 24) return hrs + "h ago";
    return Math.round(hrs / 24) + "d ago";
  }

  function sourceLine(item) {
    var span = document.createElement("span");
    span.className = "src";
    var when = ago(item.published);
    span.textContent = [item.source, when].filter(Boolean).join(", ");
    return span;
  }

  function anchor(item) {
    var href = safeUrl(item.url);
    if (!href) return null;
    var a = document.createElement("a");
    a.href = href;
    a.rel = "noopener noreferrer";
    a.target = "_blank";
    a.textContent = item.title;
    return a;
  }


  function renderTicker(data) {
    if (!tickerTrack) return;
    tickerTrack.textContent = "";
    var items = [];
    if (data.splash) items.push(data.splash);
    items = items.concat(data.items || []);
    items = items.filter(function (item) { return item && item.title && safeUrl(item.url); }).slice(0, 30);
    if (!items.length) { document.getElementById("ticker").style.display = "none"; return; }
    document.getElementById("ticker").style.display = "";
    // Two copies for a seamless -50% loop; second copy hidden from AT/tab order.
    for (var copy = 0; copy < 2; copy++) {
      items.forEach(function (item) {
        var a = anchor(item);
        a.className = "ticker-item";
        a.textContent = "";
        var title = document.createElement("span");
        title.textContent = item.title;
        a.appendChild(title);
        if (item.source) {
          var src = document.createElement("span");
          src.className = "ticker-src";
          src.textContent = item.source;
          a.appendChild(src);
        }
        if (copy === 1) { a.setAttribute("aria-hidden", "true"); a.tabIndex = -1; }
        tickerTrack.appendChild(a);
        var sep = document.createElement("span");
        sep.className = "ticker-sep";
        sep.textContent = "\u25cf";
        sep.setAttribute("aria-hidden", "true");
        tickerTrack.appendChild(sep);
      });
    }
    var chars = items.reduce(function (n, item) { return n + item.title.length + 24; }, 0);
    tickerTrack.style.setProperty("--ticker-duration", Math.max(45, Math.round(chars / 7)) + "s");
  }

  function render(data) {
    renderTicker(data);
    splashEl.textContent = "";
    cols.forEach(function (c) { c.textContent = ""; });

    if (data.splash) {
      var sa = anchor(data.splash);
      if (sa) {
        var stag = document.createElement("span"); stag.className = "tag tag-wire"; stag.textContent = "WIRE";
        splashEl.appendChild(stag); splashEl.appendChild(document.createElement("br"));
        splashEl.appendChild(sa);
        var sl = sourceLine(data.splash);
        splashEl.appendChild(sl);
      }
    }

    var items = data.items || [];
    var per = Math.ceil(items.length / 3) || 1;
    items.forEach(function (item, i) {
      var a = anchor(item);
      if (!a) return;
      var li = document.createElement("li");
      var tag = document.createElement("span"); tag.className = "tag tag-wire"; tag.textContent = "WIRE";
      li.appendChild(tag); li.appendChild(document.createElement("br"));
      li.appendChild(a);
      li.appendChild(sourceLine(item));
      cols[Math.min(Math.floor(i / per), 2)].appendChild(li);
    });

    if (!data.splash && !items.length) {
      stamp.textContent = "No stories yet. The first refresh runs within half an hour.";
    } else if (data.updated) {
      stamp.textContent = "Updated " + new Date(data.updated).toLocaleString([], {
        weekday: "short", hour: "numeric", minute: "2-digit"
      });
    } else {
      stamp.textContent = "";
    }
  }

  function load() {
    fetch("feed.json", { cache: "no-cache" })
      .then(function (r) {
        if (!r.ok) throw new Error("HTTP " + r.status);
        return r.json();
      })
      .then(render)
      .catch(function () {
        stamp.textContent = "Couldn't load feed.json. Reload to try again.";
      });
  }

  load();
  setInterval(load, REFRESH_MS);
})();
