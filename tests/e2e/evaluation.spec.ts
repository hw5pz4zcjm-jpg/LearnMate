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
  await page.getByRole("button", { name: "学生 B", exact: true }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
  await page.goto("/teacher/evaluation");
  await expect(page.getByText("当前身份没有访问权限。")).toBeVisible();
});
