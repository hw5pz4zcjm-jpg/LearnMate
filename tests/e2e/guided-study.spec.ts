import { expect, test } from "../../apps/web/node_modules/@playwright/test";

test("expanded topics start practice and new bilingual course passages are readable on mobile", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "学生 B", exact: true }).click();
  await expect(page).toHaveURL(/dashboard$/);
  await page.goto("/question-bank");
  const search = page.getByRole("searchbox", { name: "搜索知识点", exact: true });
  await search.fill("聚类");
  await expect(page.getByTestId("skill-card")).toHaveCount(1);
  await page.getByTestId("skill-card").getByRole("button").click();
  await expect(page).toHaveURL(/practice\/[^/]+$/);
  const state = await (await page.request.get("/api/sessions/" + page.url().split("/").pop())).json();
  expect(state.version).toBe("open-ml-recall-v3");
  expect(state.total).toBeLessThanOrEqual(10);
  for (const locale of ["zh", "en"]) {
    if (locale === "en") await page.getByRole("button", { name: "English", exact: true }).click();
    const sources = await (await page.request.get("/api/topics/preprocessing/materials?locale=" + locale)).json();
    const lesson = sources.find((s: { title: string; source_url: string }) => s.title.includes("WordPiece") && s.source_url.includes("chapter6/6.mdx"));
    expect(lesson).toBeTruthy();
    const passages = await (await page.request.get(`/api/topics/preprocessing/materials/${lesson.id}/passages?locale=${locale}&limit=6`)).json();
    await page.goto(`/learn/preprocessing?view=materials&library=1&material=${lesson.id}`);
    await expect(page.locator(".evidence-card").first()).toContainText(passages.items[0].body);
    await expect(page.getByRole("link", { name: locale === "zh" ? "打开完整课程" : "Open complete course", exact: true })).toHaveAttribute("href", lesson.source_url);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  }
  await page.screenshot({ path: "../../.cache/expanded-course-mobile.png", fullPage: true });
});

test("student dashboard has a real next step, course progress and resumable practice", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "学生 A", exact: true }).click();
  await expect(page).toHaveURL(/dashboard$/);
  await expect(page.getByTestId("study-primary")).toBeVisible();
  await expect(page.getByTestId("study-course-progress")).toBeVisible();
  await expect(page.getByTestId("study-module-link")).toHaveCount(10);
  const home = await (await page.request.get("/api/students/me/study-home")).json();
  await expect(page.getByTestId("study-primary-link")).toHaveAttribute("href", home.primary.url);
  await expect(page.getByTestId("study-course-progress")).toContainText(String(home.completed_modules));
  await page.goto("/learn/preprocessing/modules/token-vocabulary");
  await page.getByRole("button", { name: "开始模块检测（3 题）", exact: true }).click();
  await expect(page).toHaveURL(/practice\/[^/]+$/);
  const session = page.url().split("/").pop();
  await page.goto("/dashboard");
  await expect(page.getByTestId("study-primary-link")).toHaveAttribute("href", "/practice/" + session);
  await page.reload();
  await page.getByTestId("study-primary-link").click();
  await expect(page).toHaveURL(new RegExp("practice/" + session + "$"));
  await page.goto("/dashboard");
  await page.screenshot({ path: "../../.cache/guided-dashboard-mobile.png", fullPage: true });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await page.getByRole("button", { name: "English", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Student workspace", exact: true })).toBeVisible();
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.screenshot({ path: "../../.cache/guided-dashboard-desktop.png", fullPage: true });
});

test("question directory filters bilingual skill names and restores its URL", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "学生 B", exact: true }).click();
  await expect(page).toHaveURL(/dashboard$/);
  await page.goto("/question-bank");
  await page.getByRole("searchbox", { name: "搜索知识点", exact: true }).fill("tokenization");
  await expect(page.getByTestId("skill-card")).toHaveCount(1);
  await page.getByRole("button", { name: "文本预处理", exact: true }).click();
  await expect(page).toHaveURL(/q=tokenization/);
  await page.reload();
  await expect(page.getByRole("searchbox", { name: "搜索知识点", exact: true })).toHaveValue("tokenization");
  await expect(page.getByTestId("skill-card")).toHaveCount(1);
  await page.getByRole("searchbox", { name: "搜索知识点", exact: true }).fill("没有这个知识点");
  await expect(page.getByText("没有匹配的知识点", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "清除筛选", exact: true }).click();
  await expect(page.getByTestId("skill-card")).toHaveCount(38);
  await page.getByRole("searchbox", { name: "搜索知识点", exact: true }).fill("分词");
  await expect(page.getByTestId("skill-card")).toHaveCount(1);
  await page.getByRole("button", { name: "English", exact: true }).click();
  await expect(page.getByRole("searchbox", { name: "Search skills", exact: true })).toHaveValue("分词");
  await expect(page.getByTestId("skill-card")).toHaveCount(1);
  await page.screenshot({ path: "../../.cache/searchable-bank-mobile.png", fullPage: true });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});
