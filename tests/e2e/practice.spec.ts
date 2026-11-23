import { expect, test } from "../../apps/web/node_modules/@playwright/test";

test("student submits a test answer and resumes after reload", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "学生 B", exact: true }).click();
  await page.getByRole("link", { name: "文本预处理", exact: true }).click();
  await page.getByRole("button", { name: "开始练习" }).click();
  await expect(page).toHaveURL(/\/practice\//);
  await expect(page.getByText("测试题 · DEMO")).toBeVisible();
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
