import { expect, test } from "../../apps/web/node_modules/@playwright/test";

test("teacher runs the demo pipeline, inspects results, and exports", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "教师", exact: true }).click();
  await page.getByRole("link", { name: "模型对照实验" }).click();
  await expect(page.getByRole("heading", { name: "BANKING77" })).toBeVisible();
  const demo = page.getByRole("checkbox", { name: "只演示流程" });
  if (await demo.isEnabled()) await demo.check();
  await page.getByRole("button", { name: "开始实验" }).click();
  await expect(page.getByText("DEMO 仅检查流程，准确率为 N/A。")).toBeVisible();
  await expect(page.getByText(/已完成 · DEMO/)).toBeVisible();
  const csv = await page.getByRole("link", { name: "CSV" }).getAttribute("href");
  const file = await page.request.get(csv!);
  expect(file.ok()).toBeTruthy();
  expect(await file.text()).toContain("prompt_sha256");
  await page.getByRole("link", { name: "首页", exact: true }).click();
  await page.getByRole("button", { name: "学生 B", exact: true }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
  await page.goto("/teacher/evaluation");
  await expect(page.getByText("当前身份没有访问权限。")).toBeVisible();
});

test("teacher can select the teaching comparison pipeline", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "教师", exact: true }).click();
  await page.getByRole("link", { name: "模型对照实验" }).click();
  await page.getByRole("combobox", { name: "数据集版本" }).selectOption("teaching-synthetic-v1");
  await expect(page.getByText("合成用例 · 流程验证").first()).toBeVisible();
  await expect(page.getByRole("spinbutton", { name: "教学测试样本数" })).toBeVisible();
  const demo = page.getByRole("checkbox", { name: "只演示流程" });
  if (await demo.isEnabled()) await demo.check();
  await page.getByRole("button", { name: "开始实验" }).click();
  await expect(page.getByText(/已完成 · DEMO/)).toBeVisible();
  await expect(page.getByText("简答评分 MAE（0–100）").first()).toBeVisible();
  const csv = await page.getByRole("link", { name: "CSV" }).getAttribute("href");
  const file = await page.request.get(csv!);
  expect((await file.text())).toContain("synthetic");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});
