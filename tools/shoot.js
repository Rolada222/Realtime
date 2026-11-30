// R.G.FORGE | discord channel 1554904443055509504
// Visual + sanity sweep: every page at 8 widths -> horizontal overflow, broken images,
// console errors, missing h1/title/description; screenshots for the chosen pages.
// usage: NODE_PATH=<dir with playwright-core> node tools/shoot.js http://127.0.0.1:8099/Realtime/ out_dir [shots]
const { chromium } = require("playwright-core");
const fs = require("fs");
const base = process.argv[2], out = process.argv[3], doShots = process.argv[4] === "shots";
const WIDTHS = [320, 360, 390, 430, 768, 1024, 1440, 1920];
const PAGES = ["", "shop/", "men/", "women/", "watch/kademan-silver-clasic/", "watch/mini-focus-rose/", "watch/t-goer-automatic-mechanical-watch/",
  "guides/", "guides/quartz-vs-automatic/", "guides/watch-care/", "delivery/", "wishlist/"];
const SHOTS = { "": [390, 1440], "shop/": [390, 1440], "watch/kademan-silver-clasic/": [390, 1440] };
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const exe = fs.readdirSync(process.env.HOME + "/.cache/ms-playwright").find(d => d.startsWith("chromium-"));
  const browser = await chromium.launch({ executablePath: `${process.env.HOME}/.cache/ms-playwright/${exe}/chrome-linux/chrome` });
  const problems = [];
  for (const w of WIDTHS) {
    const ctx = await browser.newContext({ viewport: { width: w, height: 900 }, deviceScaleFactor: 1 });
    const page = await ctx.newPage();
    const errs = [];
    page.on("console", m => { if (m.type() === "error") errs.push(m.text()); });
    page.on("pageerror", e => errs.push(String(e)));
    for (const p of PAGES) {
      errs.length = 0;
      const r = await page.goto(base + p, { waitUntil: "networkidle" });
      if (!r || r.status() !== 200) problems.push(`${w} ${p} HTTP ${r && r.status()}`);
      // load lazy images
      await page.evaluate(async () => { for (let y = 0; y < document.body.scrollHeight; y += 600) { window.scrollTo(0, y); await new Promise(r => setTimeout(r, 80)); } window.scrollTo(0, 0); });
      await page.evaluate(() => document.querySelectorAll("img[loading=lazy]").forEach(i => { i.loading = "eager"; })); await page.waitForLoadState("networkidle"); await page.waitForTimeout(400);
      const info = await page.evaluate(() => ({
        overflow: document.documentElement.scrollWidth - window.innerWidth,
        wide: [...document.querySelectorAll("body *")].filter(e => { const r = e.getBoundingClientRect(); return r.width && r.right > window.innerWidth + 1 && getComputedStyle(e).position !== "fixed" && !e.closest(".thumbs,.drawer,.filters,dialog"); }).slice(0, 3).map(e => e.tagName + "." + e.className),
        broken: [...document.images].filter(i => i.complete && i.naturalWidth === 0 && i.getAttribute("src")).map(i => i.src),
        h1: document.querySelectorAll("h1").length, title: document.title, desc: (document.querySelector('meta[name=description]') || {}).content || "",
        smallTargets: [...document.querySelectorAll("a,button,input,select")].filter(e => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e); return r.width && r.height && s.visibility !== "hidden" && !e.closest(".drawer,.filters:not(.open),dialog,.sticky-buy,.footer,.crumbs,.announce,p,li") && (r.height < 24 || r.width < 24); }).slice(0, 3).map(e => e.tagName + ":" + (e.textContent || "").trim().slice(0, 20)),
      }));
      if (info.overflow > 0) problems.push(`${w} ${p} horizontal overflow ${info.overflow}px ${info.wide.join(" ")}`);
      if (info.broken.length) problems.push(`${w} ${p} broken images ${info.broken.join(" ")}`);
      if (info.h1 !== 1) problems.push(`${w} ${p} h1 count ${info.h1}`);
      if (!info.title || !info.desc) problems.push(`${w} ${p} missing title/description`);
      if (w === 390 && info.smallTargets.length) problems.push(`${w} ${p} small tap targets ${info.smallTargets.join(" | ")}`);
      if (errs.length) problems.push(`${w} ${p} console: ${errs.slice(0, 2).join(" | ")}`);
      if (doShots && SHOTS[p] && SHOTS[p].includes(w)) {
        await page.screenshot({ path: `${out}/${(p || "home").replace(/\//g, "_")}${w}.png`, fullPage: true });
      }
    }
    await ctx.close();
  }
  await browser.close();
  console.log(problems.length ? problems.join("\n") : "NO PROBLEMS");
  console.log(`checked ${PAGES.length} pages x ${WIDTHS.length} widths`);
})().catch(e => { console.error(e); process.exit(1); });
