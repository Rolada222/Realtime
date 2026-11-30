// R.G.FORGE | discord channel 1554904443055509504
// Click test of the real features: filters, search, sort, wishlist, gallery, lightbox, menu, buy link.
const { chromium } = require("playwright-core"); const fs = require("fs");
const base = process.argv[2]; let fails = 0;
const ok = (c, m) => { console.log((c ? "PASS " : "FAIL ") + m); if (!c) fails++; };
(async () => {
  const exe = fs.readdirSync(process.env.HOME + "/.cache/ms-playwright").find(d => d.startsWith("chromium-"));
  const b = await chromium.launch({ executablePath: `${process.env.HOME}/.cache/ms-playwright/${exe}/chrome-linux/chrome` });
  for (const w of [1440, 390]) {
    const ctx = await b.newContext({ viewport: { width: w, height: 900 }, hasTouch: w < 500 });
    const p = await ctx.newPage(); const errs = []; p.on("pageerror", e => errs.push(String(e)));
    const cards = () => p.locator("#grid .card").count();
    await p.goto(base + "shop/", { waitUntil: "networkidle" });
    ok(await cards() === 14, `${w} shop shows 14`);
    if (w < 1025) { await p.click("#filter-open"); ok(await p.locator("#filters.open").count() === 1, `${w} filter drawer opens`); }
    await p.check('#filters input[name=g][value=women]');
    ok(await cards() === 8, `${w} women filter -> 8 (got ${await cards()})`);
    await p.check('#filters input[name=b][value=mini-focus]');
    ok(await cards() === 4, `${w} women+Mini Focus -> 4`);
    ok(p.url().includes("g=women") && p.url().includes("b=mini-focus"), `${w} filters kept in URL`);
    if (w < 1025) { await p.click("#filters .filters-actions [data-filter-close]"); }
    await p.click("#chips .chip >> nth=0");
    ok(await cards() === 4 || await cards() === 4, `${w} chip removes a filter`);
    await p.goto(base + "shop/?pr=0-250", { waitUntil: "networkidle" });
    ok(await cards() === 6, `${w} price link 250-მდე -> 6`);
    await p.goto(base + "men/", { waitUntil: "networkidle" });
    ok(await cards() === 9, `${w} men page -> 9`);
    await p.goto(base + "shop/?q=" + encodeURIComponent("კადემან ოქრო"), { waitUntil: "networkidle" });
    const nq = await cards(); ok(nq >= 2 && nq <= 5, `${w} Georgian search 'კადემან ოქრო' -> ${nq}`);
    await p.goto(base + "shop/?q=automatic", { waitUntil: "networkidle" });
    ok(await cards() === 1, `${w} English search 'automatic' -> 1`);
    await p.goto(base + "shop/", { waitUntil: "networkidle" });
    await p.selectOption("#sort", "price-asc");
    const prices = await p.$$eval("#grid .price", e => e.map(x => parseInt(x.textContent)));
    ok(prices.every((v, i) => !i || prices[i - 1] <= v), `${w} sort price ascending`);
    // wishlist
    await p.click("#grid .card .wish >> nth=0");
    ok(await p.locator("[data-wish-count]").first().textContent() === "1", `${w} wishlist count 1`);
    await p.goto(base + "wishlist/", { waitUntil: "networkidle" });
    ok(await cards() === 1, `${w} wishlist page shows 1`);
    await p.click("#grid .card .wish"); ok(await cards() === 0 && await p.locator("#empty").isVisible(), `${w} remove from wishlist -> empty`);
    // product page
    await p.goto(base + "watch/kademan-silver-clasic/", { waitUntil: "networkidle" });
    ok((await p.getAttribute("#add-btn", "href")) === "https://realtime.ge/cart/?add-to-cart=2581", `${w} buy link -> realtime.ge cart id 2581`);
    const s0 = await p.getAttribute("#main-img img", "src");
    await p.click(".thumbs button >> nth=1");
    ok((await p.getAttribute("#main-img img", "src")) !== s0, `${w} thumbnail switches photo`);
    await p.click("#main-img"); ok(await p.locator("#lightbox[open]").count() === 1, `${w} lightbox opens`);
    await p.keyboard.press("ArrowRight"); await p.keyboard.press("Escape");
    ok(await p.locator("#lightbox[open]").count() === 0, `${w} lightbox closes with Esc`);
    const ld = await p.$$eval('script[type="application/ld+json"]', e => e.map(x => JSON.parse(x.textContent)["@type"]));
    ok(ld.includes("Product") && ld.includes("BreadcrumbList"), `${w} Product + Breadcrumb data`);
    if (w < 500) {
      await p.evaluate(() => window.scrollTo(0, 1800)); await p.waitForTimeout(400);
      ok(await p.locator("#sticky-buy.show").count() === 1, `${w} sticky buy bar appears after scrolling`);
      await p.click("#menu-btn"); ok(await p.locator("#drawer.open").count() === 1, `${w} menu opens`);
      await p.keyboard.press("Escape"); ok(await p.locator("#drawer.open").count() === 0, `${w} menu closes`);
    } else {
      await p.click("#search-btn"); await p.fill("#q-top", "mini focus"); await p.press("#q-top", "Enter");
      await p.waitForLoadState("networkidle"); ok(await cards() === 4, `${w} header search 'mini focus' -> 4`);
    }
    ok(!errs.length, `${w} no script errors ${errs.join(" | ")}`);
    await ctx.close();
  }
  await b.close(); console.log(fails ? `${fails} FAILED` : "ALL PASS"); process.exit(fails ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
