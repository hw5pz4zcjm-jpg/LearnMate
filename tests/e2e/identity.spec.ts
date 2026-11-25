import { expect, test } from "../../apps/web/node_modules/@playwright/test";

test("student, teacher and sign out flow", async ({ page }) => {
  await page.goto("/dashboard");
  await expect(page).toHaveURL(/\/$/);
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "LearnMate" })).toBeFocused();
  await page.getByRole("button", { name: "学生 A", exact: true }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page.getByText("当前身份：学生 A")).toBeVisible();

  await page.goto("/teacher");
  await expect(page.getByText("当前身份没有访问权限。")).toBeVisible();
  await page.getByRole("link", { name: "首页", exact: true }).click();
  await page.getByRole("button", { name: "学生 B", exact: true }).click();
  await expect(page.getByText("当前身份：学生 B")).toBeVisible();

  await page.getByRole("link", { name: "首页", exact: true }).click();
  await page.getByRole("button", { name: "教师", exact: true }).click();
  await expect(page).toHaveURL(/\/teacher$/);
  await expect(page.getByRole("heading", { name: "教师工作台" })).toBeVisible();
  await page.getByRole("link", { name: "首页", exact: true }).click();
  await page.getByRole("button", { name: "退出登录" }).click();
  await expect(page).toHaveURL(/\/$/);
});

test("mobile language persists and controls fit", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "English" }).click();
  await expect(page.getByRole("button", { name: "Student A" })).toBeVisible();
  await page.reload();
  await page.getByRole("button", { name: "Student A" }).click();
  await expect(page.getByRole("heading", { name: "Student workspace" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Sign out" })).toHaveCount(0);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await page.getByRole("link", { name: "Home", exact: true }).click();
  await expect(page.getByRole("button", { name: "Sign out" })).toBeVisible();
});
