import { expect, test } from "../../apps/web/node_modules/@playwright/test";

test("student reads chapters, turns pages, and changes source language", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "学生 A", exact: true }).click();
  await page.getByRole("link", { name: "文本预处理", exact: true }).click();
  await page.getByRole("link", { name: "课程资料", exact: true }).first().click();
  await page.getByText("查看全部原始资料（资料库）", { exact: true }).click();
  await expect(page.getByRole("heading", { name: "章节目录" })).toBeVisible();
  const first = page.locator(".evidence-card").first();
  const firstText = await first.textContent();
  await page.getByRole("link", { name: "下一页", exact: true }).click();
  await expect(page).toHaveURL(/page=2/);
  await expect(page.locator(".evidence-card").first()).not.toHaveText(firstText!);
  await page.getByRole("link", { name: "上一页", exact: true }).click();
  await expect(page.locator(".evidence-card").first()).toHaveText(firstText!);
  await page.getByRole("button", { name: "English" }).click();
  await expect(page.getByRole("heading", { name: "Chapter directory" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Open complete course" })).toHaveAttribute("href", /chapters\/en\//);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});
