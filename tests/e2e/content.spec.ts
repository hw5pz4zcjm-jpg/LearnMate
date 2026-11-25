import { expect, test } from "../../apps/web/node_modules/@playwright/test";

test("student finds a source and teacher can view indexed materials", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "学生 A", exact: true }).click();
  await page.getByRole("link", { name: "文本预处理" }).click();
  await page.getByRole("link", { name: "课程资料", exact: true }).first().click();
  await page.getByRole("textbox", { name: "搜索课程原文" }).fill("子词");
  await page.getByRole("button", { name: "检索", exact: true }).click();
  const citation = page.locator('a[href*="github.com/huggingface/course/blob/"]').first();
  await expect(citation).toHaveAttribute("href", /#L\d+-L\d+$/);
  await page.getByRole("link", { name: "首页", exact: true }).click();
  await page.getByRole("button", { name: "教师", exact: true }).click();
  await page.getByRole("link", { name: "课程资料" }).click();
  await expect(page.getByText(/Apache-2.0/).first()).toBeVisible();
  await expect(page.getByRole("button", { name: "导入资料" })).toBeVisible();
  await page.getByRole("link", { name: "审核题库" }).click();
  await expect(page.getByRole("heading", { name: "审核题库" })).toBeVisible();
});
