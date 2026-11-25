import { expect, test } from "../../apps/web/node_modules/@playwright/test";

test("teacher reviews bilingual drafts on mobile and students cannot read them", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "教师", exact: true }).click();
  await page.getByRole("link", { name: "审核题库" }).click();
  await page.getByRole("link", { name: "打开人工审核" }).click();
  await expect(page.getByRole("heading", { name: "题库人工审核" })).toBeVisible();
  await expect(page.getByRole("link", { name: "查看原文出处" })).toHaveAttribute("href", /#L\d+-L\d+$/);
  await expect(page.getByText("· 正确选项", { exact: true })).toBeVisible();
  await page.getByRole("combobox", { name: "选择题目" }).selectOption("8");
  await expect(page.getByText(/Explain how subword tokenization handles frequent and rare words/)).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await page.getByRole("link", { name: "首页", exact: true }).click();
  await page.getByRole("button", { name: "学生 A", exact: true }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
  await page.goto("/teacher/questions/review");
  await expect(page.getByText("当前身份没有访问权限。")).toBeVisible();
});
