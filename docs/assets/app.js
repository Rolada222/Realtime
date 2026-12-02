/* REALTIME storefront - R.G.FORGE | discord channel 1554904443055509504
   Small, dependency-free: wishlist, menu/search, catalogue filters, gallery, sticky buy. */
(function () {
  "use strict";
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var BASE = document.documentElement.getAttribute("data-base") || "/";

  /* ---------- storage (never trusted, never required) ---------- */
  function load(k, d) { try { var v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } }
  function save(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }

  /* ---------- toast ---------- */
  var toastT;
  function toast(msg) {
    var t = $("#toast"); if (!t) return;
    t.textContent = msg; t.classList.add("show");
    clearTimeout(toastT); toastT = setTimeout(function () { t.classList.remove("show"); }, 2200);
  }

  /* ---------- wishlist ---------- */
  var WK = "rt_wish";
  function wish() { var w = load(WK, []); return Array.isArray(w) ? w : []; }
  function paintWish() {
    var w = wish();
    $$("[data-wish]").forEach(function (b) {
      var on = w.indexOf(b.getAttribute("data-wish")) > -1;
      b.setAttribute("aria-pressed", on ? "true" : "false");
      b.setAttribute("aria-label", on ? "სურვილების სიიდან წაშლა" : "სურვილების სიაში დამატება");
    });
    $$("[data-wish-count]").forEach(function (c) { c.textContent = w.length; c.hidden = !w.length; });
  }
  document.addEventListener("click", function (e) {
    var b = e.target.closest("[data-wish]"); if (!b) return;
    e.preventDefault();
    var id = b.getAttribute("data-wish"), w = wish(), i = w.indexOf(id);
    if (i > -1) { w.splice(i, 1); toast("წაიშალა სურვილების სიიდან"); } else { w.push(id); toast("დაემატა სურვილების სიაში"); }
    save(WK, w); paintWish();
    if (i < 0) { b.classList.remove("pop"); void b.offsetWidth; b.classList.add("pop"); }
    if (document.body.getAttribute("data-page") === "wishlist") renderWishlist();
  });

  /* ---------- menu + search ---------- */
  var drawer = $("#drawer");
  function setDrawer(open) {
    if (!drawer) return;
    drawer.classList.toggle("open", open);
    $("#menu-btn").setAttribute("aria-expanded", open ? "true" : "false");
    if (open) { var f = $("a", drawer); f && f.focus(); }
  }
  $("#menu-btn") && $("#menu-btn").addEventListener("click", function () { setDrawer(true); });
  $$("[data-close-drawer]").forEach(function (b) { b.addEventListener("click", function () { setDrawer(false); }); });
  var sb = $("#searchbar");
  $("#search-btn") && $("#search-btn").addEventListener("click", function () {
    sb.hidden = !sb.hidden; this.setAttribute("aria-expanded", sb.hidden ? "false" : "true");
    if (!sb.hidden) $("input", sb).focus();
  });
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape") return;
    setDrawer(false);
    if (sb && !sb.hidden) sb.hidden = true;
    var fl = $("#filters"); fl && fl.classList.remove("open");
  });

  /* ---------- catalogue ---------- */
  var SYN = {
    "კადემან": "kademan", "კადემანი": "kademan", "მინი ფოკუს": "mini focus", "მინიფოკუს": "mini focus",
    "სკმეი": "skmei", "ტიგოერ": "t-goer", "tgoer": "t-goer", "ქალის": "women", "ქალი": "women", "women": "women", "woman": "women", "ladies": "women",
    "კაცის": "men", "კაცი": "men", "მამაკაცის": "men", "men": "men", "man": "men", "mens": "men",
    "ავტომატური": "automatic", "მექანიკური": "automatic", "mechanical": "automatic", "კვარცი": "quartz", "კვარცის": "quartz",
    "ტყავი": "leather", "ტყავის": "leather", "მეტალი": "metal", "მეტალის": "metal", "steel": "metal",
    "ოქრო": "gold", "ოქროსფერი": "gold", "ვერცხლი": "silver", "ვერცხლისფერი": "silver", "შავი": "black", "ვარდისფერი": "rose"
  };
  function norm(s) { return (s || "").toLowerCase().replace(/[–—\-_.]+/g, " ").replace(/\s+/g, " ").trim(); }
  function expand(q) {
    var n = norm(q), out = [n];
    Object.keys(SYN).forEach(function (k) { if (n.indexOf(k) > -1) out.push(n.split(k).join(SYN[k])); });
    return out;
  }
  function matchQ(p, q) {
    if (!q) return true;
    var hay = norm([p.brand, p.model, p.colour, p.gender.join(" "), p.movement, p.strap || "", p.search].join(" "));
    return expand(q).some(function (v) {
      return v.split(" ").every(function (w) { return !w || hay.indexOf(w) > -1; });
    });
  }

  function initShop() {
    var dataEl = $("#products-data"); if (!dataEl || document.body.getAttribute("data-page") !== "shop") return;
    var all = JSON.parse(dataEl.textContent), grid = $("#grid"), form = $("#filters"), sortSel = $("#sort");
    var preset = JSON.parse(document.body.getAttribute("data-preset") || "{}");
    var params = new URLSearchParams(location.search);
    Object.keys(preset).forEach(function (k) { if (!params.has(k)) params.set(k, preset[k]); });
    // restore checkboxes from URL
    $$("input[type=checkbox]", form).forEach(function (c) {
      var vals = (params.get(c.name) || "").split(",");
      c.checked = vals.indexOf(c.value) > -1;
    });
    if (params.get("sort")) sortSel.value = params.get("sort");
    var q = params.get("q") || "";
    var qIn = $("#q-shop"); if (qIn) qIn.value = q;

    function state() {
      var s = {};
      $$("input[type=checkbox]:checked", form).forEach(function (c) { (s[c.name] = s[c.name] || []).push(c.value); });
      return s;
    }
    function inPrice(p, ranges) {
      return ranges.some(function (r) { var a = r.split("-"), lo = +a[0] || 0, hi = a[1] ? +a[1] : Infinity; return p.price >= lo && p.price < hi; });
    }
    function render() {
      var s = state(); q = qIn ? qIn.value.trim() : q;
      var list = all.filter(function (p) {
        if (s.g && !s.g.some(function (g) { return p.gender.indexOf(g) > -1; })) return false;
        if (s.b && s.b.indexOf(p.brandKey) < 0) return false;
        if (s.mv && s.mv.indexOf(p.movement) < 0) return false;
        if (s.st && s.st.indexOf(p.strap) < 0) return false;
        if (s.sy && s.sy.indexOf(p.style) < 0) return false;
        if (s.pr && !inPrice(p, s.pr)) return false;
        return matchQ(p, q);
      });
      var so = sortSel.value;
      list.sort(function (a, b) {
        if (so === "price-asc") return a.price - b.price || a.order - b.order;
        if (so === "price-desc") return b.price - a.price || a.order - b.order;
        if (so === "new") return b.wc - a.wc;
        return a.order - b.order;
      });
      grid.innerHTML = list.map(function (p) { return p.card; }).join("");
      $("#empty").hidden = !!list.length;
      $("#result-count").textContent = list.length + " საათი";
      // live counts per option, given the other filters
      $$("input[type=checkbox]", form).forEach(function (c) {
        var em = c.parentNode.querySelector("em"); if (!em) return;
        var t = {}; Object.keys(s).forEach(function (k) { if (k !== c.name) t[k] = s[k]; }); t[c.name] = [c.value];
        var n = all.filter(function (p) {
          if (t.g && !t.g.some(function (g) { return p.gender.indexOf(g) > -1; })) return false;
          if (t.b && t.b.indexOf(p.brandKey) < 0) return false;
          if (t.mv && t.mv.indexOf(p.movement) < 0) return false;
          if (t.st && t.st.indexOf(p.strap) < 0) return false;
          if (t.sy && t.sy.indexOf(p.style) < 0) return false;
          if (t.pr && !inPrice(p, t.pr)) return false;
          return matchQ(p, q);
        }).length;
        em.textContent = n;
      });
      // chips
      var chips = $("#chips"); chips.innerHTML = "";
      $$("input[type=checkbox]:checked", form).forEach(function (c) {
        var b = document.createElement("button"); b.type = "button"; b.className = "chip";
        b.textContent = c.parentNode.querySelector("span").textContent + " ×";
        b.addEventListener("click", function () { c.checked = false; update(); });
        chips.appendChild(b);
      });
      if (q) { var b = document.createElement("button"); b.type = "button"; b.className = "chip"; b.textContent = "„" + q + "“ ×"; b.addEventListener("click", function () { qIn.value = ""; update(); }); chips.appendChild(b); }
      // URL without reloads; canonical stays the clean page
      var u = new URLSearchParams();
      Object.keys(s).forEach(function (k) { u.set(k, s[k].join(",")); });
      if (sortSel.value !== "featured") u.set("sort", sortSel.value);
      if (q) u.set("q", q);
      var qs = u.toString();
      history.replaceState(null, "", location.pathname + (qs ? "?" + qs : ""));
      paintWish();
    }
    function update() { render(); }
    form.addEventListener("change", update);
    sortSel.addEventListener("change", update);
    if (qIn) qIn.addEventListener("input", function () { clearTimeout(qIn._t); qIn._t = setTimeout(update, 150); });
    $("#filter-open") && $("#filter-open").addEventListener("click", function () { form.classList.add("open"); var f = $("input", form); f && f.focus(); });
    $$("[data-filter-close]").forEach(function (b) { b.addEventListener("click", function () { form.classList.remove("open"); $("#filter-open").focus(); }); });
    $("#filter-reset") && $("#filter-reset").addEventListener("click", function () { $$("input[type=checkbox]", form).forEach(function (c) { c.checked = false; }); if (qIn) qIn.value = ""; update(); });
    render();
  }

  /* ---------- wishlist page ---------- */
  function renderWishlist() {
    var dataEl = $("#products-data"); if (!dataEl) return;
    var all = JSON.parse(dataEl.textContent), w = wish();
    var list = all.filter(function (p) { return w.indexOf(p.slug) > -1; });
    $("#grid").innerHTML = list.map(function (p) { return p.card; }).join("");
    $("#empty").hidden = !!list.length;
    paintWish();
  }

  /* ---------- product gallery ---------- */
  function initGallery() {
    var g = $("#gallery"); if (!g) return;
    var imgs = JSON.parse(g.getAttribute("data-images")), cur = 0;
    var main = $("#main-img img"), lb = $("#lightbox"), lbImg = $("img", lb);
    function show(i) {
      cur = (i + imgs.length) % imgs.length;
      main.src = imgs[cur].m; main.srcset = imgs[cur].ms;
      $$(".thumbs button", g).forEach(function (b, k) { b.setAttribute("aria-current", k === cur ? "true" : "false"); });
      if (lb.open) lbImg.src = imgs[cur].f;
    }
    $$(".thumbs button", g).forEach(function (b, k) { b.addEventListener("click", function () { show(k); }); });
    $("#main-img").addEventListener("click", function () {
      lbImg.src = imgs[cur].f;
      if (lb.showModal) lb.showModal(); else lb.setAttribute("open", "");
    });
    $("[data-lb-close]", lb).addEventListener("click", function () { lb.close(); });
    $("[data-lb-prev]", lb).addEventListener("click", function () { show(cur - 1); });
    $("[data-lb-next]", lb).addEventListener("click", function () { show(cur + 1); });
    lb.addEventListener("keydown", function (e) { if (e.key === "ArrowLeft") show(cur - 1); if (e.key === "ArrowRight") show(cur + 1); });
    // swipe on the main image (phones)
    var x0 = null;
    main.addEventListener("touchstart", function (e) { x0 = e.touches[0].clientX; }, { passive: true });
    main.addEventListener("touchend", function (e) {
      if (x0 === null) return; var dx = e.changedTouches[0].clientX - x0; x0 = null;
      if (Math.abs(dx) > 40) { show(cur + (dx < 0 ? 1 : -1)); }
    });
  }

  /* ---------- sticky buy bar (phones) ---------- */
  function initSticky() {
    var bar = $("#sticky-buy"), btn = $("#add-btn"); if (!bar || !btn || !("IntersectionObserver" in window)) return;
    document.body.classList.add("has-sticky");
    new IntersectionObserver(function (en) { bar.classList.toggle("show", !en[0].isIntersecting && en[0].boundingClientRect.top < 0); }).observe(btn);
  }

  /* ---------- recently viewed ---------- */
  function trackViewed() {
    var s = document.body.getAttribute("data-product"); if (!s) return;
    var v = load("rt_viewed", []); if (!Array.isArray(v)) v = [];
    v = [s].concat(v.filter(function (x) { return x !== s; })).slice(0, 8); save("rt_viewed", v);
  }

  /* ---------- small shared helpers ---------- */
  var reduce = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  function products() { var d = $("#products-data"); try { return d ? JSON.parse(d.textContent) : []; } catch (e) { return []; } }

  /* ---------- header shadow once the page scrolls ---------- */
  var hdr = $(".header");
  if (hdr) { var onS = function () { hdr.classList.toggle("scrolled", window.scrollY > 8); }; window.addEventListener("scroll", onS, { passive: true }); onS(); }

  /* ---------- watch of the week: changes every Monday without a rebuild ---------- */
  function initWeekly() {
    var panels = $$("#wotw .wotw-in"); if (panels.length < 2) return;
    var now = new Date();
    var days = Math.floor((Date.UTC(now.getFullYear(), now.getMonth(), now.getDate()) - Date.UTC(1970, 0, 5)) / 864e5);
    var i = Math.floor(days / 7) % panels.length;
    panels.forEach(function (p, k) { p.hidden = k !== i; });
  }

  /* ---------- gift finder (home) -> catalogue with the same filters ---------- */
  function initGift() {
    var gf = $("#gift-finder"); if (!gf) return;
    var all = products(), go = $("#gf-go"), n = $("#gf-n"), base = go.getAttribute("href");
    var sel = { g: "", pr: "" };
    function inBand(p, r) { var a = r.split("-"), lo = +a[0] || 0, hi = a[1] ? +a[1] : Infinity; return p.price >= lo && p.price < hi; }
    function upd() {
      var c = all.filter(function (p) { return (!sel.g || p.gender.indexOf(sel.g) > -1) && (!sel.pr || inBand(p, sel.pr)); }).length;
      n.textContent = c;
      var q = []; if (sel.g) q.push("g=" + sel.g); if (sel.pr) q.push("pr=" + sel.pr);
      go.setAttribute("href", base + (q.length ? "?" + q.join("&") : ""));
    }
    $$("[data-gf]", gf).forEach(function (b) {
      b.addEventListener("click", function () {
        var k = b.getAttribute("data-gf"), v = b.getAttribute("data-v");
        sel[k] = sel[k] === v ? "" : v;
        $$('[data-gf="' + k + '"]', gf).forEach(function (o) { o.setAttribute("aria-pressed", o.getAttribute("data-v") === sel[k] ? "true" : "false"); });
        upd();
      });
    });
    upd();
  }

  /* ---------- recently viewed (this device only) ---------- */
  function initRecent() {
    var sec = $("#recent"); if (!sec) return;
    var v = load("rt_viewed", []); if (!Array.isArray(v)) return;
    var me = document.body.getAttribute("data-product");
    var by = {};
    products().forEach(function (p) { by[p.slug] = p; });
    var list = v.filter(function (s) { return s !== me && by[s]; }).slice(0, 4);
    if (!list.length) return;
    $("#recent-grid").innerHTML = list.map(function (s) { return by[s].card; }).join("");
    sec.hidden = false;
    paintWish();
    $("#recent-clear").addEventListener("click", function () { save("rt_viewed", me ? [me] : []); sec.hidden = true; });
  }

  /* ---------- campaign card: once per N days, after a short pause, never over an open menu ---------- */
  function initPromo() {
    var el = $("#promo"); if (!el) return;
    var key = "rt_promo_" + el.getAttribute("data-id"), every = (+el.getAttribute("data-every") || 7) * 864e5;
    var last = load(key, 0); if (last && Date.now() - last < every) return;
    if (/[?&]nopromo/.test(location.search)) return;
    function busy() { return (drawer && drawer.classList.contains("open")) || ($("#filters") && $("#filters").classList.contains("open")) || ($("#lightbox") && $("#lightbox").open); }
    function esc(e) { if (e.key === "Escape") hide(); }
    function hide() {
      el.classList.remove("in"); el.classList.add("out");
      setTimeout(function () { el.hidden = true; }, reduce ? 0 : 280);
      document.removeEventListener("keydown", esc);
    }
    function show() {
      if (busy()) { setTimeout(show, 4000); return; }
      save(key, Date.now());
      el.hidden = false; void el.offsetWidth; el.classList.add("in");
      document.addEventListener("keydown", esc);
    }
    $$("[data-promo-close]", el).forEach(function (b) { b.addEventListener("click", hide); });
    setTimeout(show, (+el.getAttribute("data-delay") || 5) * 1000);
  }

  paintWish();
  initShop();
  initWeekly();
  initGift();
  initRecent();
  initPromo();
  if (document.body.getAttribute("data-page") === "wishlist") renderWishlist();
  initGallery();
  initSticky();
  trackViewed();
})();
