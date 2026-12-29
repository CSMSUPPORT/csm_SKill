// Offline smoke test for HTML built from assets/training.html.
const assert = require("node:assert/strict");
const { pathToFileURL } = require("node:url");
const { resolve } = require("node:path");
const { chromium } = require(require.resolve("playwright", { paths: [process.cwd(), __dirname] }));

async function run() {
  assert(process.argv[2], "Usage: node check_training.cjs delivery.html");
  const browser = await chromium.launch({ channel: process.env.BROWSER_CHANNEL });
  try {
    const page = await browser.newPage({ viewport: { width: 1366, height: 768 }, offline: true });
    page.setDefaultTimeout(3000);
    const issues = [];
    page.on("pageerror", (e) => issues.push(e.message));
    page.on("request", (r) => {
      if (/^https?:/.test(r.url())) issues.push("外部资源 " + new URL(r.url()).origin);
    });
    await page.goto(pathToFileURL(resolve(process.argv[2])).href);
    const review = await page.locator("body").evaluate((body) => {
      const copy = body.cloneNode(true);
      copy.querySelectorAll("script,style").forEach((el) => el.remove());
      return [
        ...new Set(
          copy.textContent.match(
            /演示前检查|快捷键说明|欢迎提问与交流|不计入主讲时间|第\s*\d+\s*[-–—至]\s*\d+\s*分钟/g,
          ) || [],
        ),
      ];
    });
    if (review.length) console.warn("请复核是否保留讲师提示或时间安排", review);
    const pages = await page.locator("main > article").evaluateAll((nodes) =>
      nodes.map((p) => ({
        id: p.id,
        name: p.dataset.name,
        chapter: p.dataset.ch,
        appendix: p.hasAttribute("data-appendix"),
        closing: p.classList.contains("closing"),
        jumps: Array.from(p.querySelectorAll("[data-jump]"), (e) => e.dataset.jump),
      })),
    );
    const end = pages.filter((p) => !p.appendix).length;
    const ids = new Set(pages.map((p) => p.id));
    assert(end && pages[end - 1].closing, "正文最后一页应带 closing 类");
    assert.equal(ids.size, pages.length, "页面 ID 重复");
    pages.forEach((p, i) => {
      assert(p.id && p.name?.trim() && p.chapter?.trim(), "缺少页面 ID、页名或章节名，第 " + (i + 1) + " 页");
      assert.equal(p.appendix, i >= end, "附页必须在正文之后");
      for (const id of p.jumps) assert(ids.has(id), "跳转目标不存在 " + id);
    });
    const grid = page.locator("#pageGrid button"),
      track = page.locator("#pageTrack button");
    for (const list of [grid, track]) assert.equal(await list.count(), pages.length);
    const current = async (i) => {
      assert.equal(await page.locator("article.active").getAttribute("id"), pages[i].id);
      assert.equal(await grid.nth(i).getAttribute("aria-current"), "page");
      assert.equal(await track.nth(i).getAttribute("aria-current"), "page");
      const counter =
        i < end
          ? String(i + 1).padStart(2, "0") + " / " + end
          : "附" + (i - end + 1) + " / " + (pages.length - end);
      assert.equal(await page.innerText("#counter"), counter);
    };
    for (let i = 0; i < pages.length; i++) {
      await page.hover("#toc");
      assert((await grid.nth(i).textContent()).includes(pages[i].name));
      await grid.nth(i).click();
      await current(i);
      const overflow = await page.locator("article.active .sheet").evaluate((el) => {
        const box = el.getBoundingClientRect(),
          body = el.querySelector(".body"),
          take = el.querySelector(".take");
        return (
          el.scrollHeight > el.clientHeight + 2 ||
          el.scrollWidth > el.clientWidth + 2 ||
          Array.from(el.children).some((c) => c.getBoundingClientRect().bottom > box.bottom + 2) ||
          !!(
            body &&
            take &&
            body.lastElementChild &&
            body.lastElementChild.getBoundingClientRect().bottom > take.getBoundingClientRect().top + 2
          )
        );
      });
      if (overflow) issues.push("检查版面溢出 " + pages[i].id);
    }
    for (let i = pages.length - 1; i >= 0; i--) {
      await track.nth(i).click();
      await current(i);
    }
    await page.mouse.move(100, 100);
    for (const [i, p] of pages.entries()) {
      for (const [j, target] of p.jumps.entries()) {
        await track.nth(i).click();
        await page.mouse.move(100, 100);
        await page.locator("article.active [data-jump]").nth(j).click();
        const dest = pages.findIndex((other) => other.id === target);
        await current(dest);
        if (i < end && dest >= end) {
          await page.click("#back");
          await current(i);
        }
      }
    }
    await page.keyboard.press("End");
    await page.keyboard.press("ArrowRight");
    await current(end - 1);
    assert.equal(await page.locator("dialog[open]").count(), 0, "结束页不应自动弹出菜单");
    await page.keyboard.press("Home");
    if (end < pages.length) {
      await page.click("#toc");
      await page.locator("#menu nav button").nth(end).click();
      await current(end);
      await page.click("#back");
      await current(0);
    }
    await page.keyboard.press("/");
    await page.fill("#search", pages[end - 1].name);
    const result = page.locator("#menu nav button").filter({ hasText: pages[end - 1].name });
    await result.first().click();
    assert((await page.locator("article.active").getAttribute("data-name")).includes(pages[end - 1].name));
    await page.click("#theme");
    await page.click("#mode");
    assert.equal(await page.locator("article:visible").count(), pages.length);
    await page.setViewportSize({ width: 390, height: 844 });
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), "小屏横向溢出");
    await page.click("#toc");
    assert.equal(await page.locator("#menu nav button").count(), pages.length);
    await page.keyboard.press("Escape");
    await page.emulateMedia({ media: "print" });
    assert.equal(await page.locator("header:visible,footer:visible,aside:visible").count(), 0);
    assert.equal(await page.locator("article:visible").count(), pages.length);
    assert.deepEqual(issues, []);
    console.log(
      "OK · 正文 " + end + " 页 · 附页 " + (pages.length - end) + " 页 · 已检查全部页名和进度条跳转",
    );
  } finally {
    await browser.close();
  }
}
run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
