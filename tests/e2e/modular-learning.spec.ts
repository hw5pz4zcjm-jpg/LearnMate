import { expect, test } from "../../apps/web/node_modules/@playwright/test";
import courseBank from "../../datasets/public-course-bank.json";

test("mobile learner reads a real module, keeps progress and takes only its quiz", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "学生 B", exact: true }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
  await page.goto("/learn/preprocessing");
  await expect(page.getByRole("heading", { name: "学习模块", exact: true })).toBeVisible();
  await page.getByRole("link", { name: /词元、词表与输入 ID/ }).first().click();
  await expect(page.getByRole("heading", { name: "词元、词表与输入 ID", exact: true })).toBeVisible();
  await expect(page.locator("#lesson pre").first()).toContainText("vocabulary");
  await expect(page.locator("#module-sources pre").first()).toBeVisible();
  await expect(page.locator("#module-sources")).toContainText("tokenized_text");
  const mark = page.getByRole("button", { name: "标记本模块已读", exact: true });
  if (await mark.count()) await mark.click();
  await expect(page.getByRole("button", { name: "本模块已读", exact: true })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("button", { name: "本模块已读", exact: true })).toBeVisible();
  await page.getByRole("button", { name: "English", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Tokens, vocabulary and input IDs", exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "Module marked as read", exact: true })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await page.screenshot({ path: "../../.cache/module-lesson-mobile.png", fullPage: true });
  await page.getByRole("button", { name: "中文", exact: true }).click();
  await page.getByRole("button", { name: "开始模块检测（3 题）", exact: true }).click();
  await expect(page).toHaveURL(/\/practice\/[^/]+$/);
  const session = page.url().split("/").pop()!;
  let question = (await (await page.request.get("/api/sessions/" + session)).json()).question;
  const seen = [];
  while (question) {
    seen.push(question.id);
    const correct = courseBank.questions.find((q) => q.id === question.id)?.correct_option;
    const option = question.options.find((o: { id: string }) => o.id === correct);
    await page.getByRole("radio", { name: option.text, exact: true }).check();
    const result = page.waitForResponse((r) => r.url().endsWith("/api/attempts") && r.request().method() === "POST");
    await page.getByRole("button", { name: /提交并继续|完成并查看评价/ }).click();
    question = (await (await result).json()).next_question;
    if (question) await expect(page.getByRole("heading", { name: question.prompt, exact: true })).toBeVisible();
  }
  expect(new Set(seen)).toEqual(new Set(["token-ids", "unknown-token", "hf-c2-q1"]));
  await expect(page.getByRole("heading", { name: "本次练习评价", exact: true })).toBeVisible();
  await page.getByRole("link", { name: "返回本模块学习", exact: true }).first().click();
  await expect(page.getByText("模块检测已通过", { exact: true })).toBeVisible();
});

test("model lesson explains the translation correction and shows readable source code", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/");
  await page.getByRole("button", { name: "学生 A", exact: true }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
  await page.goto("/learn/classification/modules/representations-heads");
  await expect(page.locator("#lesson")).toContainText("隐藏状态是基础模型输出");
  await expect(page.locator("#lesson")).toContainText("(2, 5, 768)");
  await expect(page.locator("#module-sources pre").first()).toBeVisible();
  await expect(page.locator("#module-sources script")).toHaveCount(0);
  await page.screenshot({ path: "../../.cache/module-lesson-desktop.png", fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});
