import { expect, test } from "../../apps/web/node_modules/@playwright/test";

test("student submits a test answer and resumes after reload", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "学生 B", exact: true }).click();
  await page.getByRole("link", { name: "文本预处理", exact: true }).click();
  await page.getByRole("link", { name: "开始选择题" }).click();
  await page.getByRole("button", { name: "开始选择题" }).click();
  await expect(page).toHaveURL(/\/practice\//);
  await expect(page.getByText("测试题 · DEMO")).toBeVisible();
  await page.getByRole("button", { name: "查看提示" }).click();
  await expect(page.getByRole("heading", { name: "提示依据" })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: "提示依据" })).toBeVisible();
  const answer = page.getByRole("radio").first();
  const writing = page.getByRole("textbox", { name: "你的答案" });
  if (await answer.isVisible()) {
    await answer.check();
  } else {
    await writing.fill("Split the rare word into pieces in the vocabulary.");
  }
  await page.getByRole("button", { name: "提交答案" }).click();
  await expect(page.getByRole("heading", { name: "答题反馈" })).toBeVisible();
  await expect(page.getByText(/回答正确/)).toBeVisible();
  await page.reload();
  await expect(page).toHaveURL(/\/practice\//);
  await expect(page.getByText("测试题 · DEMO")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await page.getByRole("link", { name: "学习历史" }).click();
  await expect(page.getByRole("heading", { name: "学习历史" })).toBeVisible();
  const latest = page.locator("summary").first();
  await expect(latest).toContainText("100%");
  await latest.click();
  await expect(page.locator("details[open]").getByText(/你的答案 · /)).toBeVisible();
});

test("short-answer practice has its own mobile entry", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "学生 A", exact: true }).click();
  await page.getByRole("link", { name: "模型评估", exact: true }).click();
  await page.getByRole("link", { name: "开始简答题", exact: true }).click();
  await page.getByRole("button", { name: "开始简答题", exact: true }).click();
  await expect(page.getByRole("heading", { name: "模型评估 · 简答题" })).toBeVisible();
  await expect(page.getByRole("radio")).toHaveCount(0);
  await page.getByRole("textbox", { name: "你的答案" }).fill("Compare predicted classes with ground truth labels.");
  await page.getByRole("button", { name: "提交答案" }).click();
  await expect(page.getByRole("heading", { name: "评分标准" })).toBeVisible();
  await page.getByRole("button", { name: "完成练习" }).click();
  await expect(page.getByText("本次练习已完成，可在学习历史回看反馈。")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});
